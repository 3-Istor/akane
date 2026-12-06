"""L'atelier des composants (Labo switch `atelier`): kanji learned by their parts, the most profitable components first.

A lesson shows one component (its keyword, its full form, its origin when telling, its traps), then 3 to 5 kanji that
contain it, the learner's own first, the component coloured in each; then a short practice judged here: spot the
component, guess a new kanji from its parts, match the component and its keyword. Each component learned then has a
small calendar of its own (1, 3, 7, 14, 30 days; a miss: 1 day) with short review rounds. Nothing here touches an FSRS
card. At most one lesson or round a day in the session, after the cards (and Kon's notebook and the twins); every
lesson on demand. Design: docs/superpowers/specs/2026-12-06-atelier-composants-design.md.
"""
from __future__ import annotations

import random
import unicodedata
from datetime import datetime, time, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.content import atelier as atelier_content
from app.content import kanji as kanji_content
from app.models import Card, ComponentProgress, ComponentRound, Item, KanjiStory, User
from app.services import days, events, srs
from app.services.language import pick

FEATURE = "atelier"
INTERVALS = (1, 3, 7, 14, 30)
MIN_SHOWN, MAX_SHOWN = 3, 5
CHOICES = 4
KINDS = ("lesson", "review")
SOURCES = ("session", "practice")
# The questions of a lesson and of a review round, in order; a guess falls back to a second spot when the component
# has no kanji left beyond the ones shown.
PLAN = {"lesson": ("spot", "guess", "match", "spot"), "review": ("spot", "guess", "match")}


class NotFound(Exception):
    pass


class Invalid(Exception):
    pass


def is_on(user: User) -> bool:
    return events.flags_of(user)[FEATURE]


def _day_start(now: datetime) -> datetime:
    return datetime.combine(days.today(now), time(0), tzinfo=days.PARIS).astimezone(timezone.utc)


def _content():
    return atelier_content.content(), kanji_content.content()


def known_kanji(db: Session, user: User) -> set[str]:
    """The kanji written in a word whose meaning card the learner has been given."""
    rows = db.execute(
        select(Item.jp).join(Card, Card.item_id == Item.id).where(
            Card.user_id == user.id, Card.kind == srs.MEANING, Card.introduced_at.is_not(None))
    ).scalars()
    return {ch for jp in rows for ch in jp}


def _progress(db: Session, user: User) -> dict[str, ComponentProgress]:
    return {p.component: p for p in db.scalars(select(ComponentProgress).where(ComponentProgress.user_id == user.id))}


def _keyword(kc, c: str, lang: str) -> str:
    m = kc.meanings.get(c)
    return pick(m["fr"], m["en"], lang) if m else ""


def _meaning(kc, ch: str, lang: str) -> str:
    k = kc.kanji[ch]
    return pick(k["meaning_fr"], k["meaning_en"], lang)


def _component(at, kc, c: str, lang: str) -> dict:
    note = at.notes.get(c, {})
    origin = pick(note["origin_fr"], note["origin_en"], lang) if note.get("origin_fr") else None
    trick = pick(note["trick_fr"], note["trick_en"], lang) if note.get("trick_fr") else None
    traps = [{"kind": t["kind"], "with": t.get("with"), "text": pick(t["fr"], t["en"], lang)} for t in note.get("traps", [])]
    return {"char": c, "keyword": _keyword(kc, c, lang), "from": note.get("from"), "origin": origin, "trick": trick,
            "traps": traps,
            "palier": at.palier_of(c), "count": len(at.components[c]["kanji"])}


def _parts(kc, ch: str, focus: str, lang: str) -> list[dict]:
    return [{"char": p["c"], "keyword": _keyword(kc, p["c"], lang), "phonetic": bool(p["phon"]), "focus": p["c"] == focus}
            for p in kc.kanji[ch]["components"]]


def _word_for(words: list[Item], ch: str, lang: str) -> dict | None:
    for w in words:
        if ch in w.jp:
            return {"slug": w.slug, "jp": w.jp, "reading": w.reading, "meaning": pick(w.meaning_fr, w.meaning_en, lang)}
    return None


def _kanji_card(at, kc, ch: str, c: str, known: set[str], words: list[Item], own: dict[str, str], lang: str) -> dict:
    k = kc.kanji[ch]
    comp = next(p for p in k["components"] if p["c"] == c)
    story = at.stories.get(ch)
    return {"char": ch, "meaning": _meaning(kc, ch, lang), "strokes": k["strokes"], "highlight": comp.get("s"),
            "phonetic": bool(comp["phon"]), "known": ch in known, "parts": _parts(kc, ch, c, lang),
            "word": _word_for(words, ch, lang), "story": pick(story["fr"], story["en"], lang) if story else None,
            "own_story": own.get(ch)}


def own_stories(db: Session, user: User, chars) -> dict[str, str]:
    chars = list(chars)
    if not chars:
        return {}
    return dict(db.execute(select(KanjiStory.kanji, KanjiStory.text).where(
        KanjiStory.user_id == user.id, KanjiStory.kanji.in_(chars))).all())


MAX_OWN = 200


def save_story(db: Session, user: User, ch: str, text: str, now: datetime) -> str | None:
    """The learner's own story for a kanji of the path (plain text, 200 characters at most); empty: back to Akane's."""
    at, _ = _content()
    if not any(ch in e["kanji"] for e in at.components.values()):
        raise NotFound(ch)
    # Plain text on one line: spaces folded, control and format characters dropped.
    text = " ".join("".join(ch for ch in text if ch.isspace() or unicodedata.category(ch)[0] != "C").split())
    if len(text) > MAX_OWN:
        raise Invalid("too long")
    row = db.scalar(select(KanjiStory).where(KanjiStory.user_id == user.id, KanjiStory.kanji == ch))
    if not text:
        if row is not None:
            db.delete(row)
            db.commit()
        return None
    if row is None:
        row = KanjiStory(user_id=user.id, kanji=ch, text=text, updated_at=now)
        db.add(row)
    row.text, row.updated_at = text, now
    db.commit()
    return text


def shown_kanji(at, c: str, known: set[str]) -> list[str]:
    """3 to 5 kanji of the component: those the learner has met first, then the most frequent."""
    all_ = at.components[c]["kanji"]
    ordered = [ch for ch in all_ if ch in known] + [ch for ch in all_ if ch not in known]
    return ordered[:MAX_SHOWN]


def _verdict(kc, note: dict, c: str, ch: str) -> str:
    """How the kanji's meaning relates to the component: `clear` (it follows it, by hand), `sound` (the component is
    its sound element), `opaque` (it does not follow its parts, by hand), else `plain` (its parts, said as they are)."""
    if ch in note.get("clear", []):
        return "clear"
    if any(p["c"] == c and p["phon"] for p in kc.kanji[ch]["components"]):
        return "sound"
    if ch in note.get("opaque", []):
        return "opaque"
    return "plain"


def questions(at, kc, c: str, seed: str, kind: str, known: set[str], user_id: int, lang: str) -> list[dict]:
    """The practice of a lesson or a round, the same for the same learner, component, seed and kind (the check and the
    round's judge build it again). Each with the right answer and its explanation, which `public` strips."""
    rng = random.Random(f"{user_id}:{c}:{seed}:{kind}")
    mine = at.components[c]["kanji"]
    shown = shown_kanji(at, c, known)
    note = at.notes.get(c, {})
    forms = {c, note.get("from")} - {None}
    # Never a kanji that holds the component at any depth (語 holds 口 inside 言), nor the component itself.
    others = [ch for ch in kc.kanji if ch not in mine and ch not in forms and kc.kanji[ch]["components"]
              and not forms & {chr(cp) for cp in kc.kanji[ch].get("inner", [])}]
    used: set[str] = set()
    out = []
    for n, q in enumerate(PLAN[kind]):
        qid = f"{q}-{n}"
        if q == "guess":
            fresh = [ch for ch in mine if ch not in shown] if kind == "lesson" else [ch for ch in mine if ch not in used]
            verdicts = {ch: _verdict(kc, note, c, ch) for ch in fresh}
            pool = ([ch for ch in fresh if verdicts[ch] == "clear"] or [ch for ch in fresh if verdicts[ch] == "plain"]
                    or fresh)
            if not pool:
                q, qid = "spot", f"spot-{n}"
            else:
                target = rng.choice(pool)
                used.add(target)
                right = _meaning(kc, target, lang)
                wrong = []
                for ch in rng.sample(others, len(others)):
                    m = _meaning(kc, ch, lang)
                    if m not in wrong and m != right:
                        wrong.append(m)
                    if len(wrong) == CHOICES - 1:
                        break
                choices = [right, *wrong]
                rng.shuffle(choices)
                out.append({"id": qid, "kind": "guess", "prompt": target, "parts": _parts(kc, target, c, lang),
                            "choices": [{"id": str(i), "label": m} for i, m in enumerate(choices)],
                            "_answer": str(choices.index(right)),
                            "_why": {"char": target, "meaning": right, "verdict": verdicts[target],
                                     "parts": _parts(kc, target, c, lang)}})
                continue
        if q == "spot":
            pool = [ch for ch in (shown if kind == "lesson" else mine) if ch not in used] or mine
            target = rng.choice(pool)
            used.add(target)
            # A kanji with the look-alike of a trap makes the best distractor (冷 for 氵), then any other.
            alike = [t["with"] for t in note.get("traps", []) if t.get("kind") == "lookalike" and t.get("with")]
            tricky = [ch for ch in others if any(p["c"] in alike for p in kc.kanji[ch]["components"])]
            wrong = rng.sample(tricky, min(1, len(tricky)))
            wrong += [ch for ch in rng.sample(others, len(others)) if ch not in wrong][:CHOICES - 1 - len(wrong)]
            choices = [target, *wrong]
            rng.shuffle(choices)
            out.append({"id": qid, "kind": "spot", "prompt": c, "keyword": _keyword(kc, c, lang),
                        "choices": [{"id": ch, "label": ch} for ch in choices], "_answer": target,
                        "_why": {"char": target, "meaning": _meaning(kc, target, lang), "verdict": "spot",
                                 "parts": _parts(kc, target, c, lang)}})
        elif q == "match":
            order = at.order
            i = order.index(c)
            near = [x for x in order[max(0, i - 6):i + 7] if x != c]
            wrong, seen = [], {_keyword(kc, c, lang)}
            for x in rng.sample(near, len(near)) + order:
                k = _keyword(kc, x, lang)
                if k not in seen:
                    wrong.append(x)
                    seen.add(k)
                if len(wrong) == CHOICES - 1:
                    break
            choices = [c, *wrong]
            rng.shuffle(choices)
            out.append({"id": qid, "kind": "match", "prompt": c,
                        "choices": [{"id": x, "label": _keyword(kc, x, lang)} for x in choices], "_answer": c,
                        "_why": {"char": c, "meaning": _keyword(kc, c, lang), "verdict": "match", "parts": []}})
    return out


def public(q: dict) -> dict:
    return {k: v for k, v in q.items() if not k.startswith("_")}


def _words(db: Session) -> list[Item]:
    return list(db.scalars(select(Item).where(Item.kind == "word").order_by(Item.freq_rank, Item.id)))


def build_round(db: Session, user: User, c: str, kind: str, now: datetime, lang: str, seed: str | None = None) -> dict:
    at, kc = _content()
    if c not in at.components:
        raise NotFound(c)
    known = known_kanji(db, user)
    seed = seed or days.today(now).isoformat()
    words = _words(db)
    prog = _progress(db, user).get(c)
    shown = shown_kanji(at, c, known)
    own = own_stories(db, user, shown)
    return {
        "component": _component(at, kc, c, lang), "kind": kind, "seed": seed, "learned": prog is not None,
        "kanji": [_kanji_card(at, kc, ch, c, known, words, own, lang) for ch in shown],
        "questions": [public(q) for q in questions(at, kc, c, seed, kind, known, user.id, lang)],
    }


def _find(db: Session, user: User, c: str, seed: str, kind: str, qid: str, lang: str) -> dict:
    at, kc = _content()
    if c not in at.components:
        raise NotFound(c)
    for q in questions(at, kc, c, seed, kind, known_kanji(db, user), user.id, lang):
        if q["id"] == qid:
            return q
    raise Invalid(qid)


def check(db: Session, user: User, c: str, seed: str, kind: str, qid: str, choice: str, lang: str) -> dict:
    """Judge one answer without saving it: right or not, the right option and why."""
    q = _find(db, user, c, seed, kind, qid, lang)
    if choice not in {x["id"] for x in q["choices"]}:
        raise Invalid(choice)
    return {"ok": choice == q["_answer"], "answer": q["_answer"], "why": q["_why"]}


def record(db: Session, user: User, c: str, seed: str, kind: str, source: str, answers: list[dict], now: datetime,
           lang: str) -> dict:
    """Judge a whole lesson or round again, keep it, and move the component's calendar: all right, one step up (the
    first time: 3 days), but only once it is due; a miss, back to 1 day. No FSRS card changes."""
    at, kc = _content()
    if c not in at.components:
        raise NotFound(c)
    qs = {q["id"]: q for q in questions(at, kc, c, seed, kind, known_kanji(db, user), user.id, lang)}
    judged = []
    for a in answers:
        q = qs.get(a["id"])
        if q is None or a["choice"] not in {x["id"] for x in q["choices"]}:
            raise Invalid(a["id"])
        judged.append({"id": a["id"], "kind": q["kind"], "chosen": a["choice"], "ok": a["choice"] == q["_answer"]})
    if len({j["id"] for j in judged}) != len(judged) or len(judged) != len(qs):
        raise Invalid("every question once")
    correct = sum(j["ok"] for j in judged)
    perfect = correct == len(judged)
    state = db.scalar(select(ComponentProgress).where(ComponentProgress.user_id == user.id,
                                                      ComponentProgress.component == c))
    if state is None:
        step = 1 if perfect else 0
        state = ComponentProgress(user_id=user.id, component=c, step=step, due=now, learned_at=now, updated_at=now)
        db.add(state)
    elif perfect and srs.as_utc(state.due) > now:
        # Played again before it is due (on demand, a replay, a retried request): the calendar keeps its date, so
        # a round sent twice or five lessons in a day never push it to 30 days.
        step = state.step
    else:
        step = min(state.step + 1, len(INTERVALS) - 1) if perfect else 0
    if step == state.step and perfect and srs.as_utc(state.due) > now:
        interval = max(1, -(-(srs.as_utc(state.due) - now) // timedelta(days=1)))
    else:
        interval = INTERVALS[step]
        state.step, state.due = step, now + timedelta(days=interval)
    state.updated_at = now
    db.add(ComponentRound(user_id=user.id, component=c, kind=kind, source=source, total=len(judged), correct=correct,
                          answers=judged, created_at=now))
    events.add_event(db, user, "atelier_round", now, feature=FEATURE,
                     props={"component": c, "kind": kind, "source": source, "total": len(judged), "correct": correct})
    db.commit()
    return {"correct": correct, "total": len(judged), "step": step, "interval_days": interval, "due": srs.as_utc(state.due)}


def later(db: Session, user: User, c: str, now: datetime) -> None:
    """"Pas aujourd'hui" in the session: nothing more from the workshop there today, the calendar untouched."""
    at, _ = _content()
    if c not in at.components:
        raise NotFound(c)
    db.add(ComponentRound(user_id=user.id, component=c, kind="skip", source="session", total=0, correct=0,
                          answers=[], created_at=now))
    db.commit()


def next_up(db: Session, user: User, now: datetime) -> tuple[str, str] | None:
    """What the session offers: the component review due longest, else the next lesson of the path, else nothing."""
    at, _ = _content()
    prog = _progress(db, user)
    due = sorted((srs.as_utc(p.due), c) for c, p in prog.items() if c in at.components and srs.as_utc(p.due) <= now)
    if due:
        return due[0][1], "review"
    for c in at.order:
        if c not in prog:
            return c, "lesson"
    return None


def today(db: Session, user: User, now: datetime, lang: str) -> dict | None:
    """The session's lesson or round: at most one a Paris day (or none after "Pas aujourd'hui")."""
    if not is_on(user):
        return None
    played = db.scalar(select(ComponentRound.id).where(
        ComponentRound.user_id == user.id, ComponentRound.source == "session",
        ComponentRound.created_at >= _day_start(now)).limit(1))
    if played is not None:
        return None
    found = next_up(db, user, now)
    if found is None:
        return None
    return build_round(db, user, found[0], found[1], now, lang)


def overview(db: Session, user: User, now: datetime, lang: str) -> dict:
    """The path by palier: each component, learned or not, due or not; the next lesson; how many are due."""
    at, kc = _content()
    prog = _progress(db, user)
    paliers = []
    for n, comps in enumerate(at.paliers):
        rows = []
        for c in comps:
            p = prog.get(c)
            due = srs.as_utc(p.due) if p else None
            rows.append({"char": c, "keyword": _keyword(kc, c, lang), "from": at.notes.get(c, {}).get("from"),
                         "count": len(at.components[c]["kanji"]), "learned": p is not None,
                         "step": p.step if p else None, "due": due, "due_now": due is not None and due <= now})
        paliers.append({"n": n + 1, "components": rows, "learned": sum(r["learned"] for r in rows), "total": len(rows)})
    found = next_up(db, user, now)
    nxt = next((c for c in at.order if c not in prog), None)
    return {"paliers": paliers, "next": nxt, "due": sum(1 for p in prog.values() if srs.as_utc(p.due) <= now),
            "learned": len([c for c in prog if c in at.components]), "total": len(at.order),
            "today": {"component": found[0], "kind": found[1]} if found else None}


def is_learned(db: Session, user: User, c: str) -> bool:
    return db.scalar(select(ComponentProgress.id).where(ComponentProgress.user_id == user.id,
                                                        ComponentProgress.component == c)) is not None


def in_path(c: str) -> bool:
    return c in atelier_content.content().components


def digest(db: Session, user: User, now: datetime) -> dict:
    """For the night digest: aggregated numbers and component characters only."""
    at, _ = _content()
    prog = _progress(db, user)
    learned = [c for c in at.order if c in prog]
    return {"learned": len(learned), "total": len(at.order),
            "due": sorted(c for c in learned if srs.as_utc(prog[c].due) <= now),
            "next": next((c for c in at.order if c not in prog), None)}
