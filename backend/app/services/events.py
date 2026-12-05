"""Usage events, the Labo test switches and the admin usage dashboard."""
from datetime import datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import DayLog, Event, Profile, ReviewLog, User
from app.schemas.events import FLAGS, RETENTION_DAYS
from app.services import days, retained
from app.services.text import one_line, without_address

_PURGE_EVERY = timedelta(hours=1)
_last_purge: datetime | None = None  # per process; pods are stateless, so a restart purges again


def is_admin(user: User) -> bool:
    ids = {part.strip() for part in get_settings().admin_user_ids.split(",")}
    return str(user.id) in ids


def admin_name(user: User, nickname: str | None) -> str:
    """The name the usage dashboard shows: the profile nickname, else the account name with anything
    from an "@" on removed, so that no e-mail address is shown (else "#<id>")."""
    return one_line(nickname) or without_address(user.display_name) or f"#{user.id}"


def flags_of(user: User) -> dict[str, bool]:
    return {**FLAGS, **{k: v for k, v in (user.flags or {}).items() if k in FLAGS}}


def purge(db: Session, now: datetime) -> None:
    """Drop events older than 180 days, at most once an hour per process."""
    global _last_purge
    if _last_purge is not None and now - _last_purge < _PURGE_EVERY:
        return
    _last_purge = now
    db.execute(delete(Event).where(Event.created_at < now - timedelta(days=RETENTION_DAYS)))


def record(db: Session, user: User, items: list[dict], now: datetime) -> None:
    """Write a batch, then drop the events older than 180 days."""
    db.add_all(
        Event(user_id=user.id, name=i["name"], feature=i.get("feature"), props=i.get("props"), created_at=now)
        for i in items
    )
    purge(db, now)
    db.commit()


def add_event(db: Session, user: User, name: str, now: datetime, feature: str | None = None,
              props: dict | None = None) -> None:
    """Add a server-side event to the session; the caller commits."""
    db.add(Event(user_id=user.id, name=name, feature=feature, props=props, created_at=now))


def _event_key(e: Event) -> str:
    return f"{e.name}:{e.feature}" if e.feature else e.name


def usage(db: Session, now: datetime, period: int) -> dict:
    since = now - timedelta(days=period)
    first_day = days.today(since)
    users = db.scalars(select(User).order_by(User.id)).all()
    nicknames = dict(db.execute(select(Profile.user_id, Profile.nickname)).all())

    active: dict[int, set] = {}
    for uid, day in db.execute(select(DayLog.user_id, DayLog.day).where(DayLog.day >= first_day)):
        active.setdefault(uid, set()).add(day)

    reviews: dict[int, list[int]] = {}  # rating of each review-state review is kept apart below
    kept: dict[int, list[int]] = {}
    for uid, rating, before in db.execute(
        select(ReviewLog.user_id, ReviewLog.rating, ReviewLog.state_before).where(ReviewLog.reviewed_at >= since)
    ):
        reviews.setdefault(uid, []).append(rating)
        if before == 2:
            kept.setdefault(uid, []).append(rating)

    # One definition of "mots retenus" (app/services/retained.py): meaning cards; readings apart.
    solid = retained.words_by_user(db)
    solid_readings = retained.readings_by_user(db)

    counts: dict[int, dict[str, int]] = {}
    for e in db.scalars(select(Event).where(Event.created_at >= since)):
        bucket = counts.setdefault(e.user_id, {})
        bucket[_event_key(e)] = bucket.get(_event_key(e), 0) + 1

    latest: dict[tuple[int, str], str] = {}
    for e in db.scalars(
        select(Event).where(Event.name == "lab_vote", Event.feature.is_not(None)).order_by(Event.created_at, Event.id)
    ):
        vote = (e.props or {}).get("vote")
        if vote in ("like", "bof"):
            latest[(e.user_id, e.feature)] = vote
    votes: dict[str, dict[str, int]] = {}
    for (_, feature), vote in latest.items():
        votes.setdefault(feature, {"like": 0, "bof": 0})[vote] += 1

    out = []
    for u in users:
        mine = kept.get(u.id, [])
        out.append(
            {
                "id": u.id,
                "name": admin_name(u, nicknames.get(u.id)),
                "active_days": len(active.get(u.id, ())),
                "reviews": len(reviews.get(u.id, ())),
                "retention": sum(1 for r in mine if r >= 2) / len(mine) if mine else None,
                "retained_words": solid.get(u.id, 0),
                "retained_readings": solid_readings.get(u.id, 0),
                "events": counts.get(u.id, {}),
            }
        )
    return {"days": period, "users": out, "votes": votes}
