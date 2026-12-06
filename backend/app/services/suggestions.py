"""Et maintenant ? (docs/superpowers/specs/2026-12-03-et-maintenant-design.md): once the day's session is done,
at most three calm suggestions on Home. Two kinds:

- useful now: fixed rules, checked in a fixed order (the evening vigil, a twin group due, a sentence of today's
  story to write, the scene of a story read today or yesterday, the kanji I keep missing, the ear dojo, the JLPT);
- discover: a feature being tested, switched on, that the learner never tried (from their own events and data).

Order: one useful, one discover, another useful. A suggestion dismissed ("Pas aujourd'hui") stays away that day and
the next; one shown yesterday and neither clicked nor dismissed (ignored) is not shown again today; one clicked today
is done for today. Shown and clicked are usage events sent by the app; a dismissal is written here. Everything is read
from the learner's own rows only, and the answer holds ids, links and content (titles, words), nothing anyone wrote.
The night plan has its own card on Home and is never repeated here."""
from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import case, select
from sqlalchemy.orm import Session

from app.models import (
    DayLog, EarTrial, Event, ExpeditionLog, JlptAttempt, JlptResponse, ScenePractice, Story, StoryRead, TwinRound,
    User, WritingChar,
)
from app.services import days, episodes, scenes, twins, vigil, writing
from app.services import session as _session  # noqa: F401  first: jlpt and night import each other through it
from app.services import jlpt
from app.services.events import add_event, flags_of
from app.services.language import FR

FEATURE = "suggestions"  # the `feature` of the shown / click / dismiss events
SHOWN, CLICK, DISMISS = "suggestion_shown", "suggestion_click", "suggestion_dismiss"
MAX_USEFUL = 2
MAX_DISCOVER = 1
MAX_KANJI = 5

# The features one can discover, in the order they are offered: flag -> (link, screens that count as a visit,
# event names that count as use). Any event with the feature's name counts too, except opening or voting in the Labo.
DISCOVER: dict[str, tuple[str, set[str], set[str]]] = {
    "kanji": ("#/kanji", {"kanjiList", "kanji"}, set()),
    "twins": ("#/jumeaux", {"twins", "twin"}, set()),
    "writing": ("#/ecrire", {"writing", "writingDictation", "writingSentence"}, set()),
    "speaking": ("#/scenes", {"scenes", "scene"}, set()),
    "jlpt": ("#/jlpt", {"jlpt", "jlptTest", "jlptDrill"}, {"jlpt_test", "jlpt_drill"}),
    "survival": ("#/survie", {"survival"}, set()),
    "ear_dojo": ("#/dojo", {"dojo"}, set()),
}
NOT_TRYING = {"lab_open", "lab_vote", "lab_toggle", SHOWN, CLICK, DISMISS}

USEFUL = ("vigil", "episode", "twins", "write", "scene", "kanji_missed", "dojo", "jlpt_first", "jlpt_retest")
IDS = set(USEFUL) | {f"try_{f}" for f in DISCOVER}


class UnknownSuggestion(Exception):
    pass


def _start(day: date) -> datetime:
    return datetime.combine(day, time(0), tzinfo=days.PARIS).astimezone(timezone.utc)


def _out(id_: str, kind: str, feature: str, href: str, vars_: dict | None = None) -> dict:
    return {"id": id_, "kind": kind, "feature": feature, "href": href, "vars": vars_ or {}}


# ------------------------------------------------------------------ useful now


def _vigil(db, user, now, lang, flags, ctx):
    if not flags["vigil"]:
        return None
    status = vigil.status(db, user, now, lang)
    if not status["available"]:
        return None
    return _out("vigil", "useful", "vigil", "#/veillee", {"n": len(status["words"])})


def _episode(db, user, now, lang, flags, ctx):
    # A new episode of the lore, in its turn (one a week at most): its own switch, checked by new_episode.
    if not flags["episodes"]:
        return None
    found = episodes.new_episode(db, user, now)
    if found is None:
        return None
    return _out("episode", "useful", "episodes", f"#/episodes/{found['id']}", {"title": found["title_jp"]})


def _twins(db, user, now, lang, flags, ctx):
    if not flags["twins"]:
        return None
    due = [g for g in twins.list_groups(db, user, now, lang)["groups"] if g["due_now"]]
    if not due:
        return None
    g = due[0]
    return _out("twins", "useful", "twins", f"#/jumeaux/{g['key']}", {"words": "・".join(w["jp"] for w in g["words"])})


def _reads_since(db, user, since: datetime) -> list[tuple[str, datetime]]:
    return db.execute(
        select(Story.slug, StoryRead.finished_at)
        .join(StoryRead, StoryRead.story_id == Story.id)
        .where(StoryRead.user_id == user.id, StoryRead.finished_at >= since)
        .order_by(StoryRead.finished_at.desc(), Story.slug)
    ).all()


def _write(db, user, now, lang, flags, ctx):
    if not flags["writing"]:
        return None
    for slug, _ in _reads_since(db, user, ctx["today_start"]):
        found = writing.sentences(db, user, lang, slug).sentences
        if found:
            return _out("write", "useful", "writing", f"#/ecrire/phrase?story={slug}&mode=copy",
                        {"sentence": found[0].text})
    return None


def _scene(db, user, now, lang, flags, ctx):
    if not flags["speaking"]:
        return None
    rows = list(db.scalars(select(ScenePractice).where(ScenePractice.user_id == user.id)))
    found = scenes.suggestion(db, user, rows, now, lang, since=ctx["today_start"] - timedelta(days=1))
    if found is None:
        return None
    return _out("scene", "useful", "speaking", f"#/scenes/{found['scene']}",
                {"scene": found["title"], "story": found["story_title"]})


def _kanji_missed(db, user, now, lang, flags, ctx):
    if not flags["writing"]:
        return None
    chars = [m.char for m in writing.misses(db, user, lang).kanji[:MAX_KANJI]]
    if not chars:
        return None
    return _out("kanji_missed", "useful", "writing", f"#/ecrire/dictee?kanji={','.join(chars)}",
                {"kanji": "・".join(chars)})


def _dojo(db, user, now, lang, flags, ctx):
    # Never tried, the dojo is a discovery rather than a practice to come back to.
    if not flags["ear_dojo"] or not ctx["dojo_audio"] or "ear_dojo" not in ctx["tried"]:
        return None
    today = db.scalar(select(EarTrial.id).where(EarTrial.user_id == user.id, EarTrial.created_at >= ctx["today_start"]))
    if today is not None:
        return None
    return _out("dojo", "useful", "ear_dojo", "#/dojo")


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _jlpt(db, user, now, lang, flags, ctx):
    if not flags["jlpt"]:
        return None
    finished = db.scalars(select(JlptAttempt.finished_at).where(
        JlptAttempt.user_id == user.id, JlptAttempt.finished_at.is_not(None))).all()
    if jlpt.open_attempt(db, user, now) is not None:
        return None  # a test under way is finished from the JLPT screen; no nudge on top of it
    if not finished:
        return _out("jlpt_first", "useful", "jlpt", "#/jlpt")
    finished = sorted(_aware(f) for f in finished)
    since = now - finished[-1]
    if since < jlpt.RETEST_AFTER:
        return None
    return _out("jlpt_retest", "useful", "jlpt", "#/jlpt", {"n": since.days})


RULES = (_vigil, _episode, _twins, _write, _scene, _kanji_missed, _dojo, _jlpt)


# ------------------------------------------------------------------ discover


def tried(db: Session, user: User) -> set[str]:
    """The discoverable features this learner has used: an event of theirs, a screen seen, or a row of their own."""
    out: set[str] = set()
    by_name = {name: f for f, (_, _, names) in DISCOVER.items() for name in names}
    by_screen = {screen: f for f, (_, screens, _) in DISCOVER.items() for screen in screens}
    # One aggregate query on the (user_id, created_at) index: the distinct (name, feature, screen) triples of this
    # learner, a few dozen rows at most, never every event they sent.
    screen = case((Event.name == "screen_view", Event.props["screen"].as_string()), else_=None)
    rows = db.execute(
        select(Event.name, Event.feature, screen).distinct()
        .where(Event.user_id == user.id, Event.name.not_in(NOT_TRYING))
    )
    for name, feature, seen in rows:
        if feature in DISCOVER:
            out.add(feature)
        if name in by_name:
            out.add(by_name[name])
        if seen in by_screen:
            out.add(by_screen[seen])
    owned = {
        "twins": TwinRound, "writing": WritingChar, "speaking": ScenePractice, "jlpt": JlptResponse,
        "survival": ExpeditionLog, "ear_dojo": EarTrial,
    }
    for feature, model in owned.items():
        if feature not in out and db.scalar(select(model.id).where(model.user_id == user.id).limit(1)) is not None:
            out.add(feature)
    return out


def _discover(db, user, flags, ctx) -> list[dict]:
    done = ctx["tried"]
    out = []
    for feature, (href, _, _) in DISCOVER.items():
        if not flags.get(feature) or feature in done:
            continue
        if feature == "ear_dojo" and not ctx["dojo_audio"]:
            continue
        out.append(_out(f"try_{feature}", "discover", feature, href))
    return out


# ------------------------------------------------------------------ memory: shown, clicked, dismissed


def _memory(db: Session, user: User, today: date) -> tuple[set[str], set[str]]:
    """(ids kept away today: dismissed today or yesterday, clicked today; ids ignored yesterday)."""
    yesterday = today - timedelta(days=1)
    rows = db.execute(
        select(Event.name, Event.props, Event.created_at).where(
            Event.user_id == user.id, Event.name.in_((SHOWN, CLICK, DISMISS)), Event.created_at >= _start(yesterday))
    ).all()
    dismissed, clicked_today, shown_y, clicked_y = set(), set(), set(), set()
    for name, props, at in rows:
        sid = props.get("id") if isinstance(props, dict) else None
        if sid not in IDS:
            continue
        day = days.today(_aware(at))
        if name == DISMISS:
            dismissed.add(sid)
        elif name == CLICK and day == today:
            clicked_today.add(sid)
        elif name == CLICK:
            clicked_y.add(sid)
        elif name == SHOWN and day == yesterday:
            shown_y.add(sid)
    return dismissed | clicked_today, shown_y - clicked_y - dismissed


def suggest(db: Session, user: User, now: datetime, lang: str = FR, dojo_audio: bool = False) -> dict:
    today = days.today(now)
    if db.scalar(select(DayLog.id).where(DayLog.user_id == user.id, DayLog.day == today)) is None:
        return {"done": False, "items": []}
    flags = flags_of(user)
    ctx = {"today_start": _start(today), "dojo_audio": dojo_audio, "tried": tried(db, user)}
    away, ignored = _memory(db, user, today)
    skip = away | ignored

    useful = []
    for rule in RULES:
        if len(useful) >= MAX_USEFUL:
            break
        found = rule(db, user, now, lang, flags, ctx)
        if found is not None and found["id"] not in skip:
            useful.append(found)
    taken = {s["feature"] for s in useful}
    discover = [s for s in _discover(db, user, flags, ctx) if s["id"] not in skip and s["feature"] not in taken]
    discover = discover[:MAX_DISCOVER]

    items = useful[:1] + discover + useful[1:]
    return {"done": True, "items": items}


def dismiss(db: Session, user: User, suggestion: str, now: datetime) -> None:
    if suggestion not in IDS:
        raise UnknownSuggestion(suggestion)
    add_event(db, user, DISMISS, now, feature=FEATURE, props={"id": suggestion})
    db.commit()
