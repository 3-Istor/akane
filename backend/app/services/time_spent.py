"""Temps passé: the active time the app measured on each activity, per Paris day.

The app counts a second only while the page is visible and the learner touched it in the last minute or audio
plays, and sends what it counted every ~30 s (POST /api/time). The server never trusts the numbers blindly:
- an entry carries at most MAX_ENTRY seconds, a request never more than MAX_BATCH, and all requests together never
  more than the clock: a token bucket (`updated_at`, the instant up to which time is spent) allows what elapsed since
  then plus SLACK, spent once, so two tabs, two devices or a replayed batch cannot add up to more than real time;
- only today and yesterday (Paris) are accepted: a batch sent just after midnight still lands on its day;
- one day never holds more seconds, all activities together, than that day has had so far (one person does one
  thing at a time).
What goes beyond is dropped, silently: the measure must never bother the learner.
Design: docs/superpowers/specs/2026-12-05-ambiance-temps-design.md."""
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import TimeSpent, User
from app.services import days

# The order Mon bilan shows them in. An unknown name (a newer app than this server) counts as "other".
ACTIVITIES = ("session", "story", "writing", "dojo", "twins", "jlpt", "scenes", "kanji", "vigil", "survival", "other")
MAX_ENTRY = 900  # seconds in one entry: a 30 s batch, or a few kept while offline
MAX_BATCH = 900  # seconds in one request, all entries together
SLACK = 60  # seconds of clock drift and of a batch that took its time
WINDOW_DAYS = 30


def activity_of(name: str) -> str:
    return name if name in ACTIVITIES else "other"


def _paris_start(d: date) -> datetime:
    return datetime.combine(d, time(), tzinfo=days.PARIS).astimezone(timezone.utc)


def day_capacity(d: date, now: datetime) -> int:
    """Seconds day `d` (Paris) has had by `now`: from its midnight to now, or its whole length (23 to 25 hours)."""
    start = _paris_start(d)
    end = min(_paris_start(d + timedelta(days=1)), now.astimezone(timezone.utc))
    return max(0, int((end - start).total_seconds()))


def _as_utc(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def record(db: Session, user: User, entries: list[dict], now: datetime) -> dict:
    """Adds the entries ({day, activity, seconds}) within the limits; returns what was kept and today's time."""
    today = days.today(now)
    accepted_days = {today, today - timedelta(days=1)}
    # A token bucket on the clock: `updated_at` is the instant up to which this learner's time is spent. Each kept
    # second moves it one second on, so the slack is spent once, not granted again with each request (many small
    # batches, two tabs or two devices at once, a replayed batch never add up to more than the clock).
    now_utc = now.astimezone(timezone.utc)
    floor = now_utc - timedelta(seconds=MAX_BATCH)
    last = db.scalar(select(func.max(TimeSpent.updated_at)).where(TimeSpent.user_id == user.id))
    spent_to = max(floor, _as_utc(last)) if last is not None else floor
    allowance = int(max(0, min(MAX_BATCH, (now_utc - spent_to).total_seconds() + SLACK)))

    # Merge the entries per (day, activity) first.
    wanted: dict[tuple[date, str], int] = {}
    for e in entries:
        d = e["day"]
        if d not in accepted_days:
            continue
        key = (d, activity_of(e["activity"]))
        wanted[key] = wanted.get(key, 0) + max(0, min(MAX_ENTRY, int(e["seconds"])))

    rows = {
        (r.day, r.activity): r
        for r in db.scalars(select(TimeSpent).where(TimeSpent.user_id == user.id, TimeSpent.day.in_(accepted_days)))
    }
    used = {d: sum(r.seconds for (rd, _), r in rows.items() if rd == d) for d in accepted_days}
    kept = 0
    touched: list[TimeSpent] = []
    for (d, activity), seconds in sorted(wanted.items(), key=lambda kv: (kv[0][0], ACTIVITIES.index(kv[0][1]))):
        room = min(allowance - kept, day_capacity(d, now) - used[d])
        add = max(0, min(seconds, room))
        if add <= 0:
            continue
        row = rows.get((d, activity))
        if row is None:
            row = TimeSpent(user_id=user.id, day=d, activity=activity, seconds=0)
            db.add(row)
            rows[(d, activity)] = row
        row.seconds += add
        used[d] += add
        kept += add
        touched.append(row)
    stamp = spent_to + timedelta(seconds=kept)
    for row in touched:
        row.updated_at = stamp
    if kept:
        try:
            db.commit()
        except IntegrityError:  # two batches at once created the same row: drop this one (a few seconds)
            db.rollback()
            kept = 0
    return {"kept": kept, "today": day_summary(db, user, today)}


def day_summary(db: Session, user: User, d: date) -> dict:
    by = {r.activity: r.seconds for r in db.scalars(
        select(TimeSpent).where(TimeSpent.user_id == user.id, TimeSpent.day == d))}
    activities = {a: by[a] for a in ACTIVITIES if by.get(a)}
    return {"day": d.isoformat(), "total": sum(activities.values()), "activities": activities}


def today(db: Session, user: User, now: datetime) -> dict:
    return day_summary(db, user, days.today(now))


def summary(db: Session, user: User, now: datetime) -> dict:
    """For Mon bilan: seconds per day over 30 days by activity, and per activity this week and last week."""
    today_ = days.today(now)
    monday = days.week_bounds(today_)[0]
    last_monday = monday - timedelta(days=7)
    first = min(today_ - timedelta(days=WINDOW_DAYS - 1), last_monday)
    rows = list(db.scalars(select(TimeSpent).where(TimeSpent.user_id == user.id, TimeSpent.day >= first)))
    since = db.scalar(select(func.min(TimeSpent.day)).where(TimeSpent.user_id == user.id))

    window = [today_ - timedelta(days=i) for i in range(WINDOW_DAYS - 1, -1, -1)]
    per_day = {d: {} for d in window}
    this_week = dict.fromkeys(ACTIVITIES, 0)
    last_week = dict.fromkeys(ACTIVITIES, 0)
    for r in rows:
        if r.day in per_day:
            per_day[r.day][r.activity] = per_day[r.day].get(r.activity, 0) + r.seconds
        if r.activity in this_week:
            if monday <= r.day <= today_:
                this_week[r.activity] += r.seconds
            elif last_monday <= r.day < monday:
                last_week[r.activity] += r.seconds
    return {
        "since": since.isoformat() if since else None,
        "activities": list(ACTIVITIES),
        "days": [{"day": d.isoformat(), "total": sum(by.values()), "by": by} for d, by in per_day.items()],
        "this_week": this_week,
        "last_week": last_week,
        "week": monday.isoformat(),
    }
