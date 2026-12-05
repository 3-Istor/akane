from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.content.schema import has_kanji
from app.models import Card, DayLog, EarWord, Item, LookupLog, Story, StoryRead, User
from app.schemas.learning import CardOut, ItemOut, ReviewOut, SessionOut, StoryBrief, WeekOut
from app.services import achievements, answers, days, lookups, night, reading_aids, srs, twins, vigil
from app.services.language import FR, item_fields, pick

DUE_LIMIT = 200
WEEK_GOAL = 5
TWIN_SLACK = 30  # extra candidates, for the words that wait a day because a twin came today


def card_out(card: Card, item: Item, now: datetime, lang: str = FR) -> CardOut:
    return CardOut(
        card_id=card.id,
        kind=card.kind,
        is_new=card.last_review is None,
        item=ItemOut(**item_fields(item, lang)),
        intervals={str(k): v for k, v in srs.preview_intervals(card, now).items()},
    )


class TypedOnMeaningCard(Exception):
    """A typed answer was sent for a meaning card (only reading cards take one)."""


def introduced_today(db: Session, user: User, now: datetime, kind: str = srs.MEANING) -> int:
    today = days.today(now)
    rows = db.scalars(select(Card.introduced_at).where(Card.user_id == user.id, Card.kind == kind))
    return sum(1 for at in rows if days.today(srs.as_utc(at)) == today)


def _next_story(db: Session, user: User, lang: str = FR) -> StoryBrief | None:
    finished = select(StoryRead.story_id).where(StoryRead.user_id == user.id)
    story = db.scalars(
        select(Story).where(Story.id.not_in(finished)).order_by(Story.sort_order).limit(1)
    ).first()
    if story is None:
        return None
    return StoryBrief(
        slug=story.slug,
        title_jp=story.title_jp,
        title_fr=pick(story.title_fr, story.title_en, lang),
        theme=story.theme,
        mystery=reading_aids.mystery_question(user, story, lang),
    )


def completed_on(db: Session, user: User, day) -> bool:
    return db.scalar(select(DayLog.id).where(DayLog.user_id == user.id, DayLog.day == day)) is not None


def _meaning_busy_today(db: Session, user: User, item_ids: set[int], now: datetime) -> set[int]:
    """Items whose meaning card is due today or was reviewed today (Paris day):
    their reading card waits for another day."""
    if not item_ids:
        return set()
    today = days.today(now)
    rows = db.execute(
        select(Card.item_id, Card.due, Card.last_review).where(
            Card.user_id == user.id, Card.kind == srs.MEANING, Card.item_id.in_(item_ids)
        )
    ).all()
    return {
        item_id
        for item_id, due, last in rows
        if days.today(srs.as_utc(due)) <= today
        or (last is not None and days.today(srs.as_utc(last)) == today)
    }


def _reading_reviewed_today(db: Session, user: User, item_ids: set[int], now: datetime) -> set[int]:
    """Items whose reading card was reviewed today: their meaning card waits too."""
    if not item_ids:
        return set()
    today = days.today(now)
    rows = db.execute(
        select(Card.item_id, Card.last_review).where(
            Card.user_id == user.id,
            Card.kind == srs.READING,
            Card.item_id.in_(item_ids),
            Card.last_review.is_not(None),
        )
    ).all()
    return {item_id for item_id, last in rows if days.today(srs.as_utc(last)) == today}


def _due_cards(db: Session, user: User, now: datetime, lang: str = FR) -> list[CardOut]:
    rows = db.execute(
        select(Card, Item)
        .join(Item, Item.id == Card.item_id)
        .where(Card.user_id == user.id, Card.due <= now)
        .order_by(Card.due, Card.id)
        .limit(DUE_LIMIT)
    ).all()
    # Never the meaning and the reading of a word on the same day: meaning first.
    busy = _meaning_busy_today(db, user, {c.item_id for c, _ in rows if c.kind == srs.READING}, now)
    read = _reading_reviewed_today(db, user, {c.item_id for c, _ in rows if c.kind == srs.MEANING}, now)
    return [
        card_out(c, i, now, lang)
        for c, i in rows
        if not (c.kind == srs.READING and c.item_id in busy)
        and not (c.kind == srs.MEANING and c.item_id in read)
    ]


def _new_meaning_cards(db: Session, user: User, now: datetime) -> list[tuple[Card, Item]]:
    quota = max(0, user.new_per_day - introduced_today(db, user, now))
    if not quota:
        return []
    # A word known by ear (EarWord, ticked at the end of a story) has only its reading card: never a new word.
    has_card = select(Card.item_id).where(Card.user_id == user.id, Card.kind == srs.MEANING).union(
        select(EarWord.item_id).where(EarWord.user_id == user.id))
    # La boucle de nuit: new words the night plan put in focus come first, within the same quota.
    focus = night.focus_ids(db, user, now)
    first = db.scalars(
        select(Item).where(Item.id.in_(focus), Item.id.not_in(has_card), Item.kind == "word")
    ).all() if focus else []
    first = sorted(first, key=lambda i: focus.index(i.id))[:quota]
    # Mon bilan: then the words looked up again and again in stories lately, still within the quota.
    if quota > len(first):
        taken = {i.id for i in first}
        pressing = [i for i in lookups.pressing_item_ids(db, user, now) if i not in taken]
        if pressing:
            found = {i.id: i for i in db.scalars(
                select(Item).where(Item.id.in_(pressing), Item.id.not_in(has_card), Item.kind == "word"))}
            first += [found[i] for i in pressing if i in found][: quota - len(first)]
    items = list(first)
    if quota > len(first):
        candidates = db.scalars(
            # Words of a themed pack (kind "pack") come only when the learner adds them.
            select(Item)
            .where(Item.id.not_in(has_card), Item.id.not_in([i.id for i in first]), Item.kind == "word")
            .order_by(Item.freq_rank)
            .limit(quota - len(first) + TWIN_SLACK)
        ).all()
        # Les jumeaux: never two look-alike words as new words on the same day.
        items += twins.spread_new_words(db, user, now, first, list(candidates), quota - len(first))
    return [(srs.new_card(user.id, item.id, now, kind=srs.MEANING), item) for item in items]


def _new_reading_cards(db: Session, user: User, now: datetime) -> list[tuple[Card, Item]]:
    """Reading cards for kanji words whose meaning card was first reviewed on an
    earlier Paris day; the words the user looked up the reading of most come first."""
    quota = max(0, user.reading_per_day - introduced_today(db, user, now, srs.READING))
    if not quota:
        return []
    today = days.today(now)
    has_reading = select(Card.item_id).where(Card.user_id == user.id, Card.kind == srs.READING)
    rows = db.execute(
        select(Card, Item)
        .join(Item, Item.id == Card.item_id)
        .where(
            Card.user_id == user.id,
            Card.kind == srs.MEANING,
            Card.last_review.is_not(None),
            Card.item_id.not_in(has_reading),
        )
    ).all()
    eligible = [
        item
        for card, item in rows
        if has_kanji(item.jp)
        and days.today(srs.as_utc(card.last_review)) < today
        and days.today(srs.as_utc(card.due)) > today  # a meaning card due today is served alone
    ]
    if not eligible:
        return []
    lookups = dict(
        db.execute(
            select(LookupLog.item_id, func.count(LookupLog.id))
            .where(
                LookupLog.user_id == user.id,
                LookupLog.kind == "reading",
                LookupLog.item_id.in_([i.id for i in eligible]),
            )
            .group_by(LookupLog.item_id)
        ).all()
    )
    eligible.sort(key=lambda i: (-lookups.get(i.id, 0), i.freq_rank, i.id))
    return [(srs.new_card(user.id, item.id, now, kind=srs.READING), item) for item in eligible[:quota]]


def _ordered_due(db: Session, user: User, now: datetime, lang: str = FR) -> list[CardOut]:
    # La veillée (Labo): last night's vigil words come first in the morning; the night plan's focus before them.
    # Mon bilan: the words looked up again and again in stories come next (lookups.pressing_first).
    due = lookups.pressing_first(db, user, now, _due_cards(db, user, now, lang))
    return night.focus_first(db, user, now, vigil.morning_first(db, user, now, due))


def start_session_without_new(db: Session, user: User, now: datetime, lang: str = FR) -> SessionOut:
    return SessionOut(
        due=_ordered_due(db, user, now, lang),
        new=[],
        story=_next_story(db, user, lang),
        completed_today=completed_on(db, user, days.today(now)),
    )


def start_session(db: Session, user: User, now: datetime, lang: str = FR) -> SessionOut:
    night.mark_started(db, user, now)
    due = _ordered_due(db, user, now, lang)

    pairs = _new_meaning_cards(db, user, now) + _new_reading_cards(db, user, now)
    new: list[CardOut] = []
    if pairs:
        db.add_all([c for c, _ in pairs])
        try:
            db.commit()
            new = [card_out(c, i, now, lang) for c, i in pairs]
        except IntegrityError:
            # A concurrent request introduced the same items: keep its cards.
            db.rollback()
            return start_session_without_new(db, user, now, lang)

    return SessionOut(
        due=due,
        new=new,
        story=_next_story(db, user, lang),
        completed_today=completed_on(db, user, days.today(now)),
    )


def solid_count(db: Session, user: User, kind: str | None = None) -> int:
    """Solid cards of one kind, or of both when kind is None."""
    where = [Card.user_id == user.id, Card.verified.is_(True), Card.stability >= srs.SOLID_DAYS]
    if kind is not None:
        where.append(Card.kind == kind)
    return db.scalar(select(func.count(Card.id)).where(*where)) or 0


def review(db: Session, user: User, card_id: int, rating: int, duration_ms: int | None,
           now: datetime, typed: str | None = None, lang: str = FR,
           confident: bool | None = None, first_typed: str | None = None) -> ReviewOut | None:
    """None when the card is not the user's. Raises TypedOnMeaningCard."""
    card = db.scalar(select(Card).where(Card.id == card_id, Card.user_id == user.id))
    if card is None:
        return None
    verdict = None
    if typed is not None:
        if card.kind != srs.READING:
            raise TypedOnMeaningCard(card.id)
        verdict = answers.record_answer(db, user, card, typed, now, confident, first_typed)
    was_solid = srs.is_solid(card)
    state_before = card.state
    log = srs.apply_review(card, rating, now)
    log.state_before = state_before
    log.duration_ms = duration_ms
    db.add(log)
    db.commit()
    out = ReviewOut(
        card_id=card.id,
        due=srs.as_utc(card.due),
        became_solid=(not was_solid) and srs.is_solid(card),
        solid_count=solid_count(db, user),
        verdict=verdict,
        golden=confident is True and verdict == "wrong",
    )
    if verdict is None:
        out.unlocked = achievements.unlock(db, user, now, achievements.ON_REVIEW, lang=lang)
    else:
        out.unlocked = achievements.unlock(
            db, user, now, achievements.ON_TYPED_REVIEW, item_ids={card.item_id}, lang=lang
        )
    return out


def week_out(db: Session, user: User, now: datetime) -> WeekOut:
    monday, sunday = days.week_bounds(days.today(now))
    logged = set(
        db.scalars(
            select(DayLog.day).where(DayLog.user_id == user.id, DayLog.day >= monday, DayLog.day <= sunday)
        )
    )
    flags = [(monday.fromordinal(monday.toordinal() + i)) in logged for i in range(7)]
    return WeekOut(days=flags, done=sum(flags), goal=WEEK_GOAL)


def complete_session(db: Session, user: User, now: datetime, lang: str = FR) -> WeekOut:
    today = days.today(now)
    first_today = False
    if not completed_on(db, user, today):
        db.add(DayLog(user_id=user.id, day=today, completed_at=now))
        try:
            db.commit()
            first_today = True
        except IntegrityError:
            db.rollback()  # concurrent completion: already recorded
    # Moments count for the completion that recorded the day, not for a repeat.
    unlocked = achievements.unlock(
        db, user, now, achievements.ON_COMPLETE, session_at=now if first_today else None, lang=lang
    )
    week = week_out(db, user, now)
    week.unlocked = unlocked
    return week
