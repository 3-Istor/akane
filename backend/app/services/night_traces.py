"""Traces de la boucle de nuit: what the agent was served and what it saved, with the version of its instructions,
and the outcome of each plan a few days later, to review the instructions by hand (never by the agent itself).

- A trace is written when get_learner_digest answers (the exact digest served), and completed when save_plan stores
  the plan next for that learner and day (the plan as stored, `prompt_version`, `model`, the token estimate).
- Traces older than 90 days are dropped when a trace is written, at most once an hour per process (pods have no timers).
- Outcomes are computed on read, from existing tables, over the plan's day and the OUTCOME_DAYS - 1 days after it.
Design: docs/superpowers/specs/2026-12-02-boucle-de-nuit-design.md (section 9)."""
import json
from datetime import date, datetime, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models import AnswerLog, Card, Event, NightPlan, NightTrace, Profile, ReviewLog, Story, StoryRead, User
from app.schemas.night import PlanIn
from app.services import days, events, kana, night

RETENTION_DAYS = 90
OUTCOME_DAYS = 4  # the plan's day and the three after it; the same length before it for the confusions
EVAL_DAYS = 28
MAX_TRACES = 1000
UNKNOWN_VERSION = "?"  # plans saved before traces existed, or without prompt_version
_PURGE_EVERY = timedelta(hours=1)
_last_purge: datetime | None = None  # per process; a restart purges again


def purge(db: Session, now: datetime) -> None:
    """Drop traces older than 90 days, at most once an hour per process; the caller commits."""
    global _last_purge
    if _last_purge is not None and now - _last_purge < _PURGE_EVERY:
        return
    _last_purge = now
    db.execute(delete(NightTrace).where(NightTrace.created_at < now - timedelta(days=RETENTION_DAYS)))


# ------------------------------------------------------------------ capture (called by the MCP tools)

def served_digest(db: Session, user_id: int, now: datetime) -> dict:
    """The digest of a chosen learner, kept as served. Raises night.NotSelected."""
    data = night.digest(db, user_id, now)
    # As the agent reads it: the compact JSON, parsed back (dates become strings).
    snapshot = json.loads(night.compact(data))
    db.add(NightTrace(user_id=user_id, day=date.fromisoformat(snapshot["day"]), digest=snapshot, created_at=now))
    purge(db, now)
    db.commit()
    return data


def _plan_fields(row: NightPlan) -> dict:
    return {"focus_item_ids": list(row.focus_item_ids or []), "story_slug": row.story_slug,
            "blocks": list(row.blocks or []), "message_fr": row.message_fr, "message_en": row.message_en,
            "rationale": row.rationale, "findings": list(row.findings or [])}


def saved_plan(db: Session, user_id: int, plan: PlanIn, now: datetime, prompt_version: str | None = None,
               model: str | None = None) -> dict:
    """Save the plan (night.save_plan), then complete the trace of the last digest served for that learner and day.
    A second plan with no new digest gets its own trace with the same digest; a plan with no digest served that
    day gets a trace without one. Raises night.NotSelected or night.PlanRejected."""
    result = night.save_plan(db, user_id, plan, now)
    day = date.fromisoformat(result["day"])
    row = db.scalar(select(NightPlan).where(NightPlan.user_id == user_id, NightPlan.day == day))
    last = db.scalar(select(NightTrace).where(NightTrace.user_id == user_id, NightTrace.day == day)
                     .order_by(NightTrace.id.desc()))
    if last is None or last.plan is not None:
        last = NightTrace(user_id=user_id, day=day, digest=last.digest if last else None, created_at=now)
        db.add(last)
    last.plan_id = row.id
    last.plan = _plan_fields(row)
    last.prompt_version = prompt_version
    last.model = model
    last.est_tokens = row.est_tokens
    last.saved_at = now
    purge(db, now)
    db.commit()
    return result


# ------------------------------------------------------------------ outcomes (computed on read)

def _rate(ok: int, n: int) -> float | None:
    return round(ok / n, 2) if n else None


def _first_reviews(db: Session, user_id: int, start: datetime, end: datetime) -> dict[int, tuple[int, bool]]:
    """card id -> (item id, passed) for the first review in [start, end) of each card the learner had before start."""
    rows = db.execute(
        select(Card.id, Card.item_id, ReviewLog.rating)
        .join(ReviewLog, ReviewLog.card_id == Card.id)
        .where(Card.user_id == user_id, Card.introduced_at < start,
               ReviewLog.reviewed_at >= start, ReviewLog.reviewed_at < end)
        .order_by(ReviewLog.reviewed_at, ReviewLog.id)
    ).all()
    first: dict[int, tuple[int, bool]] = {}
    for card_id, item_id, rating in rows:
        first.setdefault(card_id, (item_id, rating >= 2))
    return first


def _wrong(db: Session, user_id: int, item_ids: list[int], start: datetime, end: datetime) -> int:
    if not item_ids:
        return 0
    return db.scalar(select(func.count(AnswerLog.id)).where(
        AnswerLog.user_id == user_id, AnswerLog.item_id.in_(item_ids), AnswerLog.verdict == kana.WRONG,
        AnswerLog.created_at >= start, AnswerLog.created_at < end)) or 0


def _story_slug(plan: NightPlan) -> str | None:
    if plan.story_slug:
        return plan.story_slug
    return next((b.split(":", 1)[1] for b in plan.blocks or [] if b.startswith("story:")), None)


def outcome(db: Session, plan: NightPlan, now: datetime) -> dict:
    """What followed a plan, with plain counts so that small samples show:
    - followed: the session of its day done and at least half its focus reviewed (as the next night reads it);
    - focus / others: first review of each card in the window, pass = rating 2 to 4, focus cards against the
      learner's other cards reviewed in the same window (cards the learner had before the plan's day only);
    - wrong_before / wrong_after: wrong typed readings on the focus items, OUTCOME_DAYS before and from the day;
    - story: whether the planned story was read in the window.
    `complete` is false until the window is over: numbers can still move."""
    start = night._start(plan.day)
    end = night._start(plan.day + timedelta(days=OUTCOME_DAYS))
    before = night._start(plan.day - timedelta(days=OUTCOME_DAYS))
    focus = [int(i) for i in plan.focus_item_ids or []]
    follow = night.follow_up(db, plan) if plan.day < days.today(now) else None
    reviews = _first_reviews(db, plan.user_id, start, end)
    focus_n = focus_ok = others_n = others_ok = 0
    for item_id, passed in reviews.values():
        if item_id in focus:
            focus_n, focus_ok = focus_n + 1, focus_ok + passed
        else:
            others_n, others_ok = others_n + 1, others_ok + passed
    story = None
    slug = _story_slug(plan)
    if slug:
        read = db.scalar(select(StoryRead.id).join(Story, Story.id == StoryRead.story_id).where(
            StoryRead.user_id == plan.user_id, Story.slug == slug,
            StoryRead.finished_at >= start, StoryRead.finished_at < end))
        story = {"slug": slug, "read": read is not None}
    return {
        "complete": now >= end,
        "followed": follow["followed"] if follow else None,
        "seen": follow["seen"] if follow else None,
        "session_done": follow["session_done"] if follow else None,
        "focus": {"n": focus_n, "ok": focus_ok, "rate": _rate(focus_ok, focus_n)},
        "others": {"n": others_n, "ok": others_ok, "rate": _rate(others_ok, others_n)},
        "wrong_before": _wrong(db, plan.user_id, focus, before, start),
        "wrong_after": _wrong(db, plan.user_id, focus, start, end),
        "story": story,
    }


# ------------------------------------------------------------------ what the learner said and did with a plan

def feedback(db: Session, plan: NightPlan) -> dict:
    """Le carnet de Kon on a plan: the findings the learner said "Ça ne me parle pas" to ({index, code}), and the
    answers of Le petit plus de Kon on the plan's day ({n, ok}). For the weekly review, never for the agent alone."""
    start, end = night._start(plan.day), night._start(plan.day + timedelta(days=1))
    disagree = []
    for props in db.scalars(select(Event.props).where(
            Event.user_id == plan.user_id, Event.name == "night_finding_disagree")):
        p = props or {}
        if p.get("day") == plan.day.isoformat() and isinstance(p.get("index"), int):
            entry = {"index": p["index"], "code": p.get("code")}
            if entry not in disagree:
                disagree.append(entry)
    answers = db.scalars(select(Event.props).where(
        Event.user_id == plan.user_id, Event.name == "kon_extra_answer",
        Event.created_at >= start, Event.created_at < end)).all()
    return {"findings": len(plan.findings or []), "disagree": sorted(disagree, key=lambda d: d["index"]),
            "extra": {"n": len(answers), "ok": sum(1 for a in answers if (a or {}).get("ok"))}}


# ------------------------------------------------------------------ the admin views

def _latest_traces(db: Session, plan_ids: list[int]) -> dict[int, NightTrace]:
    """plan id -> the trace of the plan as stored (the last one saved for it)."""
    out: dict[int, NightTrace] = {}
    if not plan_ids:
        return out
    for t in db.scalars(select(NightTrace).where(NightTrace.plan_id.in_(plan_ids))
                        .order_by(NightTrace.saved_at, NightTrace.id)):
        out[t.plan_id] = t
    return out


def _empty_version(version: str) -> dict:
    return {"prompt_version": version, "plans": 0, "complete": 0, "followed": 0, "focus_n": 0, "focus_ok": 0,
            "others_n": 0, "others_ok": 0, "story_planned": 0, "story_read": 0, "wrong_before": 0, "wrong_after": 0,
            "findings": 0, "disagree": 0}


def evaluation(db: Session, now: datetime, since: date | None = None) -> dict:
    """Outcomes of the plans from `since` (default: 28 days) by prompt_version, and one row per plan, newest first.
    Totals count only complete plans (window over), so a version's numbers do not move once shown."""
    today = days.today(now)
    since = since or today - timedelta(days=EVAL_DAYS)
    plans = db.scalars(select(NightPlan).where(NightPlan.day >= since, NightPlan.day < today)
                       .order_by(NightPlan.day.desc(), NightPlan.id.desc())).all()
    traces = _latest_traces(db, [p.id for p in plans])
    users = {u.id: u for u in db.scalars(select(User).where(User.id.in_({p.user_id for p in plans})))} if plans else {}
    nicknames = dict(db.execute(select(Profile.user_id, Profile.nickname)).all()) if plans else {}
    versions: dict[str, dict] = {}
    rows = []
    for p in plans:
        trace = traces.get(p.id)
        version = (trace.prompt_version if trace else None) or UNKNOWN_VERSION
        out = outcome(db, p, now)
        v = versions.setdefault(version, _empty_version(version))
        v["plans"] += 1
        if out["complete"]:
            v["complete"] += 1
            v["followed"] += bool(out["followed"])
            v["focus_n"] += out["focus"]["n"]
            v["focus_ok"] += out["focus"]["ok"]
            v["others_n"] += out["others"]["n"]
            v["others_ok"] += out["others"]["ok"]
            v["wrong_before"] += out["wrong_before"]
            v["wrong_after"] += out["wrong_after"]
            if out["story"]:
                v["story_planned"] += 1
                v["story_read"] += out["story"]["read"]
            said = feedback(db, p)
            v["findings"] += said["findings"]
            v["disagree"] += len(said["disagree"])
        user = users.get(p.user_id)
        rows.append({
            "plan_id": p.id, "user_id": p.user_id,
            "name": events.admin_name(user, nicknames.get(p.user_id)) if user else f"#{p.user_id}",
            "day": p.day, "prompt_version": version, "model": trace.model if trace else None,
            "est_tokens": p.est_tokens, "blocks": list(p.blocks or []), "focus_count": len(p.focus_item_ids or []),
            **out,
        })
    summary = []
    for v in sorted(versions.values(), key=lambda v: v["prompt_version"], reverse=True):
        summary.append({**v, "followed_rate": _rate(v["followed"], v["complete"]),
                        "focus_rate": _rate(v["focus_ok"], v["focus_n"]),
                        "others_rate": _rate(v["others_ok"], v["others_n"])})
    return {"since": since, "outcome_days": OUTCOME_DAYS, "versions": summary, "plans": rows}


def export(db: Session, now: datetime, since: date | None = None) -> dict:
    """The traces from `since` (default: 7 days), oldest first, for an offline review: digest, plan, version, model,
    token estimate and, for the trace of a plan as stored, its outcome. User ids only, never a name."""
    since = since or days.today(now) - timedelta(days=7)
    traces = db.scalars(select(NightTrace).where(NightTrace.day >= since)
                        .order_by(NightTrace.day, NightTrace.id).limit(MAX_TRACES)).all()
    latest = _latest_traces(db, list({t.plan_id for t in traces if t.plan_id}))
    plans = {p.id: p for p in db.scalars(select(NightPlan).where(NightPlan.id.in_(list(latest))))} if latest else {}
    out = []
    for t in traces:
        current = t.plan_id is not None and latest.get(t.plan_id) is t
        plan = plans.get(t.plan_id) if current else None
        out.append({
            "id": t.id, "user_id": t.user_id, "day": t.day, "digest_at": t.created_at, "saved_at": t.saved_at,
            "prompt_version": t.prompt_version, "model": t.model, "est_tokens": t.est_tokens,
            "digest": t.digest, "plan": t.plan,
            # A plan replaced later the same day keeps its trace, without an outcome.
            "superseded": t.plan_id is not None and not current,
            "outcome": outcome(db, plan, now) if plan is not None else None,
            "feedback": feedback(db, plan) if plan is not None else None,
        })
    return {"since": since, "outcome_days": OUTCOME_DAYS, "retention_days": RETENTION_DAYS,
            "truncated": len(traces) == MAX_TRACES, "traces": out}
