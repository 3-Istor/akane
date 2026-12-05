"""Le carnet de Kon (#/carnet, Labo switch `kon_notebook`): what the night agent noticed, why the session is built
this way, what came of yesterday's plan, what Kon cannot know, the last 14 days and what keeps coming back.

Everything shown comes from the tables: the findings with the numbers the server counted when the plan was saved
(app/services/findings.py), the outcome of yesterday's plan as night_traces computes it, the focus cards' due dates.
The agent's own text is one short sentence of tone per finding. No AI is called here.
Design: docs/superpowers/specs/2026-12-05-carnet-de-kon-design.md."""
from datetime import date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Card, Event, Item, NightPlan, ReviewLog, User
from app.services import days, events, night, night_traces, srs
from app.services.language import FR, pick

FLAG = "kon_notebook"
HISTORY_DAYS = 14
FEW_REVIEWS = 20  # review-state reviews in 7 days under which Kon says it cannot conclude
FEW_DAYS = 7
MAX_RECURRING = 6


class SwitchedOff(Exception):
    pass


class UnknownFinding(Exception):
    pass


def is_on(user: User) -> bool:
    return events.flags_of(user)[FLAG]


def _items(db: Session, ids: set[int]) -> dict[int, Item]:
    return {i.id: i for i in db.scalars(select(Item).where(Item.id.in_(ids)))} if ids else {}


def _disagreed(db: Session, user: User, day: date) -> set[int]:
    out = set()
    for props in db.scalars(select(Event.props).where(Event.user_id == user.id,
                                                      Event.name == "night_finding_disagree")):
        p = props or {}
        if p.get("day") == day.isoformat() and isinstance(p.get("index"), int):
            out.add(p["index"])
    return out


def findings_out(db: Session, user: User, plan: NightPlan, lang: str) -> list[dict]:
    """The plan's findings for the learner: the claim in their language, each word with its meaning and numbers."""
    stored = list(plan.findings or [])
    ids = {it["id"] for f in stored for it in f.get("items", [])}
    ids |= {o["id"] for f in stored for it in f.get("items", []) for o in it.get("with", [])}
    items = _items(db, ids)
    said = _disagreed(db, user, plan.day)

    def word(it: dict) -> dict:
        item = items.get(it["id"])
        out = {k: v for k, v in it.items() if k != "with"}
        out["meaning"] = pick(item.meaning_fr, item.meaning_en, lang) if item else None
        if "with" in it:
            out["with"] = [{**o, "meaning": pick(items[o["id"]].meaning_fr, items[o["id"]].meaning_en, lang)
                            if o["id"] in items else None} for o in it["with"]]
        return out

    return [{
        "index": n, "code": f["code"], "family": f.get("family"),
        "claim": pick(f.get("claim_fr"), f.get("claim_en"), lang),
        "items": [word(it) for it in f.get("items", [])],
        "family_evidence": f.get("family_evidence"),
        "disagreed": n in said,
    } for n, f in enumerate(stored)]


def _focus(db: Session, user: User, plan: NightPlan, now: datetime) -> list[dict]:
    """The focus words in the plan's order: due today (they open the session), new (first among new words), or
    neither (a card not due is never brought forward)."""
    ids = [int(i) for i in plan.focus_item_ids or []]
    items = _items(db, set(ids))
    end = night._start(days.today(now) + timedelta(days=1))
    cards: dict[int, list[Card]] = {}
    for c in db.scalars(select(Card).where(Card.user_id == user.id, Card.item_id.in_(ids))) if ids else []:
        cards.setdefault(c.item_id, []).append(c)
    out = []
    for i in ids:
        item = items.get(i)
        if item is None:
            continue
        mine = cards.get(i, [])
        if not mine:
            state = "new"
        elif any(c.last_review is not None and srs.as_utc(c.due) < end for c in mine):
            state = "due"
        else:
            state = "later"
        out.append({"id": i, "slug": item.slug, "jp": item.jp, "reading": item.reading, "state": state})
    return out


def _few_reviews(db: Session, user: User, now: datetime) -> bool:
    n = db.scalar(select(func.count(ReviewLog.id)).where(
        ReviewLog.user_id == user.id, ReviewLog.reviewed_at >= now - timedelta(days=FEW_DAYS),
        ReviewLog.state_before == night.REVIEW_STATE)) or 0
    return n < FEW_REVIEWS


def _labels(f: dict) -> list[tuple[tuple, str]]:
    if f.get("code") == "weak_family":
        return [(("weak_family", f.get("family")), f.get("family") or "")]
    return [((f.get("code"), it["id"]), it["jp"]) for it in f.get("items", [])]


def view(db: Session, user: User, now: datetime, lang: str = FR) -> dict:
    if not is_on(user):
        raise SwitchedOff()
    out = {"selected": bool(user.ai_plan), "opted_out": night.opted_out(user), "today": None, "yesterday": None,
           "unknowns": [], "history": [], "recurring": [], "extra": None}
    if not night.selected(user):
        return out
    today = days.today(now)
    plans = db.scalars(select(NightPlan).where(
        NightPlan.user_id == user.id, NightPlan.day > today - timedelta(days=HISTORY_DAYS), NightPlan.day <= today)
        .order_by(NightPlan.day.desc())).all()
    plan = next((p for p in plans if p.day == today), None)
    unknowns = ["outside"]
    if plan is not None:
        status = night.status(db, user, now, lang)["plan"]
        out["today"] = {"day": plan.day, "message": status["message"], "blocks": status["blocks"],
                        "focus": _focus(db, user, plan, now), "findings": findings_out(db, user, plan, lang)}
        if not plan.findings:
            unknowns.append("no_findings")
    else:
        unknowns.append("no_plan")
    if _few_reviews(db, user, now):
        unknowns.append("few_reviews")
    unknowns.append("once_a_night")
    out["unknowns"] = unknowns
    yesterday = next((p for p in plans if p.day == today - timedelta(days=1)), None)
    if yesterday is not None:
        outcome = night_traces.outcome(db, yesterday, now)
        out["yesterday"] = {"day": yesterday.day, **{k: outcome[k] for k in
                            ("followed", "seen", "session_done", "focus", "others", "story", "complete")},
                            "focus_count": len(yesterday.focus_item_ids or [])}
    history = []
    for p in plans:
        if p.day == today:
            continue
        follow = night.follow_up(db, p)
        history.append({"day": p.day, "followed": follow["followed"], "session_done": follow["session_done"],
                        "findings": [{"code": f.get("code"), "family": f.get("family"),
                                      "words": [it["jp"] for it in f.get("items", [])][:4]}
                                     for f in p.findings or []]})
    out["history"] = history
    counts: dict[tuple, dict] = {}
    for p in plans:
        for f in p.findings or []:
            for key, label in _labels(f):
                c = counts.setdefault(key, {"code": key[0], "label": label, "n": 0, "last": p.day,
                                            "today": False, "slug": None})
                c["n"] += 1
                c["last"] = max(c["last"], p.day)
                c["today"] = c["today"] or p.day == today
                if key[0] != "weak_family":
                    c["slug"] = next((it["slug"] for it in f.get("items", []) if it["id"] == key[1]), None)
    out["recurring"] = sorted((c for c in counts.values() if c["n"] >= 2),
                              key=lambda c: (-c["n"], c["label"]))[:MAX_RECURRING]
    if events.flags_of(user)["kon_extra"]:
        out["extra"] = {"answered_today": answered_today(db, user, now)}
    return out


def answered_today(db: Session, user: User, now: datetime) -> int:
    start = night._start(days.today(now))
    return db.scalar(select(func.count(Event.id)).where(
        Event.user_id == user.id, Event.name == "kon_extra_answer", Event.created_at >= start)) or 0


def disagree(db: Session, user: User, day: date, index: int, now: datetime) -> dict:
    """"Ça ne me parle pas" on one finding of a plan of the last 14 days: kept once as a server event, read by the
    weekly review of the instructions (never by the agent to rewrite itself). Raises UnknownFinding."""
    if not is_on(user):
        raise SwitchedOff()
    today = days.today(now)
    if day > today or day <= today - timedelta(days=HISTORY_DAYS):
        raise UnknownFinding()
    plan = db.scalar(select(NightPlan).where(NightPlan.user_id == user.id, NightPlan.day == day))
    stored = list(plan.findings or []) if plan else []
    if not 0 <= index < len(stored):
        raise UnknownFinding()
    if index not in _disagreed(db, user, day):
        f = stored[index]
        events.add_event(db, user, "night_finding_disagree", now, feature=FLAG, props={
            "day": day.isoformat(), "index": index, "code": f.get("code"), "family": f.get("family"),
            "items": [it["id"] for it in f.get("items", [])]})
        db.commit()
    return {"day": day, "index": index, "disagreed": True}
