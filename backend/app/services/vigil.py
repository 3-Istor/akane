"""La veillée de Kon (Labo flag `vigil`): after 18:00 in Paris, once the day's session is done, an optional
recap of the day's new and missed words, with no rating; the next morning they come first.
Design: docs/superpowers/specs/2026-12-02-kon-veillee-survie-design.md."""
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Card, DayLog, Item, ReviewLog, User, Vigil
from app.services import days, events, srs
from app.services.language import FR, item_fields

FEATURE = "vigil"
EVENING_HOUR = 18
MAX_WORDS = 20
LEARNING = 1  # fsrs.State.Learning: a card never reviewed yet


class NoVigil(Exception):
    """No vigil can be done now (the reason is in the status)."""


def _start(day: date) -> datetime:
    return datetime.combine(day, time(0), tzinfo=days.PARIS).astimezone(timezone.utc)


def _on(user: User) -> bool:
    return events.flags_of(user)[FEATURE]


def _completed(db: Session, user: User, day: date) -> bool:
    return db.scalar(select(DayLog.id).where(DayLog.user_id == user.id, DayLog.day == day)) is not None


def _vigil(db: Session, user: User, day: date) -> Vigil | None:
    return db.scalar(select(Vigil).where(Vigil.user_id == user.id, Vigil.day == day))


def day_words(db: Session, user: User, now: datetime) -> list[tuple[int, str]]:
    """(item_id, why) of the cards missed today (rated Again) or met for the first time today (first review,
    from the learning state: a word marked as known in the placement test is not new),
    missed first, each in review order; one entry per word, MAX_WORDS at most."""
    start = _start(days.today(now))
    rows = db.execute(
        select(ReviewLog.card_id, ReviewLog.rating, ReviewLog.reviewed_at, ReviewLog.state_before, Card.item_id)
        .join(Card, Card.id == ReviewLog.card_id)
        .where(ReviewLog.user_id == user.id, ReviewLog.reviewed_at >= start, ReviewLog.reviewed_at <= now)
        .order_by(ReviewLog.reviewed_at, ReviewLog.id)
    ).all()
    if not rows:
        return []
    card_ids = {r.card_id for r in rows}
    seen_before = set(
        db.scalars(select(ReviewLog.card_id).where(ReviewLog.card_id.in_(card_ids), ReviewLog.reviewed_at < start))
    )
    missed, new = [], []
    for r in rows:
        if r.rating == 1 and r.item_id not in missed:
            missed.append(r.item_id)
    first = {}
    for r in rows:
        first.setdefault(r.card_id, r)
    for r in first.values():
        if r.state_before != LEARNING or r.card_id in seen_before:
            continue
        if r.item_id not in missed and r.item_id not in new:
            new.append(r.item_id)
    return ([(i, "missed") for i in missed] + [(i, "new") for i in new])[:MAX_WORDS]


def _words_out(db: Session, pairs: list[tuple[int, str]], lang: str) -> list[dict]:
    if not pairs:
        return []
    items = {i.id: i for i in db.scalars(select(Item).where(Item.id.in_([p[0] for p in pairs])))}
    out = []
    for item_id, why in pairs:
        item = items.get(item_id)
        if item is not None:
            fields = item_fields(item, lang)
            fields.pop("pos")
            out.append({**fields, "why": why})
    return out


def morning_ids(db: Session, user: User, now: datetime, *, woken_too: bool = False) -> list[int]:
    """Last night's vigil words while today's session is not done (and the wake-up not shown, unless woken_too)."""
    if not _on(user):
        return []
    today = days.today(now)
    last = _vigil(db, user, today - timedelta(days=1))
    if last is None or (last.morning_at is not None and not woken_too) or _completed(db, user, today):
        return []
    return list(last.item_ids or [])


def status(db: Session, user: User, now: datetime, lang: str = FR) -> dict:
    if not _on(user):
        return {"available": False, "reason": "off", "words": [], "morning": []}
    ids = morning_ids(db, user, now)
    morning = []
    if ids:
        why = dict(day_words_of(db, user, _vigil(db, user, days.today(now) - timedelta(days=1))))
        morning = _words_out(db, [(i, why.get(i, "new")) for i in ids], lang)
    out = {"available": False, "reason": None, "words": [], "morning": morning}
    today = days.today(now)
    if _vigil(db, user, today) is not None:
        out["reason"] = "done"
    elif now.astimezone(days.PARIS).hour < EVENING_HOUR:
        out["reason"] = "too_early"
    elif not _completed(db, user, today):
        out["reason"] = "not_done"
    else:
        words = day_words(db, user, now)
        if not words:
            out["reason"] = "nothing"
        else:
            out["available"] = True
            out["words"] = _words_out(db, words, lang)
    return out


def day_words_of(db: Session, user: User, vigil: Vigil) -> list[tuple[int, str]]:
    """The why of each word of a past vigil, recomputed from that day's reviews."""
    end = _start(vigil.day + timedelta(days=1)) - timedelta(microseconds=1)
    return day_words(db, user, end)


def do_vigil(db: Session, user: User, now: datetime, lang: str = FR) -> dict:
    """Record tonight's vigil. Raises NoVigil when there is none to do."""
    current = status(db, user, now, lang)
    if not current["available"]:
        raise NoVigil(current["reason"])
    ids = [item_id for item_id, _ in day_words(db, user, now)]
    db.add(Vigil(user_id=user.id, day=days.today(now), item_ids=ids, done_at=now))
    events.add_event(db, user, "vigil_done", now, feature=FEATURE, props={"n": len(ids)})
    try:
        db.commit()
    except IntegrityError:
        db.rollback()  # done at the same time in another tab
        raise NoVigil("done")
    return status(db, user, now, lang)


def wake(db: Session, user: User, now: datetime) -> bool:
    """Mark this morning's wake-up as shown. False when there is none."""
    if not morning_ids(db, user, now):
        return False
    last = _vigil(db, user, days.today(now) - timedelta(days=1))
    last.morning_at = now
    events.add_event(db, user, "vigil_wake", now, feature=FEATURE, props={"n": len(last.item_ids or [])})
    db.commit()
    return True


def morning_first(db: Session, user: User, now: datetime, cards: list) -> list:
    """Due cards (CardOut) with last night's vigil words first, the rest in their order."""
    ids = morning_ids(db, user, now, woken_too=True)
    if not ids:
        return cards
    slugs = dict(db.execute(select(Item.id, Item.slug).where(Item.id.in_(ids))).all())
    rank = {slugs[i]: n for n, i in enumerate(ids) if i in slugs}
    first = sorted((c for c in cards if c.item.slug in rank), key=lambda c: rank[c.item.slug])
    return first + [c for c in cards if c.item.slug not in rank]
