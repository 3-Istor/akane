from datetime import datetime, timedelta

import fsrs
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models import Card, ReviewLog, User
from app.schemas.learning import DayCount, StatsOut
from app.services import days, srs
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


def stats(db: Session, user: User, now: datetime) -> StatsOut:
    total_cards = db.scalar(select(func.count(Card.id)).where(Card.user_id == user.id)) or 0
    solid = solid_count(db, user)
    total_reviews = db.scalar(select(func.count(ReviewLog.id)).where(ReviewLog.user_id == user.id)) or 0
    return StatsOut(
        solid=solid,
        learning=total_cards - solid,
        total_reviews=total_reviews,
        retention_30d=_retention(db, user, now),
        week=week_out(db, user, now),
        per_day=_per_day(db, user, now),
    )
