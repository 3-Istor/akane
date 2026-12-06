"""La boucle de nuit: what the night agent may read (an aggregated digest of a chosen learner), the plan it may
write (validated against the content and the learner's cards), and how the app applies that plan.
Design: docs/superpowers/specs/2026-12-02-boucle-de-nuit-design.md. Nothing here calls a model: the agent runs
on the platform and reaches these functions only through the MCP tools in app/mcp_server.py."""
import json
import math
import re
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import case, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.content.dojo import CONTRASTS
from app.content.jlpt import LISTENING, LISTENING_DB, SECTIONS
from app.models import (
    AnswerLog, Card, DayLog, EarTrial, Event, Item, JlptAttempt, JlptResponse, NightPlan, Profile, ReviewLog,
    Story, StoryRead, User,
)
from app.schemas.events import SERVER_EVENTS, EventName
from app.schemas.night import FIXED_BLOCKS, PlanIn
from app.services import atelier, bilan, days, events, findings, kana, kana_path, srs
from app.services.jlpt import weakest_section
from app.services.language import FR, pick

FLAG = "night_plan"
WINDOW_DAYS = 14
CONFUSION_DAYS = 30
EVENING_HOUR = 18  # from 18:00 Paris a plan is for the next day
REVIEW_STATE = 2  # fsrs.State.Review
# The agent resends its whole context at each step: the instructions and tool schemas at each of a learner's
# steps, and a digest stays in the context of the steps after it. Per learner, roughly:
# CONTEXT_FACTOR x (digest + plan) + OVERHEAD_TOKENS. An estimate for the admin, not a bill.
CONTEXT_FACTOR = 3
OVERHEAD_TOKENS = 1500
DEFAULT_TOKENS = 3500  # a chosen learner with no stored run yet
ADMIN_DAYS = 30
# Kana a learner typed, shown to the agent only when it is nothing but kana (never free text).
_TYPED_KANA = re.compile(r"^[ぁ-ゖァ-ヺー]{1,12}$")
# Feature switches the agent may plan around.
_PLAN_FLAGS = ("ear_dojo", "jlpt", "kon_learns", "story_quiz", "vigil")
_EVENT_NAMES = set(EventName.__args__) | set(SERVER_EVENTS)


class NotSelected(Exception):
    """The learner is not chosen for a night plan (or switched it off, or does not exist)."""


class PlanRejected(ValueError):
    """The plan names something that does not exist or is not the learner's."""


# ------------------------------------------------------------------ who

def opted_out(user: User) -> bool:
    return not events.flags_of(user)[FLAG]


def selected(user: User | None) -> bool:
    return user is not None and bool(user.ai_plan) and not opted_out(user)


def _learner(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if not selected(user):
        raise NotSelected(user_id)
    return user


def plan_day(now: datetime) -> date:
    """The Paris day a plan written now is for: today until 18:00, tomorrow after."""
    local = now.astimezone(days.PARIS)
    return local.date() + timedelta(days=1) if local.hour >= EVENING_HOUR else local.date()


def _start(day: date) -> datetime:
    return datetime.combine(day, time(0), tzinfo=days.PARIS).astimezone(timezone.utc)


def list_learners(db: Session, now: datetime) -> dict:
    users = db.scalars(select(User).where(User.ai_plan.is_(True)).order_by(User.id)).all()
    return {"day": plan_day(now).isoformat(), "learners": [u.id for u in users if selected(u)]}


def estimate_tokens(text: str) -> int:
    """A rough count for compact JSON mixing French, English and kana: one token for three characters."""
    return math.ceil(len(text) / 3)


def compact(data) -> str:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"), default=str)


# ------------------------------------------------------------------ the digest

def _rate(n: int, ok: int) -> float | None:
    return round(ok / n, 2) if n else None


def _retention(db: Session, user: User, since: datetime) -> dict:
    out = {kind: {"n": 0, "ok": None} for kind in (srs.MEANING, srs.READING)}
    for kind, n, ok in db.execute(
        select(Card.kind, func.count(ReviewLog.id), func.sum(case((ReviewLog.rating >= 2, 1), else_=0)))
        .join(Card, Card.id == ReviewLog.card_id)
        .where(ReviewLog.user_id == user.id, ReviewLog.reviewed_at >= since, ReviewLog.state_before == REVIEW_STATE)
        .group_by(Card.kind)
    ):
        if kind in out:
            out[kind] = {"n": n, "ok": _rate(n, int(ok or 0))}
    return out


def _due(db: Session, user: User, day: date) -> dict:
    end = _start(day + timedelta(days=1))
    rows = db.execute(
        select(Card.kind, Card.stability, Item.id, Item.jp, Item.reading)
        .join(Item, Item.id == Card.item_id)
        .where(Card.user_id == user.id, Card.due < end, Card.last_review.is_not(None))
    ).all()
    counts = {srs.MEANING: 0, srs.READING: 0}
    for r in rows:
        counts[r.kind] = counts.get(r.kind, 0) + 1
    fragile = sorted(rows, key=lambda r: (r.stability or 0, r.id))[:12]
    return {
        **counts,
        "fragile": [{"id": r.id, "jp": r.jp, "r": r.reading, "k": r.kind[0], "s": round(r.stability or 0, 1)}
                    for r in fragile],
    }


def _confusions(db: Session, user: User, now: datetime) -> list[dict]:
    count = func.count(AnswerLog.id)
    rows = db.execute(
        select(AnswerLog.item_id, AnswerLog.normalized, count, func.max(AnswerLog.confused_with_item_id))
        .where(AnswerLog.user_id == user.id, AnswerLog.verdict == kana.WRONG,
               AnswerLog.created_at >= now - timedelta(days=CONFUSION_DAYS))
        .group_by(AnswerLog.item_id, AnswerLog.normalized)
        .having(count >= 2)
        .order_by(count.desc(), AnswerLog.item_id)
        .limit(6)
    ).all()
    if not rows:
        return []
    items = {i.id: i for i in db.scalars(select(Item).where(Item.id.in_({r[0] for r in rows})))}
    out = []
    for item_id, typed, n, other in rows:
        item = items.get(item_id)
        if item is None:
            continue
        entry = {"id": item.id, "jp": item.jp, "r": item.reading, "n": n}
        if typed and _TYPED_KANA.match(typed):
            entry["typed"] = typed
        if other:
            entry["with"] = other
        out.append(entry)
    return out


def _dojo(db: Session, user: User, since: datetime) -> list[dict]:
    rows = db.execute(
        select(EarTrial.contrast, func.count(EarTrial.id), func.sum(case((EarTrial.correct, 1), else_=0)))
        .where(EarTrial.user_id == user.id, EarTrial.created_at >= since)
        .group_by(EarTrial.contrast)
    ).all()
    scored = [(_rate(n, int(ok or 0)), c, n) for c, n, ok in rows if c in CONTRASTS and n >= 8]
    return [{"c": c, "n": n, "ok": rate} for rate, c, n in sorted(scored) if rate < 0.85][:3]


def _jlpt(db: Session, user: User, since: datetime) -> dict | None:
    last = db.scalar(
        select(JlptAttempt).where(JlptAttempt.user_id == user.id, JlptAttempt.finished_at.is_not(None))
        .order_by(JlptAttempt.finished_at.desc(), JlptAttempt.id.desc())
    )
    drills = {}
    for section, n, ok in db.execute(
        select(JlptResponse.section, func.count(JlptResponse.id), func.sum(case((JlptResponse.correct, 1), else_=0)))
        .where(JlptResponse.user_id == user.id, JlptResponse.mode == "drill", JlptResponse.created_at >= since)
        .group_by(JlptResponse.section)
    ):
        # Listening drills are stored as section "listen" (a column of 8): named "listening" as everywhere else.
        name = LISTENING if section == LISTENING_DB else section
        if name in SECTIONS or name == LISTENING:
            drills[name] = {"n": n, "ok": _rate(n, int(ok or 0))}
    if last is None and not drills:
        return None
    return {"weakest": weakest_section(last.result if last else None),
            "last_test": days.today(srs.as_utc(last.finished_at)).isoformat() if last else None,
            "drills": drills}


def _stories(db: Session, user: User) -> dict:
    read = select(StoryRead.story_id).where(StoryRead.user_id == user.id)
    total = db.scalar(select(func.count(Story.id))) or 0
    done = db.scalar(select(func.count()).select_from(read.subquery())) or 0
    nxt = db.scalars(select(Story).where(Story.id.not_in(read)).order_by(Story.sort_order).limit(3)).all()
    return {"read": done, "total": total,
            "next": [{"slug": s.slug, "jp": s.title_jp, "lvl": s.level} for s in nxt]}


def _close_to_retained(db: Session, user: User) -> list[dict]:
    rows = db.execute(
        select(Item.id, Item.jp, Item.reading, Card.kind, Card.stability)
        .join(Item, Item.id == Card.item_id)
        .where(Card.user_id == user.id, Card.stability >= 10, Card.stability < srs.SOLID_DAYS)
        .order_by(Card.stability.desc(), Item.id)
        .limit(6)
    ).all()
    return [{"id": r.id, "jp": r.jp, "r": r.reading, "k": r.kind[0], "s": round(r.stability, 1)} for r in rows]


def _new_candidates(db: Session, user: User) -> list[dict]:
    has_card = select(Card.item_id).where(Card.user_id == user.id, Card.kind == srs.MEANING)
    items = db.scalars(
        select(Item).where(Item.id.not_in(has_card), Item.kind == "word").order_by(Item.freq_rank).limit(5)
    ).all()
    return [{"id": i.id, "jp": i.jp, "r": i.reading} for i in items]


def _usage(db: Session, user: User, since: datetime) -> dict:
    active = db.scalar(
        select(func.count(DayLog.id)).where(DayLog.user_id == user.id, DayLog.day >= days.today(since))
    ) or 0
    counts = db.execute(
        select(Event.name, func.count(Event.id))
        .where(Event.user_id == user.id, Event.created_at >= since)
        .group_by(Event.name)
        .order_by(func.count(Event.id).desc(), Event.name)
    ).all()
    # Only whitelisted names, never the client-chosen `feature` or `props`.
    return {"active_days": active, "events": {n: c for n, c in counts if n in _EVENT_NAMES and n != "screen_view"}}


def follow_up(db: Session, plan: NightPlan) -> dict:
    """What the learner did with a plan on its day (for the next night and the admin)."""
    start, end = _start(plan.day), _start(plan.day + timedelta(days=1))
    rows = db.execute(
        select(Event.name, Event.props).where(
            Event.user_id == plan.user_id, Event.created_at >= start, Event.created_at < end,
            Event.name.in_(("night_plan_seen", "night_plan_block")),
        )
    ).all()
    seen = any(name == "night_plan_seen" for name, _ in rows)
    opened = []
    for name, props in rows:
        block = (props or {}).get("block") if name == "night_plan_block" else None
        if block in (plan.blocks or []) and block not in opened:
            opened.append(block)
    focus = list(plan.focus_item_ids or [])
    reviewed = 0
    if focus:
        reviewed = db.scalar(
            select(func.count(func.distinct(Card.item_id)))
            .join(ReviewLog, ReviewLog.card_id == Card.id)
            .where(Card.user_id == plan.user_id, Card.item_id.in_(focus),
                   ReviewLog.reviewed_at >= start, ReviewLog.reviewed_at < end)
        ) or 0
    done = db.scalar(select(DayLog.id).where(DayLog.user_id == plan.user_id, DayLog.day == plan.day)) is not None
    return {
        "day": plan.day.isoformat(), "blocks": list(plan.blocks or []), "seen": seen, "opened": opened,
        "focus_reviewed": f"{reviewed}/{len(focus)}", "session_done": done,
        "followed": done and reviewed * 2 >= len(focus),
    }


def _last_plan(db: Session, user: User, before: date) -> dict | None:
    plan = db.scalar(
        select(NightPlan).where(NightPlan.user_id == user.id, NightPlan.day < before)
        .order_by(NightPlan.day.desc())
    )
    return follow_up(db, plan) if plan else None


EXTRA_DIGEST_DAYS = 3


def extra_digest(db: Session, user: User, now: datetime) -> dict | None:
    """Answers of Le petit plus de Kon over the last 3 days: {"n", "ok", "items": [[id, n, ok]]}, or None."""
    rows = db.scalars(select(Event.props).where(
        Event.user_id == user.id, Event.name == "kon_extra_answer",
        Event.created_at >= now - timedelta(days=EXTRA_DIGEST_DAYS))).all()
    per: dict[int, list[int]] = {}
    for props in rows:
        item = (props or {}).get("item")
        if not isinstance(item, int):
            continue
        acc = per.setdefault(item, [0, 0])
        acc[0] += 1
        acc[1] += bool((props or {}).get("ok"))
    if not per:
        return None
    top = sorted(per.items(), key=lambda kv: (-kv[1][0], kv[0]))[:8]
    return {"n": sum(v[0] for v in per.values()), "ok": sum(v[1] for v in per.values()),
            "items": [[i, n, ok] for i, (n, ok) in top]}


def build_digest(db: Session, user: User, now: datetime) -> dict:
    since = now - timedelta(days=WINDOW_DAYS)
    day = plan_day(now)
    flags = events.flags_of(user)
    return {
        "user_id": user.id,
        "day": day.isoformat(),
        "lang": user.language or FR,
        "new_per_day": user.new_per_day,
        "flags": {f: flags[f] for f in _PLAN_FLAGS},
        "retention_14d": _retention(db, user, since),
        "due": _due(db, user, day),
        "confusions": _confusions(db, user, now),
        "close_to_retained": _close_to_retained(db, user),
        "new_candidates": _new_candidates(db, user),
        "dojo_weak": _dojo(db, user, since),
        "jlpt": _jlpt(db, user, since),
        "stories": _stories(db, user),
        "usage_14d": _usage(db, user, since),
        "last_plan": _last_plan(db, user, day),
        # Mon bilan: weak families, leeches, words looked up but not retained, sound known but not the kanji,
        # sure vs guessing [n, ok], median time of right answers by card kind (numbers and item ids only).
        "bilan": bilan.digest_part(db, user, now),
        # Le petit plus de Kon: practice FSRS never sees (no review, no card moved), so the night knows it happened.
        "extra": extra_digest(db, user, now),
        # L'atelier des composants: components learned on the path, those due, the next lesson (characters only);
        # null when the learner switched it off.
        "atelier": atelier.digest(db, user, now) if flags["atelier"] else None,
        # Débutants: a learner on le chemin des kana, rows and kana read per script, kana due, lapses in 14 days;
        # null for a learner who reads kana.
        "kana": kana_path.digest(db, user, now),
    }


def digest(db: Session, user_id: int, now: datetime) -> dict:
    """The aggregated digest of a chosen learner. Raises NotSelected for anyone else."""
    return build_digest(db, _learner(db, user_id), now)


# ------------------------------------------------------------------ the plan

def _check_against_content(db: Session, user: User, plan: PlanIn) -> None:
    if "focus_reviews" in plan.blocks and not plan.focus_item_ids:
        raise PlanRejected("focus_reviews needs focus_item_ids: up to 8 ids from due.fragile, confusions, "
                           "close_to_retained or new_candidates")
    ids = set(plan.focus_item_ids)
    if ids:
        known = set(db.scalars(select(Item.id).where(Item.id.in_(ids))))
        missing = ids - known
        if missing:
            raise PlanRejected(f"unknown item ids: {sorted(missing)}")
        owned = set(db.scalars(select(Card.item_id).where(Card.user_id == user.id, Card.item_id.in_(ids))))
        new_words = set(db.scalars(select(Item.id).where(Item.id.in_(ids - owned), Item.kind == "word")))
        foreign = ids - owned - new_words
        if foreign:
            raise PlanRejected(f"item ids neither the learner's cards nor new words: {sorted(foreign)}")
    slugs = {b.split(":", 1)[1] for b in plan.blocks if b.startswith("story:")}
    if plan.story_slug:
        slugs.add(plan.story_slug)
    if slugs:
        known = set(db.scalars(select(Story.slug).where(Story.slug.in_(slugs))))
        if slugs - known:
            raise PlanRejected(f"unknown story slugs: {sorted(slugs - known)}")


def save_plan(db: Session, user_id: int, plan: PlanIn, now: datetime) -> dict:
    """Store the plan for the learner's next day, replacing one already stored for that day (idempotent).
    Raises NotSelected or PlanRejected."""
    user = _learner(db, user_id)
    _check_against_content(db, user, plan)
    try:
        # Le carnet de Kon: each finding checked against Mon bilan, its numbers computed here.
        checked = findings.check(db, user, plan.findings, now)
    except findings.FindingRejected as rejected:
        raise PlanRejected(str(rejected))
    day = plan_day(now)
    fields = plan.model_dump()
    est = (CONTEXT_FACTOR * (estimate_tokens(compact(build_digest(db, user, now))) + estimate_tokens(compact(fields)))
           + OVERHEAD_TOKENS)
    row = db.scalar(select(NightPlan).where(NightPlan.user_id == user.id, NightPlan.day == day))
    if row is None:
        row = NightPlan(user_id=user.id, day=day, created_at=now)
        db.add(row)
    row.focus_item_ids = fields["focus_item_ids"]
    row.story_slug = fields["story_slug"]
    row.blocks = fields["blocks"]
    row.message_fr = fields["message_fr"]
    row.message_en = fields["message_en"]
    row.rationale = fields["rationale"]
    row.findings = checked or None
    row.est_tokens = est
    row.updated_at = now
    try:
        db.commit()
    except IntegrityError:  # the same plan written twice at once: the other one stands
        db.rollback()
        row = db.scalar(select(NightPlan).where(NightPlan.user_id == user.id, NightPlan.day == day))
    return {"saved": True, "user_id": user.id, "day": day.isoformat(), "focus": len(row.focus_item_ids),
            "blocks": row.blocks, "findings": len(row.findings or []), "est_tokens": row.est_tokens}


# ------------------------------------------------------------------ the app side

def todays_plan(db: Session, user: User, now: datetime) -> NightPlan | None:
    if not selected(user):
        return None
    return db.scalar(select(NightPlan).where(NightPlan.user_id == user.id, NightPlan.day == days.today(now)))


def _block_out(block: str, flags: dict, stories: dict) -> dict | None:
    kind, _, arg = block.partition(":")
    if kind in FIXED_BLOCKS:
        if kind == "kon_learns" and not flags["kon_learns"]:
            return None
        return {"id": block, "kind": kind, "arg": None, "href": "#/session"}
    if kind == "dojo_contrast":
        return {"id": block, "kind": kind, "arg": arg, "href": "#/dojo"} if flags["ear_dojo"] else None
    if kind == "jlpt_drill":
        return {"id": block, "kind": kind, "arg": arg, "href": f"#/jlpt/drill/{arg}"} if flags["jlpt"] else None
    if kind == "story" and arg in stories:
        return {"id": block, "kind": kind, "arg": arg, "href": f"#/story/{arg}", "title_jp": stories[arg]}
    return None


def status(db: Session, user: User, now: datetime, lang: str = FR) -> dict:
    out = {"selected": bool(user.ai_plan), "opted_out": opted_out(user), "plan": None}
    plan = todays_plan(db, user, now)
    if plan is None:
        return out
    flags = events.flags_of(user)
    slugs = [b.split(":", 1)[1] for b in plan.blocks if b.startswith("story:")]
    stories = dict(db.execute(select(Story.slug, Story.title_jp).where(Story.slug.in_(slugs))).all()) if slugs else {}
    blocks = [b for b in (_block_out(x, flags, stories) for x in plan.blocks) if b]
    ids = list(plan.focus_item_ids or [])
    items = {i.id: i for i in db.scalars(select(Item).where(Item.id.in_(ids)))} if ids else {}
    out["plan"] = {
        "day": plan.day,
        "message": pick(plan.message_fr, plan.message_en, lang),
        "blocks": blocks,
        "focus": [{"id": i, "jp": items[i].jp, "reading": items[i].reading} for i in ids if i in items],
        "findings": len(plan.findings or []),
    }
    if flags["kon_extra"]:
        start = _start(days.today(now))
        out["extra_answers_today"] = db.scalar(select(func.count(Event.id)).where(
            Event.user_id == user.id, Event.name == "kon_extra_answer", Event.created_at >= start)) or 0
    return out


def focus_ids(db: Session, user: User, now: datetime) -> list[int]:
    plan = todays_plan(db, user, now)
    return list(plan.focus_item_ids or []) if plan else []


def focus_first(db: Session, user: User, now: datetime, cards: list) -> list:
    """Due cards (CardOut) with today's focus items first, in the plan's order. A card that is not due is never
    brought forward: the plan reorders, it does not review early."""
    ids = focus_ids(db, user, now)
    if not ids:
        return cards
    slugs = dict(db.execute(select(Item.id, Item.slug).where(Item.id.in_(ids))).all())
    rank = {slugs[i]: n for n, i in enumerate(ids) if i in slugs}
    first = sorted((c for c in cards if c.item.slug in rank), key=lambda c: rank[c.item.slug])
    return first + [c for c in cards if c.item.slug not in rank]


def mark_started(db: Session, user: User, now: datetime) -> None:
    """The first session started on a plan's day: the plan was at least begun (night_plan_start)."""
    plan = todays_plan(db, user, now)
    if plan is None or plan.started_at is not None:
        return
    plan.started_at = now
    events.add_event(db, user, "night_plan_start", now, feature=FLAG, props={"focus": len(plan.focus_item_ids or [])})
    db.commit()


# ------------------------------------------------------------------ the admin side

def admin_overview(db: Session, now: datetime) -> dict:
    users = db.scalars(select(User).order_by(User.id)).all()
    nicknames = dict(db.execute(select(Profile.user_id, Profile.nickname)).all())
    since = days.today(now) - timedelta(days=ADMIN_DAYS)
    plans: dict[int, list[NightPlan]] = {}
    for p in db.scalars(select(NightPlan).where(NightPlan.day >= since).order_by(NightPlan.day)):
        plans.setdefault(p.user_id, []).append(p)
    today = days.today(now)
    out, total = [], 0
    for u in users:
        mine = plans.get(u.id, [])
        recent = mine[-7:]
        avg = round(sum(p.est_tokens for p in recent) / len(recent)) if recent else None
        past = [p for p in mine if p.day < today]
        followed = sum(1 for p in past if follow_up(db, p)["followed"])
        if selected(u):
            total += avg if avg is not None else DEFAULT_TOKENS
        last = mine[-1] if mine else None
        out.append({
            "id": u.id, "name": events.admin_name(u, nicknames.get(u.id)), "ai_plan": bool(u.ai_plan),
            "opted_out": opted_out(u), "plans": len(mine), "followed": followed, "avg_tokens": avg,
            "last_day": last.day if last else None, "last_rationale": last.rationale if last else None,
        })
    return {"users": out, "total_tokens_per_night": total}


def set_selected(db: Session, user_id: int, on: bool) -> User | None:
    user = db.get(User, user_id)
    if user is None:
        return None
    user.ai_plan = on
    db.commit()
    return user
