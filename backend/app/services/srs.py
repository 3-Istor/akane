from datetime import datetime, timezone

import fsrs

from app.models import Card, ReviewLog

SOLID_DAYS = 21
MEANING = "meaning"
READING = "reading"
DESIRED_RETENTION = 0.9


def scheduler(fuzz: bool = True) -> fsrs.Scheduler:
    return fsrs.Scheduler(desired_retention=DESIRED_RETENTION, enable_fuzzing=fuzz)


def as_utc(dt: datetime) -> datetime:
    """SQLite returns naive datetimes; treat them as UTC."""
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def new_card(
    user_id: int,
    item_id: int,
    now: datetime,
    introduced_at: datetime | None = None,
    *,
    kind: str = MEANING,
) -> Card:
    return Card(
        user_id=user_id,
        item_id=item_id,
        kind=kind,
        state=int(fsrs.State.Learning),
        step=0,
        stability=None,
        difficulty=None,
        due=now,
        last_review=None,
        verified=False,
        introduced_at=introduced_at or now,
    )


def _to_fsrs(card) -> fsrs.Card:
    return fsrs.Card(
        card_id=card.id if card.id is not None else 0,
        state=fsrs.State(card.state),
        step=card.step,
        stability=card.stability,
        difficulty=card.difficulty,
        due=as_utc(card.due),
        last_review=as_utc(card.last_review) if card.last_review else None,
    )


def schedule(card, rating: int, now: datetime, *, fuzz: bool = True) -> fsrs.Card:
    """One FSRS review of anything shaped like a card (id, state, step, stability, difficulty, due, last_review):
    a reading or meaning card, or a handwriting card of Écrire (WritingCard). Updates it in place."""
    if rating not in (1, 2, 3, 4):
        raise ValueError(f"rating must be 1..4, got {rating!r}")
    updated, _ = scheduler(fuzz).review_card(_to_fsrs(card), fsrs.Rating(rating), now)
    card.state = int(updated.state)
    card.step = updated.step
    card.stability = updated.stability
    card.difficulty = updated.difficulty
    card.due = updated.due
    card.last_review = updated.last_review
    return updated


def apply_review(card: Card, rating: int, now: datetime, *, fuzz: bool = True) -> ReviewLog:
    updated = schedule(card, rating, now, fuzz=fuzz)
    if rating >= 3:
        card.verified = True
    return ReviewLog(
        user_id=card.user_id,
        card_id=card.id,
        rating=rating,
        reviewed_at=now,
        stability_after=updated.stability,
        due_after=updated.due,
    )


def preview_intervals(card, now: datetime) -> dict[int, int]:
    sched = scheduler(fuzz=False)
    base = _to_fsrs(card)
    out: dict[int, int] = {}
    for r in (1, 2, 3, 4):
        nxt, _ = sched.review_card(base, fsrs.Rating(r), now)
        out[r] = int((nxt.due - now).total_seconds())
    return out


def is_solid(card: Card) -> bool:
    return bool(card.verified) and card.stability is not None and card.stability >= SOLID_DAYS
