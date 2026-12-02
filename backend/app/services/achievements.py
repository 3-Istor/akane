"""Achievements (実績): the catalogue, and their evaluation from existing data.

`evaluate` runs after a review, a session completion, a finished story or the
placement test has been saved. It only computes the groups that still have a
locked achievement, with a few COUNT / GROUP BY queries (no card is loaded),
and every query is scoped to the user. Achievements are never taken back.
"""
import logging
from collections import Counter
from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Achievement, AnswerLog, DayLog, Story, StoryRead, User
from app.schemas.profile import AchievementBrief, AchievementOut
from app.services import cosmetics, days, kana, pitfalls, srs
from app.services import session as learning

logger = logging.getLogger("app.achievements")


def _a(key: str, kanji: str, title_fr: str, description_fr: str, group: str,
       title_en: str, description_en: str) -> dict:
    return {"key": key, "kanji": kanji, "title_fr": title_fr, "description_fr": description_fr, "group": group,
            "title_en": title_en, "description_en": description_en}


SOLID_STEPS = [(10, "芽"), (50, "葉"), (100, "木"), (250, "林"), (500, "森"), (1000, "山")]
READING_STEPS = [(10, "音"), (50, "声"), (100, "響")]
WEEK_STEPS = [(1, "灯", "Première semaine", "une semaine", "First week", "a week"),
              (4, "月", "Quatre semaines", "4 semaines", "Four weeks", "4 weeks"),
              (12, "季", "Douze semaines", "12 semaines", "Twelve weeks", "12 weeks")]
STORIES_STEP = 10

# Storytellers: kanji, French title and description end, English ones, and the story themes they tell.
STORYTELLERS = {
    "obaachan": ("味", "Les histoires de la grand-mère", "de cuisine de la grand-mère",
                 "Grandma's stories", "Grandma's cooking stories", ("cuisine",)),
    "yuki": ("茶", "Les histoires de Yuki", "sur le thé de Yuki",
             "Yuki's stories", "Yuki's tea stories", ("thé",)),
    "gensan": ("史", "Les histoires de Gen-san", "d'histoire et de culture de Gen-san",
               "Gen-san's stories", "Gen-san's history and culture stories", ("histoire", "culture")),
    "ken": ("旅", "Les histoires de Ken", "du quotidien et de voyage de Ken",
            "Ken's stories", "Ken's everyday and travel stories", ("quotidien", "voyage")),
}


def _number(n: int) -> str:
    return f"{n:,}".replace(",", " ")


def _number_en(n: int) -> str:
    return f"{n:,}"


CATALOG: list[dict] = [
    _a("premiere-seance", "初", "Première séance", "Finir sa première séance.", "premiers-pas",
       "First session", "Finish your first session."),
    _a("premiere-histoire", "読", "Première histoire", "Lire une histoire jusqu'au bout.", "premiers-pas",
       "First story", "Read a story to the very end."),
    _a("placement", "測", "Point de départ", "Faire le test de placement.", "premiers-pas",
       "Starting point", "Take the placement test."),
    *[
        _a(f"solides-{n}", k, f"{_number(n)} mots retenus",
           f"Avoir {_number(n)} mots retenus : vérifiés, et dont tu te souviens encore après trois semaines.", "mots",
           f"{_number_en(n)} words remembered",
           f"Remember {_number_en(n)} words: checked, and still there after three weeks.")
        for n, k in SOLID_STEPS
    ],
    *[
        _a(f"lectures-{n}", k, f"{n} lectures retenues",
           f"Savoir lire {n} mots en kanji, et t'en souvenir encore après trois semaines.", "lectures",
           f"{n} readings remembered",
           f"Know how to read {n} kanji words, and still remember after three weeks.")
        for n, k in READING_STEPS
    ],
    *[
        _a(f"semaines-{n}", k, title, f"Atteindre l'objectif de 5 jours sur 7 pendant {what}.", "semaines",
           title_en, f"Reach the goal of 5 days out of 7 for {what_en}.")
        for n, k, title, what, title_en, what_en in WEEK_STEPS
    ],
    _a(f"histoires-{STORIES_STEP}", "話", "Dix histoires", "Lire dix histoires.", "histoires",
       "Ten stories", "Read ten stories."),
    _a("histoires-toutes", "巻", "Toutes les histoires", "Lire toutes les histoires.", "histoires",
       "Every story", "Read every story."),
    *[
        _a(f"conteur-{who}", k, title, f"Lire toutes les histoires {what}.", "histoires",
           title_en, f"Read all of {what_en}.")
        for who, (k, title, what, title_en, what_en, _) in STORYTELLERS.items()
    ],
    _a("piege-vaincu", "克", "Piège vaincu",
       "Bien lire un mot qui était un piège, jusqu'à ce qu'il n'en soit plus un.", "pieges",
       "Pitfall overcome", "Read a pitfall word right until it stops being one."),
    _a("leve-tot", "朝", "Lève-tôt", "Finir une séance avant 8 h.", "moments",
       "Early bird", "Finish a session before 8 am."),
    _a("oiseau-de-nuit", "夜", "Oiseau de nuit", "Finir une séance après 22 h.", "moments",
       "Night owl", "Finish a session after 10 pm."),
    _a("neige", "雪", "Jour de neige", "Finir une séance entre décembre et février.", "moments",
       "Snow day", "Finish a session between December and February."),
    _a("nouvel-an", "福", "Nouvel An", "Finir une séance le 1er janvier.", "moments",
       "New Year", "Finish a session on January 1st."),
]
BY_KEY = {a["key"]: a for a in CATALOG}

# Paris hours: lève-tôt from 04:00 to 07:59, oiseau de nuit from 22:00 to 03:59.
EARLY_FROM, EARLY_UNTIL, NIGHT_FROM = 4, 8, 22
SNOW_MONTHS = {12, 1, 2}


def title_of(key: str, lang: str = "fr") -> str:
    return BY_KEY[key]["title_en" if lang == "en" else "title_fr"]


def description_of(key: str, lang: str = "fr") -> str:
    return BY_KEY[key]["description_en" if lang == "en" else "description_fr"]


def brief(key: str, lang: str = "fr") -> AchievementBrief:
    """The API's `title_fr` carries the title in `lang`."""
    a = BY_KEY[key]
    return AchievementBrief(
        key=key, kanji=a["kanji"], title_fr=title_of(key, lang), unlocks=cosmetics.unlocked_by(key, lang)
    )


def unlocked_keys(db: Session, user: User) -> set[str]:
    return set(db.scalars(select(Achievement.key).where(Achievement.user_id == user.id)))


def unlocked_at(db: Session, user: User) -> dict[str, datetime]:
    rows = db.execute(
        select(Achievement.key, Achievement.unlocked_at).where(Achievement.user_id == user.id)
    ).all()
    return {k: srs.as_utc(at) for k, at in rows}


def list_achievements(db: Session, user: User, lang: str = "fr") -> list[AchievementOut]:
    done = unlocked_at(db, user)
    return [
        AchievementOut(
            key=a["key"],
            kanji=a["kanji"],
            title_fr=title_of(a["key"], lang),
            description_fr=description_of(a["key"], lang),
            group=a["group"],
            unlocked_at=done.get(a["key"]),
            unlocks=cosmetics.unlocked_by(a["key"], lang),
        )
        for a in CATALOG
    ]


# Evaluation, one function per group: each returns the keys of its group now met.


def _first_steps(db: Session, user: User, reads: int) -> set[str]:
    met = set()
    if db.scalar(select(DayLog.id).where(DayLog.user_id == user.id).limit(1)) is not None:
        met.add("premiere-seance")
    if reads:
        met.add("premiere-histoire")
    if user.placement_done:
        met.add("placement")
    return met


def _words(db: Session, user: User) -> set[str]:
    n = learning.solid_count(db, user, srs.MEANING)
    return {f"solides-{step}" for step, _ in SOLID_STEPS if n >= step}


def _readings(db: Session, user: User) -> set[str]:
    n = learning.solid_count(db, user, srs.READING)
    return {f"lectures-{step}" for step, _ in READING_STEPS if n >= step}


def _weeks(db: Session, user: User) -> set[str]:
    # One date per completed day: a few hundred rows at most.
    per_week = Counter(
        days.week_bounds(d)[0] for d in db.scalars(select(DayLog.day).where(DayLog.user_id == user.id))
    )
    done = sum(1 for n in per_week.values() if n >= learning.WEEK_GOAL)
    return {f"semaines-{n}" for n, *_ in WEEK_STEPS if done >= n}


def _stories(db: Session, user: User, reads: int) -> set[str]:
    met = set()
    if reads >= STORIES_STEP:
        met.add(f"histoires-{STORIES_STEP}")
    total = dict(db.execute(select(Story.theme, func.count(Story.id)).group_by(Story.theme)).all())
    read = dict(
        db.execute(
            select(Story.theme, func.count(StoryRead.id))
            .join(Story, Story.id == StoryRead.story_id)
            .where(StoryRead.user_id == user.id)
            .group_by(Story.theme)
        ).all()
    )
    if total and all(read.get(t, 0) >= n for t, n in total.items()):
        met.add("histoires-toutes")
    for who, (*_, themes) in STORYTELLERS.items():
        told = sum(total.get(t, 0) for t in themes)
        if told and all(read.get(t, 0) >= total.get(t, 0) for t in themes):
            met.add(f"conteur-{who}")
    return met


# Without a word to look at, "was a pitfall" is read over two pitfall windows:
# a word stops being one when its errors leave the current window.
PITFALL_LOOKBACK_DAYS = 2 * pitfalls.WINDOW_DAYS


def _pitfall_vanquished(db: Session, user: User, now: datetime, item_ids: set[int] | None) -> set[str]:
    """A word that was a pitfall, is not one any more (pitfalls.py rules), and
    whose latest typed answer is correct. `item_ids`: only these words (the one
    just answered); otherwise every word answered in the last two windows."""
    since = None if item_ids is not None else now - timedelta(days=PITFALL_LOOKBACK_DAYS)
    was = pitfalls.pitfall_item_ids(db, user, since, item_ids)
    if not was:
        return set()
    now_window = now - timedelta(days=pitfalls.WINDOW_DAYS)
    candidates = was - pitfalls.pitfall_item_ids(db, user, now_window, was)
    if not candidates:
        return set()
    latest: dict[int, str] = {}
    for item_id, verdict in db.execute(
        select(AnswerLog.item_id, AnswerLog.verdict)
        .where(AnswerLog.user_id == user.id, AnswerLog.item_id.in_(candidates))
        .order_by(AnswerLog.created_at.desc(), AnswerLog.id.desc())
    ):
        latest.setdefault(item_id, verdict)
    return {"piege-vaincu"} if kana.CORRECT in latest.values() else set()


def _moments(session_at: datetime) -> set[str]:
    local = session_at.astimezone(days.PARIS)
    met = set()
    if EARLY_FROM <= local.hour < EARLY_UNTIL:
        met.add("leve-tot")
    if local.hour >= NIGHT_FROM or local.hour < EARLY_FROM:
        met.add("oiseau-de-nuit")
    if local.month in SNOW_MONTHS:
        met.add("neige")
    if (local.month, local.day) == (1, 1):
        met.add("nouvel-an")
    return met


GROUPS = list(dict.fromkeys(a["group"] for a in CATALOG))
# What each action can change. Moments need a session completion.
ON_REVIEW = {"mots", "lectures"}
ON_TYPED_REVIEW = ON_REVIEW | {"pieges"}
ON_COMPLETE = {"premiers-pas", "semaines", "moments"}
ON_STORY = {"premiers-pas", "histoires"}
ON_PLACEMENT = {"premiers-pas"}
ON_CATCH_UP = set(GROUPS) - {"moments"}


def _met(db: Session, user: User, now: datetime, groups: set[str], session_at, item_ids) -> set[str]:
    met: set[str] = set()
    reads = None
    if groups & {"premiers-pas", "histoires"}:
        reads = db.scalar(select(func.count(StoryRead.id)).where(StoryRead.user_id == user.id)) or 0
    checks = {
        "premiers-pas": lambda: _first_steps(db, user, reads),
        "mots": lambda: _words(db, user),
        "lectures": lambda: _readings(db, user),
        "semaines": lambda: _weeks(db, user),
        "histoires": lambda: _stories(db, user, reads),
        "pieges": lambda: _pitfall_vanquished(db, user, now, item_ids),
        "moments": lambda: _moments(session_at) if session_at is not None else set(),
    }
    for group in GROUPS:
        if group not in groups:
            continue
        try:
            met |= checks[group]()
        except Exception:
            logger.exception("achievement group evaluation failed")
            db.rollback()
    return met


def evaluate(
    db: Session,
    user: User,
    now: datetime,
    groups: set[str] | None = None,
    session_at: datetime | None = None,
    item_ids: set[int] | None = None,
) -> list[str]:
    """Insert the achievements now met and not yet unlocked; return their keys
    in catalogue order. Only `groups` are computed (all when None), and only
    those that still hold a locked achievement. `session_at` is the moment of
    a session completion: moments are only met then. `item_ids` limits the
    pitfall check to the words just answered."""
    have = unlocked_keys(db, user)
    missing = {a["group"] for a in CATALOG if a["key"] not in have}
    if groups is not None:
        missing &= groups
    if not missing:
        return []
    met = _met(db, user, now, missing, session_at, item_ids)

    new = []
    for a in CATALOG:
        key = a["key"]
        if key not in met or key in have:
            continue
        db.add(Achievement(user_id=user.id, key=key, unlocked_at=now))
        try:
            db.commit()
            new.append(key)
        except IntegrityError:
            db.rollback()  # a concurrent request unlocked it first
        except Exception:
            db.rollback()  # keep the keys already committed, try the next ones
            logger.exception("achievement insert failed")
    return new


def unlock(
    db: Session,
    user: User,
    now: datetime,
    groups: set[str] | None = None,
    session_at: datetime | None = None,
    item_ids: set[int] | None = None,
    lang: str = "fr",
) -> list[AchievementBrief]:
    """Evaluate after a learning action has been saved. Never fails the action:
    an error is logged and nothing is reported as unlocked. Titles in `lang`."""
    try:
        return [brief(k, lang) for k in evaluate(db, user, now, groups, session_at, item_ids)]
    except Exception:
        logger.exception("achievement evaluation failed")
        db.rollback()
        return []
