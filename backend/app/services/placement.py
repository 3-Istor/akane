from datetime import datetime, time, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.content.schema import has_kanji
from app.models import Card, EarWord, Item, Story, StoryRead, User
from app.schemas.learning import FinishOut, PlacementItemOut, StoryFull, StoryListItem
from app.services import achievements, days, reading_aids, srs, story_lines
from app.services.language import FR, pick, segments as localized_segments

PLACEMENT_SIZE = 50
# Placement cards must not use up the day's new-word quota (introduced_today
# counts cards introduced today), so they are dated to the epoch.
PLACEMENT_INTRODUCED_AT = datetime(1970, 1, 1, tzinfo=timezone.utc)
# Story words are spread from tomorrow on, this many per day, so finishing a
# story never bypasses the daily new-word limit.
STORY_WORDS_PER_DAY = 3


def story_word_due(now: datetime, i: int) -> datetime:
    """Due (and introduced) moment of the i-th word added by a story: start of
    tomorrow in Paris, plus one day per STORY_WORDS_PER_DAY words, in UTC."""
    day = days.today(now) + timedelta(days=1 + i // STORY_WORDS_PER_DAY)
    return datetime.combine(day, time(0), tzinfo=days.PARIS).astimezone(timezone.utc)


def placement_items(db: Session, user: User | None = None) -> list[PlacementItemOut]:
    """50 words spread over the frequency ranks. A learner on le chemin des kana is asked only words whose reading
    they can read (kana_path.placement_pool): never a word they could only answer "je n'arrive pas à le lire"."""
    from app.services import kana_path

    if user is not None and kana_path.on_path(user):
        items = kana_path.placement_pool(db, user)
    else:
        items = db.scalars(select(Item).where(Item.kind == "word").order_by(Item.freq_rank, Item.id)).all()
    n = len(items)
    if n > PLACEMENT_SIZE:
        items = [items[i * n // PLACEMENT_SIZE] for i in range(PLACEMENT_SIZE)]
    return [PlacementItemOut.model_validate(i, from_attributes=True) for i in items]


def _missing_items(db: Session, user: User, slugs: list[str]) -> list[Item]:
    if not slugs:
        return []
    has_card = select(Card.item_id).where(Card.user_id == user.id, Card.kind == srs.MEANING)
    return list(db.scalars(select(Item).where(Item.slug.in_(set(slugs)), Item.id.not_in(has_card))))


def submit_placement(
    db: Session, user: User, known: list[str], now: datetime, recognized: list[str] | None = None
) -> tuple[int, int]:
    """Returns (known_count, recognized_count). Known words get an Easy review,
    recognized words a Good one; neither is verified nor logged."""
    recognized = recognized or []
    for _ in range(2):
        known_items = _missing_items(db, user, known)
        known_ids = {i.id for i in known_items}
        rec_items = [i for i in _missing_items(db, user, recognized) if i.id not in known_ids]
        for items, rating in ((known_items, 4), (rec_items, 3)):
            for item in items:
                card = srs.new_card(
                    user.id, item.id, now, introduced_at=PLACEMENT_INTRODUCED_AT, kind=srs.MEANING
                )
                # apply_review only reads the card; no ReviewLog is stored.
                srs.apply_review(card, rating, now, fuzz=False)
                card.verified = False  # solid only after a real successful review
                db.add(card)
        user.placement_done = True
        try:
            db.commit()
            return len(known_items), len(rec_items)
        except IntegrityError:
            db.rollback()  # concurrent request created some cards: retry with fresh state
    return 0, 0


def _read_ids(db: Session, user: User) -> set[int]:
    return set(db.scalars(select(StoryRead.story_id).where(StoryRead.user_id == user.id)))


def list_stories(db: Session, user: User, lang: str = FR) -> list[StoryListItem]:
    read = _read_ids(db, user)
    stories = db.scalars(select(Story).order_by(Story.sort_order)).all()
    return [
        StoryListItem(**_brief(s, lang), read=s.id in read) for s in stories
    ]


def _brief(s: Story, lang: str = FR) -> dict:
    """`title_fr` carries the title in `lang`."""
    return {
        "slug": s.slug,
        "title_jp": s.title_jp,
        "title_fr": pick(s.title_fr, s.title_en, lang),
        "theme": s.theme,
        "level": s.level,
    }


def get_story(db: Session, user: User, slug: str, lang: str = FR) -> StoryFull | None:
    """Title, translation, glosses (`g`) and word meanings in `lang`, French when missing."""
    s = db.scalar(select(Story).where(Story.slug == slug))
    if s is None:
        return None
    linked = {seg["s"] for seg in s.segments if isinstance(seg, dict) and seg.get("s")}
    words = {}
    if linked:
        for item in db.scalars(select(Item).where(Item.slug.in_(linked))):
            words[item.slug] = {
                "jp": item.jp,
                "reading": item.reading,
                "meaning_fr": pick(item.meaning_fr, item.meaning_en, lang),
            }
    translation = pick(s.translation_fr, s.translation_en, lang)
    return StoryFull(
        **_brief(s, lang),
        segments=localized_segments(s.segments, lang),
        words=words,
        translation_fr=translation,
        sentences=story_lines.translated_sentences(s.segments, translation),
        word_slugs=s.word_slugs,
        read=s.id in _read_ids(db, user),
        fade=reading_aids.fade(db, user, s),
        pretest=reading_aids.pretest(db, user, s, lang),
        quiz=reading_aids.quiz(user, s, lang),
        mystery=reading_aids.mystery(user, s, lang),
    )


def _missing_reading(db: Session, user: User, slugs: list[str]) -> list[Item]:
    if not slugs:
        return []
    has_card = select(Card.item_id).where(Card.user_id == user.id, Card.kind == srs.READING)
    return list(db.scalars(select(Item).where(Item.slug.in_(set(slugs)), Item.id.not_in(has_card))))


def finish_story(
    db: Session,
    user: User,
    slug: str,
    add_words: bool,
    now: datetime,
    only_slugs: list[str] | None = None,
    lang: str = FR,
    kanji_slugs: list[str] | None = None,
) -> FinishOut | None:
    """Marks the story read and, with add_words, adds the chosen words from tomorrow, three a day.
    word_slugs: new words (a meaning card). kanji_slugs: words known by ear whose kanji are new ("Je connais le
    mot, pas le kanji"): only their reading card, and an EarWord row; a word written without kanji gets a meaning
    card instead. A slug in both lists counts as a new word."""
    s = db.scalar(select(Story).where(Story.slug == slug))
    if s is None:
        return None
    story_id = s.id
    # Explicit word_slugs: only those (unknown ones are simply not found); else the story's words.
    word_slugs = list(only_slugs) if only_slugs is not None else list(s.word_slugs)
    if only_slugs is None and kanji_slugs:
        word_slugs = [w for w in word_slugs if w not in set(kanji_slugs)]
    ear_slugs = [k for k in (kanji_slugs or []) if k not in set(word_slugs)]
    for _ in range(2):
        if story_id not in _read_ids(db, user):
            db.add(StoryRead(user_id=user.id, story_id=story_id, finished_at=now))
        added = added_kanji = 0
        if add_words:
            ear_items = _missing_reading(db, user, ear_slugs)
            plain = [i for i in ear_items if not has_kanji(i.jp)]  # nothing to read: a plain new word
            ear_items = [i for i in ear_items if has_kanji(i.jp)]
            plain_slugs = {i.slug for i in plain}
            meaning_slugs = word_slugs + [k for k in ear_slugs if k in plain_slugs]
            chosen = meaning_slugs + [k for k in ear_slugs if k not in plain_slugs]
            order = {slug: n for n, slug in reversed(list(enumerate(chosen)))}
            picks = [(it, srs.MEANING) for it in _missing_items(db, user, meaning_slugs)]
            picks += [(it, srs.READING) for it in ear_items]
            picks.sort(key=lambda p: order[p[0].slug])
            known_ear = set(db.scalars(select(EarWord.item_id).where(
                EarWord.user_id == user.id, EarWord.item_id.in_([i.id for i in ear_items])))) if ear_items else set()
            for i, (item, kind) in enumerate(picks):
                # Due and introduced on the same later day: counts toward that day's quota.
                db.add(srs.new_card(user.id, item.id, story_word_due(now, i), kind=kind))
                added += 1
                if kind == srs.READING:
                    added_kanji += 1
                    if item.id not in known_ear:
                        db.add(EarWord(user_id=user.id, item_id=item.id, story_id=story_id, created_at=now))
        try:
            db.commit()
            unlocked = achievements.unlock(db, user, now, achievements.ON_STORY, lang=lang)
            return FinishOut(added=added, added_kanji=added_kanji, unlocked=unlocked)
        except IntegrityError:
            db.rollback()  # concurrent request won: retry against fresh state
    return FinishOut(added=0)
