from datetime import datetime, timedelta

import fsrs
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models import Card, Item, LookupLog, ReviewLog, User
from app.schemas.learning import DayCount, LookupCounts, StatsOut, TopLookup
from app.services import days, srs
from app.services.language import FR, pick
from app.services.session import solid_count, week_out

REVIEW_STATE = int(fsrs.State.Review)
PER_DAY_WINDOW = 14
RETENTION_DAYS = 30


def _retention(db: Session, user: User, now: datetime) -> float | None:
    row = db.execute(
        select(func.count(ReviewLog.id), func.sum(case((ReviewLog.rating >= 2, 1), else_=0))).where(
            ReviewLog.user_id == user.id,
            ReviewLog.state_before == REVIEW_STATE,
            ReviewLog.reviewed_at >= now - timedelta(days=RETENTION_DAYS),
        )
    ).one()
    total, ok = row[0], row[1] or 0
    return ok / total if total else None


def _per_day(db: Session, user: User, now: datetime) -> list[DayCount]:
    today = days.today(now)
    window = [today - timedelta(days=i) for i in range(PER_DAY_WINDOW - 1, -1, -1)]
    # One day of slack on both sides; exact bucketing is done on Paris dates.
    since = now - timedelta(days=PER_DAY_WINDOW + 1)
    counts = dict.fromkeys(window, 0)
    for at in db.scalars(
        select(ReviewLog.reviewed_at).where(ReviewLog.user_id == user.id, ReviewLog.reviewed_at >= since)
    ):
        d = days.today(srs.as_utc(at))
        if d in counts:
            counts[d] += 1
    return [DayCount(day=d.isoformat(), reviews=counts[d]) for d in window]


TOP_LOOKUPS = 5


def learning_count(db: Session, user: User, kind: str) -> int:
    """Cards of one kind on their way: reviewed at least once for real (a ReviewLog, so placement
    guesses do not count) and not yet solid (verified with a stability of SOLID_DAYS or more)."""
    reviewed = select(ReviewLog.id).where(ReviewLog.card_id == Card.id).exists()
    solid = Card.verified.is_(True) & (func.coalesce(Card.stability, 0) >= srs.SOLID_DAYS)
    return db.scalar(
        select(func.count(Card.id)).where(Card.user_id == user.id, Card.kind == kind, reviewed, ~solid)
    ) or 0


def _lookups(db: Session, user: User, now: datetime, lang: str = FR) -> tuple[LookupCounts, list[TopLookup]]:
    since = now - timedelta(days=RETENTION_DAYS)
    base = (LookupLog.user_id == user.id, LookupLog.created_at >= since)
    by_kind = dict(
        db.execute(select(LookupLog.kind, func.count(LookupLog.id)).where(*base).group_by(LookupLog.kind)).all()
    )
    count = func.count(LookupLog.id)
    rows = db.execute(
        select(Item.slug, Item.jp, Item.reading, Item.meaning_fr, Item.meaning_en, count)
        .join(Item, Item.id == LookupLog.item_id)
        .where(*base)
        .group_by(Item.id)
        .order_by(count.desc(), Item.slug)
        .limit(TOP_LOOKUPS)
    ).all()
    top = [
        TopLookup(slug=r[0], jp=r[1], reading=r[2], meaning_fr=pick(r[3], r[4], lang), count=r[5]) for r in rows
    ]
    return LookupCounts(reading=by_kind.get("reading", 0), meaning=by_kind.get("meaning", 0)), top


def stats(db: Session, user: User, now: datetime, lang: str = FR) -> StatsOut:
    total_cards = db.scalar(select(func.count(Card.id)).where(Card.user_id == user.id)) or 0
    solid_meaning = solid_count(db, user, srs.MEANING)
    solid_reading = solid_count(db, user, srs.READING)
    solid = solid_meaning + solid_reading
    total_reviews = db.scalar(select(func.count(ReviewLog.id)).where(ReviewLog.user_id == user.id)) or 0
    counts, top = _lookups(db, user, now, lang)
    return StatsOut(
        solid=solid,
        solid_meaning=solid_meaning,
        solid_reading=solid_reading,
        learning=total_cards - solid,
        meaning_learning=learning_count(db, user, srs.MEANING),
        reading_learning=learning_count(db, user, srs.READING),
        total_reviews=total_reviews,
        retention_30d=_retention(db, user, now),
        week=week_out(db, user, now),
        per_day=_per_day(db, user, now),
        lookups_30d=counts,
        top_lookups=top,
    )
