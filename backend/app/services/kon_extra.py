"""Le petit plus de Kon (Labo switch `kon_extra`): an optional five minutes after the day's session, never instead,
on the words of the night plan's findings (then its focus), in forms FSRS does not grade: the reading (choose or type,
as Kon's notebook), the meaning against its look-alikes, the word heard (or read in kana), a sentence of a story
already read. Like Anki's preview mode: no review_logs row, no card moved; each answer is a server event
`kon_extra_answer` that the next night's digest counts (`extra`), so the agent knows the practice happened.
Design: docs/superpowers/specs/2026-12-05-carnet-de-kon-design.md, section 5.3 of the research note."""
import hashlib
import random
import re
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import AnswerLog, Card, DayLog, Event, Item, NightPlan, Story, StoryRead, User
from app.services import days, events, kana, night, srs
from app.services.kon import variants
from app.services.language import FR, pick
from app.services.story_lines import split_story

FLAG = "kon_extra"
FORMS = ("reading", "meaning", "listen", "sentence")
MAX_WORDS = 6
MIN_ITEMS = 4
MAX_ITEMS = 12
MAX_ANSWERS_A_DAY = 60
CHOICES = 4
_KANA = re.compile(r"^[ぁ-ゖー]{1,12}$")


class SwitchedOff(Exception):
    pass


class UnknownItem(Exception):
    pass


class TooMany(Exception):
    pass


def is_on(user: User) -> bool:
    flags = events.flags_of(user)
    return flags[FLAG] and flags[night.FLAG]


def _words(db: Session, user: User, plan: NightPlan) -> tuple[list[Item], dict[int, list[int]]]:
    """The plan's words the learner has met (a meaning card): the findings' words first, their look-alikes, then the
    focus. And each word's look-alikes, for distractors."""
    order: list[int] = []
    partners: dict[int, list[int]] = {}
    for f in plan.findings or []:
        for it in f.get("items", []):
            order.append(it["id"])
            for o in it.get("with", []):
                partners.setdefault(it["id"], []).append(o["id"])
                partners.setdefault(o["id"], []).append(it["id"])
                order.append(o["id"])
    order += [int(i) for i in plan.focus_item_ids or []]
    met = set(db.scalars(select(Card.item_id).where(Card.user_id == user.id, Card.kind == srs.MEANING,
                                                    Card.item_id.in_(order)))) if order else set()
    seen, ids = set(), []
    for i in order:
        if i in met and i not in seen:
            seen.add(i)
            ids.append(i)
    ids = ids[:MAX_WORDS]
    items = {i.id: i for i in db.scalars(select(Item).where(Item.id.in_(ids)))} if ids else {}
    return [items[i] for i in ids if i in items], partners


def _sentences(db: Session, user: User, slugs: set[str]) -> dict[str, list[dict]]:
    """For each slug, one sentence of a story the learner has read that holds it: [{t, hit}]."""
    out: dict[str, list[dict]] = {}
    if not slugs:
        return out
    stories = db.scalars(select(Story).join(StoryRead, StoryRead.story_id == Story.id)
                         .where(StoryRead.user_id == user.id).order_by(Story.sort_order)).all()
    for story in stories:
        segments = story.segments or []
        for s in split_story(segments):
            part = segments[s["seg_start"]:s["seg_end"] + 1]
            for seg in part:
                slug = seg.get("s") if isinstance(seg, dict) else None
                if slug in slugs and slug not in out:
                    out[slug] = [{"t": x.get("t", ""), "hit": x.get("s") == slug} for x in part if isinstance(x, dict)]
        if len(out) == len(slugs):
            break
    return out


def _token(seed: str, key: str, item_id: int) -> str:
    """An opaque value for a choice that names a word, so the right one cannot be read off the item's id."""
    return hashlib.sha256(f"{seed}:{key}:{item_id}".encode()).hexdigest()[:10]


def _shuffled(values: list, seed: str) -> list:
    values = list(values)
    random.Random(seed).shuffle(values)
    return values


def _others(word: Item, pool: list[Item], partners: dict[int, list[int]]) -> list[Item]:
    by_id = {i.id: i for i in pool}
    first = [by_id[p] for p in partners.get(word.id, []) if p in by_id and p != word.id]
    rest = [i for i in pool if i.id != word.id and i not in first]
    return (first + rest)[:CHOICES - 1]


def build(db: Session, user: User, now: datetime, lang: str = FR) -> dict:
    if not is_on(user):
        raise SwitchedOff()
    today = days.today(now)
    out = {"available": False, "reason": None, "items": [], "words": [],
           "answered_today": _answered(db, user, now)}
    plan = night.todays_plan(db, user, now)
    if plan is None:
        out["reason"] = "no_plan"
        return out
    if db.scalar(select(DayLog.id).where(DayLog.user_id == user.id, DayLog.day == today)) is None:
        out["reason"] = "session"
        return out
    words, partners = _words(db, user, plan)
    typed: dict[int, list[str]] = {}
    if words:
        for item_id, wrong in db.execute(select(AnswerLog.item_id, AnswerLog.normalized).where(
                AnswerLog.user_id == user.id, AnswerLog.verdict == kana.WRONG,
                AnswerLog.item_id.in_([w.id for w in words])).order_by(AnswerLog.created_at.desc())):
            if wrong and _KANA.match(wrong):
                typed.setdefault(item_id, []).append(wrong)
    sentences = _sentences(db, user, {w.slug for w in words})
    seed = f"{user.id}:{today.isoformat()}"
    per_word: list[list[dict]] = []
    for w in words:
        others = _others(w, words, partners)
        forms = []
        meaning_choices = [w] + [o for o in others if pick(o.meaning_fr, o.meaning_en, lang) !=
                                 pick(w.meaning_fr, w.meaning_en, lang)]
        readings = [w.reading] + typed.get(w.id, []) + variants(w.reading) + [o.reading for o in others]
        uniq = list(dict.fromkeys(r for r in readings if r))[:CHOICES]
        if len(uniq) >= 2:
            forms.append({"form": "reading", "prompt": {"jp": w.jp, "meaning": pick(w.meaning_fr, w.meaning_en, lang)},
                          "choices": [{"value": r, "label": r} for r in uniq]})
        # A sentence of a story already read comes second, the word met again in context.
        if w.slug in sentences and len(meaning_choices) >= 2:
            forms.append({"form": "sentence", "prompt": {"segments": sentences[w.slug], "jp": w.jp},
                          "choices": [{"value": str(i.id), "label": pick(i.meaning_fr, i.meaning_en, lang)}
                                      for i in meaning_choices]})
        meanings = meaning_choices
        if len(meanings) >= 2:
            forms.append({"form": "meaning", "prompt": {"jp": w.jp},
                          "choices": [{"value": str(i.id), "label": pick(i.meaning_fr, i.meaning_en, lang)}
                                      for i in meanings]})
        heard = [w] + [o for o in others if o.reading != w.reading and o.jp != w.jp]
        if len(heard) >= 2:
            forms.append({"form": "listen", "prompt": {"slug": w.slug, "reading": w.reading},
                          "choices": [{"value": str(i.id), "label": i.jp} for i in heard]})
        for f in forms:
            f["key"] = f"{f['form']}:{w.id}"
            f["item_id"] = w.id
            if f["form"] != "reading":
                for c in f["choices"]:
                    c["value"] = _token(seed, f["key"], int(c["value"]))
            f["choices"] = _shuffled(f["choices"], f"{seed}:{f['key']}")
        per_word.append(forms)
    items: list[dict] = []
    for depth in range(len(FORMS)):
        for forms in per_word:
            if depth < len(forms) and len(items) < MAX_ITEMS:
                items.append(forms[depth])
    cards = {c.item_id: c for c in db.scalars(select(Card).where(
        Card.user_id == user.id, Card.kind == srs.MEANING, Card.item_id.in_([w.id for w in words])))} if words else {}
    out["words"] = [{"id": w.id, "slug": w.slug, "jp": w.jp, "reading": w.reading,
                     "meaning": pick(w.meaning_fr, w.meaning_en, lang),
                     "due": days.today(srs.as_utc(cards[w.id].due)) if w.id in cards else None} for w in words]
    if len(items) < MIN_ITEMS:
        out["reason"] = "few"
        return out
    out["available"] = True
    out["items"] = items
    return out


def _answered(db: Session, user: User, now: datetime) -> int:
    start = night._start(days.today(now))
    return db.scalar(select(func.count(Event.id)).where(
        Event.user_id == user.id, Event.name == "kon_extra_answer", Event.created_at >= start)) or 0


def answer(db: Session, user: User, key: str, given: str, now: datetime, lang: str = FR) -> dict:
    """Judge one answer and keep it as an event. Never a review, never a card moved.
    Raises SwitchedOff, UnknownItem (not an item of today's petit plus) or TooMany."""
    current = build(db, user, now, lang)
    item = next((i for i in current["items"] if i["key"] == key), None)
    if item is None:
        raise UnknownItem()
    if current["answered_today"] >= MAX_ANSWERS_A_DAY:
        raise TooMany()
    word = db.get(Item, item["item_id"])
    if item["form"] == "reading":
        verdict = kana.verdict(kana.normalize(given or ""), word.reading)
        right_value = word.reading
    else:
        right_value = _token(f"{user.id}:{days.today(now).isoformat()}", key, word.id)
        verdict = kana.CORRECT if given == right_value else kana.WRONG
    ok = verdict == kana.CORRECT
    right_label = next((c["label"] for c in item["choices"] if c["value"] == right_value), right_value)
    events.add_event(db, user, "kon_extra_answer", now, feature=FLAG,
                     props={"key": key, "item": word.id, "form": item["form"], "ok": ok, "verdict": verdict})
    db.commit()
    return {"key": key, "ok": ok, "verdict": verdict, "right": right_value, "right_label": right_label,
            "reading": word.reading}
