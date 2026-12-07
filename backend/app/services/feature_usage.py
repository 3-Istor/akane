"""Which features a learner really uses: for each feature of the Labo's catalogue, the Paris days it was used in a
window, and the last one. Computed at each request from what is already stored (events, time spent per activity,
reviews of reading cards, stories finished, episodes played), never stored twice.

A feature counts as used on a day when one of its own events, one of its screens (a `screen_view` event) or one of
its own rows falls on it. Opening or voting in the Labo is not using a feature. Read by the learner (Mes fonctions)
and by admins (the dashboard), never shown to anyone else.
"""

import math
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import case, select
from sqlalchemy.orm import Session

from app.models import Card, EpisodeView, Event, Profile, ReviewLog, StoryRead, TimeSpent, User
from app.services import days

# feature id of frontend/src/lib/features.js -> (screens of router.js, event names, activities of time_spent)
SIGNALS: dict[str, tuple[set[str], set[str], set[str]]] = {
    "typed_reading": (set(), {"hint_shown", "golden_error"}, set()),
    "stories": ({"stories", "story"}, set(), {"story"}),
    "audio": (set(), {"audio_play"}, set()),
    "pitfalls": ({"pitfalls", "mistakes"}, set(), set()),
    "profile": ({"profile"}, set(), set()),
    "placement": ({"placement"}, {"pretest_done"}, set()),
    "kana_path": ({"kana"}, {"kana_open"}, set()),
    "bilan": ({"bilan", "bilanView", "bilanWord"}, {"bilan_open", "bilan_export"}, set()),
    "quartiers": ({"quartiers"}, set(), set()),
    "golden": (set(), {"golden_error"}, set()),
    "hint": (set(), {"hint_shown"}, set()),
    "jlpt": ({"jlpt", "jlptTest", "jlptDrill", "jlptListening"}, {"jlpt_test", "jlpt_drill"}, {"jlpt"}),
    "furigana_fade": (set(), {"furigana_peek"}, set()),
    "story_quiz": (set(), {"quiz_done"}, set()),
    "mystery": (set(), {"mystery_seen", "mystery_found"}, set()),
    "kon_learns": (set(), {"kon_lesson"}, set()),
    "vigil": ({"vigil"}, {"vigil_done", "vigil_wake"}, {"vigil"}),
    "survival": ({"survival"}, {"survival_add", "expedition_log"}, {"survival"}),
    "night_plan": (set(), {"night_plan_start", "night_plan_block"}, set()),
    "kanji": ({"kanjiList", "kanji"}, {"kanji_open", "kanji_trace", "kanji_guess"}, {"kanji"}),
    "writing": (
        {"writing", "writingDictation", "writingSentence", "writingPath", "writingKanji", "writingExpressions"},
        {"writing_open", "writing_done", "writing_slot"},
        {"writing"},
    ),
    "twins": ({"twins", "twin"}, {"twins_open", "twins_round"}, {"twins"}),
    "atelier": ({"atelier", "atelierLesson"}, {"atelier_open", "atelier_round"}, set()),
    "speaking": ({"scenes", "scene"}, {"scene_rate", "scene_claude"}, {"scenes"}),
    "monde": ({"monde"}, {"monde_open", "monde_step", "monde_quest_done", "monde_emote", "monde_visit"}, set()),
    "kon_notebook": ({"carnet"}, {"carnet_open"}, set()),
    "kon_extra": ({"konExtra"}, {"kon_extra_start", "kon_extra_done", "kon_extra_answer"}, set()),
    "episodes": ({"episodes", "episode"}, {"episode_start", "episode_finish"}, set()),
    "ear_dojo": ({"dojo"}, set(), {"dojo"}),
    "village": ({"village", "place", "ideas", "villager"}, {"place_post", "village_react", "idea_post"}, set()),
}
NOT_USING = {"lab_open", "lab_vote", "lab_toggle", "suggestion_shown", "suggestion_click", "suggestion_dismiss", "perf",
             "session_step"}
WINDOW_MAX = 180


def _start(day: date) -> datetime:
    return datetime.combine(day, datetime.min.time(), tzinfo=days.PARIS).astimezone(timezone.utc)


def _paris_day(at: datetime) -> date:
    if at.tzinfo is None:
        at = at.replace(tzinfo=timezone.utc)
    return days.today(at)


def used_days_by_user(db: Session, user_ids: list[int], now: datetime, window: int = 30) -> dict[int, dict[str, set[date]]]:
    """user id -> feature id -> the Paris days of the last `window` (today included) it was used. One query per
    source for every user given (the dashboard asks for all of them at once)."""
    window = max(1, min(window, WINDOW_MAX))
    today = days.today(now)
    first = today - timedelta(days=window - 1)
    since = _start(first)
    out: dict[int, dict[str, set[date]]] = {uid: {f: set() for f in SIGNALS} for uid in user_ids}
    if not user_ids:
        return out
    by_screen: dict[str, list[str]] = {}
    by_name: dict[str, list[str]] = {}
    by_activity: dict[str, list[str]] = {}
    for feature, (screens, names, activities) in SIGNALS.items():
        for s in screens:
            by_screen.setdefault(s, []).append(feature)
        for n in names:
            by_name.setdefault(n, []).append(feature)
        for a in activities:
            by_activity.setdefault(a, []).append(feature)

    screen = case((Event.name == "screen_view", Event.props["screen"].as_string()), else_=None)
    rows = db.execute(
        select(Event.user_id, Event.created_at, Event.name, Event.feature, screen).where(
            Event.user_id.in_(user_ids), Event.created_at >= since, Event.name.not_in(NOT_USING)
        )
    )
    for uid, at, name, feature, seen in rows:
        mine = out[uid]
        day = _paris_day(at)
        hits = list(by_name.get(name, []))
        if seen:
            hits += by_screen.get(seen, [])
        if feature in mine and name != "screen_view":
            hits.append(feature)
        for f in hits:
            mine[f].add(day)

    for uid, day, activity in db.execute(
        select(TimeSpent.user_id, TimeSpent.day, TimeSpent.activity).where(
            TimeSpent.user_id.in_(user_ids), TimeSpent.day >= first, TimeSpent.seconds > 0
        )
    ):
        for f in by_activity.get(activity, []):
            out[uid][f].add(day)

    # A typed reading is a review of a reading card.
    for uid, at in db.execute(
        select(ReviewLog.user_id, ReviewLog.reviewed_at)
        .join(Card, Card.id == ReviewLog.card_id)
        .where(ReviewLog.user_id.in_(user_ids), ReviewLog.reviewed_at >= since, Card.kind == "reading")
    ):
        out[uid]["typed_reading"].add(_paris_day(at))
    for uid, at in db.execute(
        select(StoryRead.user_id, StoryRead.finished_at).where(StoryRead.user_id.in_(user_ids), StoryRead.finished_at >= since)
    ):
        if at is not None:
            out[uid]["stories"].add(_paris_day(at))
    for uid, at in db.execute(
        select(EpisodeView.user_id, EpisodeView.played_at).where(
            EpisodeView.user_id.in_(user_ids), EpisodeView.played_at >= since
        )
    ):
        if at is not None:
            out[uid]["episodes"].add(_paris_day(at))
    for mine in out.values():
        for f in mine:
            mine[f] = {d for d in mine[f] if first <= d <= today}
    return out


def used_days(db: Session, user_id: int, now: datetime, window: int = 30) -> dict[str, set[date]]:
    """feature id -> the Paris days of the last `window` (today included) it was used."""
    return used_days_by_user(db, [user_id], now, window)[user_id]


def _items(longest: dict[str, set[date]], now: datetime, window: int) -> list[dict]:
    first = days.today(now) - timedelta(days=window - 1)
    items = []
    for f in SIGNALS:
        ds = {d for d in longest[f] if d >= first}
        last_any = max(longest[f]) if longest[f] else None
        items.append({"id": f, "days": len(ds), "last": last_any.isoformat() if last_any else None, "ever": bool(longest[f])})
    # Most days first; among equal counts, the most recent first; never used last.
    items.sort(key=lambda x: (-x["days"], -(date.fromisoformat(x["last"]).toordinal() if x["last"] else 0)))
    return items


def summary(db: Session, user: User, now: datetime, window: int = 30) -> dict:
    """{window, features: [{id, days, last, ever}]}, most used first, then by last use, never used last."""
    return {"window": window, "features": _items(used_days(db, user.id, now, WINDOW_MAX), now, window)}


def admin_summary(db: Session, now: datetime, window: int = 30) -> dict:
    from app.services.events import admin_name

    nicknames = dict(db.execute(select(Profile.user_id, Profile.nickname)).all())
    users = db.scalars(select(User).order_by(User.id)).all()
    every = used_days_by_user(db, [u.id for u in users], now, WINDOW_MAX)
    return {
        "window": window,
        "users": [
            {"id": u.id, "name": admin_name(u, nicknames.get(u.id)), "features": _items(every[u.id], now, window)}
            for u in users
        ],
    }


# ------------------------------------------------------------------ field measures (event `perf`)

# What the app measures on the learner's own device (frontend/src/lib/rum.js): the slowest tap of a visit (INP), the
# largest paint (LCP), the time from Home's tap to the first card, a move between screens until the new one is ready
# (`akane:nav-ready`), and each API path as the
# browser saw it (a visit's median per path).
PERF_METRICS = ("inp", "lcp", "first_card", "nav", "api")


def _pct(values: list[float], p: float) -> int | None:
    if not values:
        return None
    s = sorted(values)  # nearest rank
    k = min(len(s) - 1, max(0, math.ceil(p * len(s)) - 1))
    return int(round(s[k]))


def perf(db: Session, now: datetime, window: int = 7) -> dict:
    """{window, metrics: [{metric, path, n, p50, p75, p95}], days: [{day, metric, p75}]} over every learner."""
    window = max(1, min(window, WINDOW_MAX))
    first = days.today(now) - timedelta(days=window - 1)
    groups: dict[tuple[str, str | None], list[float]] = {}
    by_day: dict[tuple[date, str], list[float]] = {}
    for at, props in db.execute(select(Event.created_at, Event.props).where(Event.name == "perf", Event.created_at >= _start(first))):
        if not isinstance(props, dict) or props.get("m") not in PERF_METRICS:
            continue
        value = props.get("v")
        if not isinstance(value, (int, float)) or not 0 <= value <= 120_000:
            continue
        path = props.get("p") if props["m"] == "api" and isinstance(props.get("p"), str) else None
        groups.setdefault((props["m"], path), []).append(float(value))
        if props["m"] != "api":
            by_day.setdefault((_paris_day(at), props["m"]), []).append(float(value))
    metrics = [
        {"metric": m, "path": p, "n": len(v), "p50": _pct(v, 0.5), "p75": _pct(v, 0.75), "p95": _pct(v, 0.95)}
        for (m, p), v in groups.items()
    ]
    metrics.sort(key=lambda x: (PERF_METRICS.index(x["metric"]), -(x["p75"] or 0)))
    series = [{"day": d.isoformat(), "metric": m, "p75": _pct(v, 0.75)} for (d, m), v in sorted(by_day.items())]
    return {"window": window, "metrics": metrics, "days": series}
