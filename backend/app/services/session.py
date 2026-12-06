from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.content.schema import has_kanji
from app.models import Card, DayLog, EarWord, Item, LookupLog, ReviewLog, Story, StoryRead, User
from app.schemas.learning import CardOut, ItemOut, ReviewOut, SessionOut, StoryBrief, WeekOut
from app.services import achievements, answers, days, kana_path, lookups, night, reading_aids, retained, srs, twins, vigil
from app.services import map as quarters
from app.services.language import FR, item_fields, pick

# The day's session is about 15 minutes: at most `users.session_due_cap` due cards a Paris day (60 by default; 30,
# 60, 100, or 0 for no limit). The others stay due for the next days: FSRS is untouched, they are only not served
# today. DUE_FETCH bounds what is read to choose them.
DUE_CAP_DEFAULT = 60
DUE_CAP_CHOICES = (30, 60, 100, 0)
DUE_FETCH = 1000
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


def _recall(card: Card, now: datetime) -> float:
    """FSRS-6 retrievability today (0 for a card still in its first steps): the lowest is served first."""
    if not card.stability or card.last_review is None:
        return 0.0
    elapsed = max(0.0, (now - srs.as_utc(card.last_review)).total_seconds() / 86400)
    return (1 + _R_FACTOR * elapsed / card.stability) ** -_R_DECAY


_R_DECAY = srs.scheduler().parameters[20]
_R_FACTOR = 0.9 ** (-1 / _R_DECAY) - 1


def _due_cards(db: Session, user: User, now: datetime, lang: str = FR,
               skip: set[int] = frozenset()) -> list[CardOut]:
    rows = db.execute(
        select(Card, Item)
        .join(Item, Item.id == Card.item_id)
        .where(Card.user_id == user.id, Card.due <= now)
        .order_by(Card.due, Card.id)
        .limit(DUE_FETCH)
    ).all()
    # Answered today and not wanted again today (see `TodayReviews.done`): the day's session goes on without them.
    rows = [r for r in rows if r[0].id not in skip]
    # The most at risk first: lowest retrievability, then the most overdue.
    rows.sort(key=lambda r: (_recall(r[0], now), srs.as_utc(r[0].due), r[0].id))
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
    # Le chemin des kana: a learner on it is given only words written with kana they read (kana_path.readable_word).
    readable = None
    if kana_path.on_path(user):
        read, hira_done = kana_path.readable_filter(db, user)
        readable = lambda i: kana_path.readable_word(i, read, hira_done)  # noqa: E731
        first = [i for i in first if readable(i)]
    first = sorted(first, key=lambda i: focus.index(i.id))[:quota]
    # Mon bilan: then the words looked up again and again in stories lately, still within the quota.
    if quota > len(first):
        taken = {i.id for i in first}
        pressing = [i for i in lookups.pressing_item_ids(db, user, now) if i not in taken]
        if pressing:
            found = {i.id: i for i in db.scalars(
                select(Item).where(Item.id.in_(pressing), Item.id.not_in(has_card), Item.kind == "word"))}
            first += [found[i] for i in pressing if i in found and (readable is None or readable(found[i]))][
                : quota - len(first)]
    items = list(first)
    if quota > len(first):
        query = (
            # Words of a themed pack (kind "pack") come only when the learner adds them.
            select(Item)
            .where(Item.id.not_in(has_card), Item.id.not_in([i.id for i in first]), Item.kind == "word")
            .order_by(Item.freq_rank)
        )
        if readable is None:
            candidates = db.scalars(query.limit(quota - len(first) + TWIN_SLACK)).all()
        else:
            candidates = [i for i in db.scalars(query) if readable(i)][: quota - len(first) + TWIN_SLACK]
        # Les quartiers: "Découvrir des mots d'ici" puts that district's unseen words first, still within the quota.
        candidates = [c for c in quarters.discover_first(db, user, now, list(candidates), has_card)
                      if c.id not in {i.id for i in first} and (readable is None or readable(c))]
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


def due_cap(user: User) -> int | None:
    """The day's due cards served at most, None for no limit."""
    cap = user.session_due_cap if user.session_due_cap is not None else DUE_CAP_DEFAULT
    return cap if cap > 0 else None


# A review's `due_after` and the card's due, compared with this slack (a database may round microseconds).
_SAME_DUE = timedelta(seconds=1)


class TodayReviews:
    """The cards answered today (Paris day), read once per start from review_logs.

    `served`: answered today and not introduced today, they count against the day's cap.
    `done`: answered today, last answer of the day not "again", and not made due again since (Mes erreurs'
    `review-now` moves a card's due): the day's session never serves them again today, so leaving it (back, a
    reload, another device) and coming back resumes where it was. FSRS still has them in a learning step of a few
    minutes: a step reviewed tomorrow instead of later today is a late review, which FSRS-6 takes into account. A card
    whose last answer today was "again" stays out of `done` and comes back once due, as it always did."""

    def __init__(self, db: Session, user: User, now: datetime):
        since = now - timedelta(days=2)  # slack; exact on Paris dates below
        today = days.today(now)
        rows = db.execute(
            select(ReviewLog.card_id, ReviewLog.reviewed_at, ReviewLog.id, ReviewLog.rating, ReviewLog.due_after,
                   Card.introduced_at, Card.due)
            .join(Card, Card.id == ReviewLog.card_id)
            .where(ReviewLog.user_id == user.id, ReviewLog.reviewed_at >= since)
        ).all()
        last: dict[int, tuple] = {}
        self.served: set[int] = set()
        for cid, at, log_id, rating, due_after, intro, due in rows:
            if days.today(srs.as_utc(at)) != today:
                continue
            if intro is None or days.today(srs.as_utc(intro)) != today:
                self.served.add(cid)
            key = (srs.as_utc(at), log_id)
            if cid not in last or key > last[cid][0]:
                last[cid] = (key, rating, due_after, due)
        self.done: set[int] = {
            cid for cid, (_, rating, due_after, due) in last.items()
            if rating != 1 and due_after is not None and abs(srs.as_utc(due) - srs.as_utc(due_after)) <= _SAME_DUE
        }
        self.answered: set[int] = set(last)


def _served_today(db: Session, user: User, now: datetime) -> set[int]:
    """Cards already reviewed today (Paris day) that were not introduced today: they count against the cap."""
    return TodayReviews(db, user, now).served


def _introduced_today_ids(db: Session, user: User, now: datetime) -> set[int]:
    """Today's new cards (Paris day): once created (by Home or a first start) they come back as due cards, and
    they are the day's new words, never part of the cap on due cards."""
    since = now - timedelta(days=2)  # slack; exact on Paris dates below
    today = days.today(now)
    rows = db.execute(
        select(Card.id, Card.introduced_at).where(Card.user_id == user.id, Card.introduced_at >= since)
    ).all()
    return {cid for cid, intro in rows if days.today(srs.as_utc(intro)) == today}


def cap_due(cards: list[CardOut], cap: int | None, served: set[int], fresh: set[int] = frozenset()) -> list[CardOut]:
    """Keep the cards already begun today (a relearning step comes back) and today's new cards (the quota of new
    words is their limit), then the first ones in order up to what is left of the day's cap. The order already puts
    the night plan's focus, the vigil and pressing words first."""
    if cap is None:
        return cards
    budget = max(0, cap - len(served))
    out = []
    for c in cards:
        if c.card_id in served or c.card_id in fresh:
            out.append(c)
        elif budget > 0:
            out.append(c)
            budget -= 1
    return out


def _ordered_due(db: Session, user: User, now: datetime, lang: str = FR,
                 today: TodayReviews | None = None) -> list[CardOut]:
    today = today if today is not None else TodayReviews(db, user, now)
    # La veillée (Labo): last night's vigil words come first in the morning; the night plan's focus before them.
    # Les quartiers: "Raviver" puts the due cards of that district next today (never a card that is not due).
    # Mon bilan: the words looked up again and again in stories come next (lookups.pressing_first).
    due = lookups.pressing_first(db, user, now, _due_cards(db, user, now, lang, skip=today.done))
    due = quarters.revive_first(db, user, now, due)
    ordered = night.focus_first(db, user, now, vigil.morning_first(db, user, now, due))
    cap = due_cap(user)
    if cap is None:
        return ordered
    return cap_due(ordered, cap, today.served, _introduced_today_ids(db, user, now))


def _session_out(db: Session, user: User, now: datetime, due: list[CardOut], new: list[CardOut],
                 today: TodayReviews, lang: str) -> SessionOut:
    """The day's session as it stands: what is left to answer, how many cards were answered today and are done, and
    the week when the day is already recorded (the end screen, on any device)."""
    queued = {c.card_id for c in due} | {c.card_id for c in new}
    completed = completed_on(db, user, days.today(now))
    return SessionOut(
        due=due,
        new=new,
        story=_next_story(db, user, lang),
        completed_today=completed,
        done_today=len(today.answered - queued),
        week=week_out(db, user, now) if completed else None,
    )


def start_session_without_new(db: Session, user: User, now: datetime, lang: str = FR) -> SessionOut:
    today = TodayReviews(db, user, now)
    return _session_out(db, user, now, _ordered_due(db, user, now, lang, today), [], today, lang)


def start_session(db: Session, user: User, now: datetime, lang: str = FR) -> SessionOut:
    """Idempotent for the Paris day: called again (back, a reload, Home, another device), it gives what is left of
    the day's session, never a card answered today that FSRS does not want again today, and creates today's new
    cards only once (the quota counts those introduced today)."""
    night.mark_started(db, user, now)
    today = TodayReviews(db, user, now)
    due = _ordered_due(db, user, now, lang, today)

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

    return _session_out(db, user, now, due, new, today, lang)


def solid_count(db: Session, user: User, kind: str | None = None) -> int:
    """Solid cards of one kind; without a kind, the retained WORDS (meaning cards: app/services/retained.py)."""
    if kind is None or kind == srs.MEANING:
        return retained.words(db, user)
    return db.scalar(select(func.count(Card.id)).where(
        Card.user_id == user.id, Card.kind == kind, Card.verified.is_(True), Card.stability >= srs.SOLID_DAYS)) or 0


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
