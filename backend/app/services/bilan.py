"""Mon bilan: the learner's own analysis, from the tables that already exist (no table of its own).

Macro (retention over time, workload, retained words per week), meso (families of words, meaning vs reading,
sure vs guessing, other exercises) and micro (one row per word with its tags and reasons, its history).
Design and sources: docs/superpowers/specs/2026-12-03-bilan-design.md. Every query filters on the learner."""
import re
from collections import OrderedDict, defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone
from statistics import median
from threading import Lock

import fsrs
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.content.jlpt import LISTENING, LISTENING_DB
from app.content.schema import has_kanji
from app.models import (
    AnswerLog, Card, EarTrial, EarWord, Item, JlptResponse, LookupLog, ReviewLog, ScenePractice, Story, StoryAnswer,
    TwinRound, User, WritingChar,
)
from app.services import days, kana, lookups, srs, time_spent
from app.services.language import FR, pick

WINDOW_DAYS = 30
LOOKUP_DAYS = lookups.PRESS_DAYS
WEEKS = 12
FORECAST_DAYS = 14
LATENCY_CAP_MS = 60_000
PASS = 2  # Hard, Good and Easy count as recalled (as Anki and GET /api/stats)
REVIEW = int(fsrs.State.Review)
LEECH_LAPSES = 3
LEECH_AGAINS = 4
SLOW_FACTOR = 2.0
SLOW_MIN_OK = 3
WEAK_MIN_REVIEWS = 6
WEAK_MIN_AGAINS = 3
WEAK_MIN_RATE = 0.25
WEAK_FACTOR = 1.5
WEAK_LOOKUPS = 5
LOW_RETENTION = 0.85
LOW_RETENTION_MIN = 20
CURVE = [(0, 1), (2, 3), (4, 7), (8, 14), (15, 30), (31, None)]
CURVE_MIN = 5
JOURNAL_LIMIT = 50
JOURNAL_MAX = 200
EXPORT_JOURNAL = 300
TAGS = ("leech", "confused", "looked_up", "sound_not_kanji", "slow", "golden")

# Fine families that cut across the themes: what Brian says he confuses.
FAMILIES = ("days", "counters", "numbers", "relative")
RELATIVE = {
    "kyou", "ashita", "kinou", "asatte", "ototoi", "kesa", "konban", "raishuu", "senshuu", "konshuu", "maishuu",
    "kongetsu", "raigetsu", "sengetsu", "kotoshi", "rainen", "kyonen",
}
_DECAY = fsrs.Scheduler().parameters[20]
_FACTOR = 0.9 ** (-1 / _DECAY) - 1


def family_of(item: Item) -> str | None:
    if item.slug.endswith("youbi"):
        return "days"
    if item.pos == "compteur":
        return "counters"
    if item.pos == "nombre":
        return "numbers"
    if item.slug in RELATIVE:
        return "relative"
    return None


def theme_of(item: Item) -> str:
    for tag in item.tags or []:
        if not tag.startswith("jlpt-"):
            return tag
    return "survival" if item.kind == "pack" else "other"


def retrievability(stability: float | None, elapsed_days: float) -> float | None:
    """FSRS-6 forgetting curve: R(t, S) = (1 + factor * t / S) ^ -decay, R(S, S) = 0.9."""
    if not stability or stability <= 0:
        return None
    return (1 + _FACTOR * max(0.0, elapsed_days) / stability) ** -_DECAY


def _days_between(a: datetime, b: datetime) -> float:
    return (srs.as_utc(b) - srs.as_utc(a)).total_seconds() / 86400


def _paris_start(d: date) -> datetime:
    return datetime.combine(d, time(), tzinfo=days.PARIS).astimezone(timezone.utc)


def _rate(n: int, ok: int) -> float | None:
    return round(ok / n, 3) if n else None


def _median(values: list) -> float | None:
    return round(median(values), 1) if values else None


# ------------------------------------------------------------------ loading


class CardRow:
    """A card as plain values (an ORM object costs an attribute lookup per read: the whole history is read)."""
    __slots__ = ("id", "item_id", "kind", "state", "stability", "difficulty", "due", "last_review", "verified")

    def __init__(self, id, item_id, kind, state, stability, difficulty, due, last_review, verified):
        self.id, self.item_id, self.kind, self.state = id, item_id, kind, state
        self.stability, self.difficulty, self.verified = stability, difficulty, verified
        self.due = srs.as_utc(due)
        self.last_review = srs.as_utc(last_review) if last_review is not None else None


class LogRow:
    """One review, with its moment in UTC and its Paris day computed once."""
    __slots__ = ("id", "card_id", "rating", "at", "day", "duration_ms", "state_before", "stability_after",
                 "reviewed_at")

    def __init__(self, id, card_id, rating, reviewed_at, duration_ms, state_before, stability_after, days_of=None):
        self.id, self.card_id, self.rating = id, card_id, rating
        self.at = self.reviewed_at = srs.as_utc(reviewed_at)
        self.day = days_of(self.at) if days_of is not None else days.today(self.at)
        self.duration_ms, self.state_before, self.stability_after = duration_ms, state_before, stability_after


def _paris_days():
    """The Paris day of a UTC moment, memoized by hour (the zone changes on whole hours): the history has tens of
    thousands of reviews over a few hundred hours."""
    memo: dict[int, date] = {}

    def day_of(at: datetime) -> date:
        hour = int(at.timestamp()) // 3600
        d = memo.get(hour)
        if d is None:
            d = memo[hour] = days.today(at)
        return d

    return day_of


CARD_COLUMNS = (Card.id, Card.item_id, Card.kind, Card.state, Card.stability, Card.difficulty, Card.due,
                Card.last_review, Card.verified)
LOG_COLUMNS = (ReviewLog.id, ReviewLog.card_id, ReviewLog.rating, ReviewLog.reviewed_at, ReviewLog.duration_ms,
               ReviewLog.state_before, ReviewLog.stability_after)


@dataclass
class Data:
    now: datetime
    cards: list[CardRow]
    items: dict[int, Item]
    logs: dict[int, list[LogRow]]  # by card id, oldest first
    answers: list  # rows (item_id, verdict, confident, confused_with_item_id, first_typed)
    lookups: list  # rows (item_id, kind, story_id, created_at)
    writing: dict[str, WritingChar]
    twin_confusions: dict[str, set[str]] = field(default_factory=dict)
    ear: set[int] = field(default_factory=set)  # words ticked "known by ear, not the kanji" (EarWord)
    _all_logs: list | None = None
    _medians: dict | None = None

    def all_logs(self) -> list[tuple[CardRow, LogRow]]:
        if self._all_logs is None:
            by_id = {c.id: c for c in self.cards}
            self._all_logs = [(by_id[cid], log) for cid, logs in self.logs.items() if cid in by_id for log in logs]
        return self._all_logs


def load(db: Session, user: User, now: datetime) -> Data:
    cards = [CardRow(*r) for r in db.execute(select(*CARD_COLUMNS).where(Card.user_id == user.id))]
    logs: dict[int, list[LogRow]] = defaultdict(list)
    day_of = _paris_days()
    for r in db.execute(select(*LOG_COLUMNS).where(ReviewLog.user_id == user.id)
                        .order_by(ReviewLog.reviewed_at, ReviewLog.id)):
        logs[r[1]].append(LogRow(*r, days_of=day_of))
    # Plain rows, not ORM objects: only the columns read below.
    answers = db.execute(
        select(AnswerLog.item_id, AnswerLog.verdict, AnswerLog.confident, AnswerLog.confused_with_item_id,
               AnswerLog.first_typed).where(AnswerLog.user_id == user.id).order_by(AnswerLog.created_at)
    ).all()
    looks = db.execute(
        select(LookupLog.item_id, LookupLog.kind, LookupLog.story_id, LookupLog.created_at)
        .where(LookupLog.user_id == user.id, LookupLog.item_id.is_not(None))
    ).all()
    writing = {w.char: w for w in db.scalars(select(WritingChar).where(WritingChar.user_id == user.id))}
    twin: dict[str, set[str]] = defaultdict(set)
    for answers_of_round in db.scalars(select(TwinRound.answers).where(TwinRound.user_id == user.id)):
        for a in answers_of_round or []:
            target, chosen = a.get("target"), a.get("chosen")
            if target and chosen and target != chosen:
                twin[target].add(chosen)
                twin[chosen].add(target)
    ear = set(db.scalars(select(EarWord.item_id).where(EarWord.user_id == user.id)))
    ids = {c.item_id for c in cards} | {a.item_id for a in answers} | {lk.item_id for lk in looks} | ear
    ids |= {a.confused_with_item_id for a in answers if a.confused_with_item_id}
    items = {i.id: i for i in db.scalars(select(Item).where(Item.id.in_(ids)))} if ids else {}
    twin_slugs = set(twin) | {s for v in twin.values() for s in v}
    if twin_slugs - {i.slug for i in items.values()}:
        for i in db.scalars(select(Item).where(Item.slug.in_(twin_slugs))):
            items.setdefault(i.id, i)
    return Data(now, cards, items, dict(logs), answers, looks, writing, dict(twin), ear)


# ------------------------------------------------------------------ per card and per word


def is_leech(lapses: int, again: int) -> bool:
    """A word that keeps being forgotten (a leech), over its meaning and reading cards together: 3 lapses (an "again"
    on a card in review) or 4 "again" past each card's first review, which is the word's presentation. The one
    definition, also read by the map (app/services/map.py)."""
    return lapses >= LEECH_LAPSES or again >= LEECH_AGAINS


def card_stats(card: Card, logs: list[ReviewLog], now: datetime) -> dict:
    again = sum(1 for log in logs[1:] if log.rating == 1)  # the first review is the word's presentation
    lapses = sum(1 for log in logs if log.rating == 1 and log.state_before == REVIEW)
    ok_ms = [min(log.duration_ms, LATENCY_CAP_MS) for log in logs if log.rating >= 3 and log.duration_ms]
    r = retrievability(card.stability, _days_between(card.last_review, now)) if card.last_review else None
    return {
        "kind": card.kind,
        "state": card.state,
        "stability": round(card.stability, 2) if card.stability is not None else None,
        "difficulty": round(card.difficulty, 2) if card.difficulty is not None else None,
        "retrievability": round(r, 3) if r is not None else None,
        "due": srs.as_utc(card.due),
        "last_review": srs.as_utc(card.last_review) if card.last_review else None,
        "reviews": len(logs),
        "again": again,
        "lapses": lapses,
        "last_rating": logs[-1].rating if logs else None,
        "ok_count": len(ok_ms),
        "median_ms": _median(ok_ms),
        "solid": srs.is_solid(card),
    }


def _kind_medians(data: Data) -> dict[str, float | None]:
    if data._medians is None:
        values: dict[str, list[int]] = {srs.MEANING: [], srs.READING: []}
        for c, log in data.all_logs():
            if log.rating >= 3 and log.duration_ms and c.kind in values:
                values[c.kind].append(min(log.duration_ms, LATENCY_CAP_MS))
        data._medians = {k: (median(v) if v else None) for k, v in values.items()}
    return data._medians


def _item_out(item: Item, lang: str) -> dict:
    return {
        "slug": item.slug, "jp": item.jp, "reading": item.reading,
        "meaning_fr": pick(item.meaning_fr, item.meaning_en, lang), "theme": theme_of(item),
        "family": family_of(item), "kanji": has_kanji(item.jp),
    }


def word_rows(data: Data, lang: str = FR) -> list[dict]:
    now = data.now
    since_look = now - timedelta(days=LOOKUP_DAYS)
    medians = _kind_medians(data)
    rows: dict[int, dict] = {}

    def row(item_id: int) -> dict | None:
        item = data.items.get(item_id)
        if item is None:
            return None
        if item_id not in rows:
            rows[item_id] = {
                **_item_out(item, lang), "meaning": None, "reading_card": None,
                "lookups": {"recent": 0, "story_recent": 0, "reading": 0, "meaning": 0, "peeks": 0, "total": 0},
                "wrong": 0, "golden": 0, "close": 0, "confused_with": [], "writing_misses": 0,
                "tags": [], "reasons": [], "trouble": 0, "ear": item_id in data.ear,
            }
        return rows[item_id]

    for card in data.cards:
        r = row(card.item_id)
        if r is not None:
            r["meaning" if card.kind == srs.MEANING else "reading_card"] = card_stats(card, data.logs.get(card.id, []),
                                                                                     now)
    for look in data.lookups:
        r = row(look.item_id)
        if r is None:
            continue
        lk = r["lookups"]
        lk["total"] += 1
        lk[look.kind] = lk.get(look.kind, 0) + 1
        if look.story_id is None:
            lk["peeks"] += 1
        if srs.as_utc(look.created_at) >= since_look:
            lk["recent"] += 1
            if look.story_id is not None:
                lk["story_recent"] += 1
    confused: dict[int, set[int]] = defaultdict(set)
    for a in data.answers:
        r = row(a.item_id)
        if r is None:
            continue
        if a.verdict == kana.WRONG:
            r["wrong"] += 1
            if a.confident is True:
                r["golden"] += 1
        elif a.verdict == kana.CLOSE:
            r["close"] += 1
        if a.confused_with_item_id:
            confused[a.item_id].add(a.confused_with_item_id)
            confused[a.confused_with_item_id].add(a.item_id)
    by_slug = {i.slug: i.id for i in data.items.values()}
    for slug, others in data.twin_confusions.items():
        if slug in by_slug:
            confused[by_slug[slug]] |= {by_slug[o] for o in others if o in by_slug}
    for item_id, others in confused.items():
        r = row(item_id)
        if r is not None:
            r["confused_with"] = sorted(data.items[o].slug for o in others if o in data.items)
    for r in rows.values():
        r["writing_misses"] = sum(data.writing[c].misses for c in set(r["jp"]) if c in data.writing)
        _tag(r, medians)
    return sorted(rows.values(), key=lambda r: (-r["trouble"], r["slug"]))


def _tag(r: dict, medians: dict) -> None:
    m, rd, lk = r["meaning"], r["reading_card"], r["lookups"]
    tags, reasons = [], []
    cards = [c for c in (m, rd) if c]
    lapses = sum(c["lapses"] for c in cards)
    again = sum(c["again"] for c in cards)
    if is_leech(lapses, again):
        tags.append("leech")
        reasons.append({"code": "lapses" if lapses >= LEECH_LAPSES else "again",
                        "n": lapses if lapses >= LEECH_LAPSES else again})
    if r["confused_with"]:
        tags.append("confused")
        reasons.append({"code": "confused", "with": r["confused_with"]})
    retained = bool(m and m["solid"])
    if lk["story_recent"] >= lookups.PRESS_MIN and not retained:
        tags.append("looked_up")
        reasons.append({"code": "looked_up", "n": lk["story_recent"]})
    if r["kanji"]:
        meaning_ok = bool(m and m["lapses"] == 0 and (m["last_rating"] or 0) >= 3)
        traces = []
        if lk["reading"] >= 2:
            traces.append({"code": "reading_looked", "n": lk["reading"]})
        if rd and (rd["lapses"] >= 1 or rd["again"] >= 2):
            traces.append({"code": "reading_card", "n": rd["again"]})
        if r["wrong"] >= 2:
            traces.append({"code": "reading_wrong", "n": r["wrong"]})
        if r["writing_misses"] >= 2:
            traces.append({"code": "writing", "n": r["writing_misses"]})
        if meaning_ok and lk["story_recent"] >= lookups.PRESS_MIN:
            traces.append({"code": "looked_while_known", "n": lk["story_recent"]})
        # Said by the learner at the end of a story: known by ear, the kanji to learn, until the reading is solid.
        by_ear = r.get("ear") and not (rd and rd["solid"])
        if by_ear:
            traces.insert(0, {"code": "by_ear"})
        if (meaning_ok or by_ear) and traces:
            tags.append("sound_not_kanji")
            reasons += traces
    for c in cards:
        med = medians.get(c["kind"])
        if med and c["ok_count"] >= SLOW_MIN_OK and c["median_ms"] >= SLOW_FACTOR * med:
            tags.append("slow")
            reasons.append({"code": "slow", "kind": c["kind"], "ms": c["median_ms"], "usual": round(med)})
            break
    if r["golden"]:
        tags.append("golden")
        reasons.append({"code": "golden", "n": r["golden"]})
    r["tags"], r["reasons"] = tags, reasons
    r["trouble"] = 3 * lapses + 2 * again + 2 * r["wrong"] + 2 * r["golden"] + lk["recent"] + len(tags)


# ------------------------------------------------------------------ macro


def _solid_timeline(data: Data) -> list[tuple[datetime, int]]:
    """(moment, +1 or -1) each time a word becomes retained or stops being retained (its meaning card solid, as
    app/services/retained.py), from its review log."""
    events = []
    for card in data.cards:
        if card.kind != srs.MEANING:
            continue
        verified, solid = False, False
        for log in data.logs.get(card.id, []):
            verified = verified or log.rating >= 3
            now_solid = verified and (log.stability_after or 0) >= srs.SOLID_DAYS
            if now_solid != solid:
                events.append((log.at, 1 if now_solid else -1))
                solid = now_solid
    return sorted(events)


def overview(data: Data) -> dict:
    now = data.now
    today = days.today(now)
    logs = data.all_logs()
    since = now - timedelta(days=WINDOW_DAYS)

    # One pass over the history: reviews, agains and minutes per Paris day (30 days), per week (12 weeks), and the
    # true retention over 30 days by kind.
    window = [today - timedelta(days=i) for i in range(WINDOW_DAYS - 1, -1, -1)]
    per_day = {d: {"day": d.isoformat(), "reviews": 0, "again": 0, "ms": 0} for d in window}
    monday = days.week_bounds(today)[0]
    mondays = [monday - timedelta(weeks=i) for i in range(WEEKS - 1, -1, -1)]
    first_monday = mondays[0]
    week_reviews = [0] * WEEKS
    week_ret = [{srs.MEANING: [0, 0], srs.READING: [0, 0]} for _ in mondays]
    ret30 = {srs.MEANING: [0, 0], srs.READING: [0, 0]}
    recent_n, recent_ms, recent_days = 0, 0, set()
    for card, log in logs:
        d = log.day
        pd = per_day.get(d)
        if pd is not None:
            pd["reviews"] += 1
            pd["again"] += log.rating == 1
            pd["ms"] += min(log.duration_ms or 0, LATENCY_CAP_MS)
        w = (d - first_monday).days // 7
        if 0 <= w < WEEKS:
            week_reviews[w] += 1
            if log.state_before == REVIEW and card.kind in week_ret[w]:
                acc = week_ret[w][card.kind]
                acc[0] += 1
                acc[1] += log.rating >= PASS
        if log.at >= since:
            recent_n += 1
            recent_ms += min(log.duration_ms or 0, LATENCY_CAP_MS)
            recent_days.add(d)
            if log.state_before == REVIEW and card.kind in ret30:
                ret30[card.kind][0] += 1
                ret30[card.kind][1] += log.rating >= PASS
    day_rows = [{"day": v["day"], "reviews": v["reviews"], "again": v["again"], "minutes": round(v["ms"] / 60000, 1)}
                for v in per_day.values()]

    # Weeks: words retained at the end of each week, newly retained, true retention by kind.
    timeline = _solid_timeline(data)
    weeks = []
    for i, start in enumerate(mondays):
        begin, end = _paris_start(start), _paris_start(start + timedelta(days=7))
        solid = sum(delta for at, delta in timeline if at < end)
        gained = sum(1 for at, delta in timeline if begin <= at < end and delta > 0)
        weeks.append({
            "week": start.isoformat(), "solid": solid, "gained": gained, "reviews": week_reviews[i],
            "retention": {k: {"n": n, "ok": _rate(n, ok)} for k, (n, ok) in week_ret[i].items()},
        })

    # Workload ahead: cards due per Paris day; overdue ones count for today.
    forecast = {today + timedelta(days=i): 0 for i in range(FORECAST_DAYS)}
    for card in data.cards:
        d = max(today, days.today(card.due))
        if d in forecast:
            forecast[d] += 1
    forecast_rows = [{"day": d.isoformat(), "due": n} for d, n in forecast.items()]

    # Where the cards are, by stability.
    stages = {k: {"new": 0, "short": 0, "week": 0, "month": 0, "solid": 0} for k in (srs.MEANING, srs.READING)}
    rs = []
    reviewed = {cid for cid, lg in data.logs.items() if lg}
    words_on_way = 0
    for card in data.cards:
        st = stages.get(card.kind)
        if st is None:
            continue
        s = card.stability or 0
        solid = srs.is_solid(card)
        if card.kind == srs.MEANING and not solid and card.id in reviewed:
            words_on_way += 1
        if card.last_review is None:
            st["new"] += 1
        elif solid:
            st["solid"] += 1
        elif s < 1:
            st["short"] += 1
        elif s < 7:
            st["week"] += 1
        else:
            st["month"] += 1
        if card.last_review is not None:
            r = retrievability(card.stability, _days_between(card.last_review, now))
            if r is not None:
                rs.append(r)

    n_all = sum(v[0] for v in ret30.values())
    ok_all = sum(v[1] for v in ret30.values())
    words_solid = stages[srs.MEANING]["solid"]
    return {
        "cards": len(data.cards),
        # One definition of "mots retenus" (app/services/retained.py): meaning cards solid; readings apart.
        "solid": words_solid,
        "words_retained": words_solid,
        "readings_retained": stages[srs.READING]["solid"],
        "words_on_way": words_on_way,
        "reviews_total": len(logs),
        "reviews_30d": recent_n,
        "active_days_30d": len(recent_days),
        "minutes_30d": round(recent_ms / 60000, 1),
        "desired_retention": srs.DESIRED_RETENTION,
        "retention_30d": {
            **{k: {"n": n, "ok": _rate(n, ok)} for k, (n, ok) in ret30.items()},
            "all": {"n": n_all, "ok": _rate(n_all, ok_all)},
        },
        "memory_now": round(sum(rs) / len(rs), 3) if rs else None,
        "per_day": day_rows,
        "weeks": weeks,
        "forecast": forecast_rows,
        "stages": stages,
        "curve": curve(data),
    }


def curve(data: Data) -> list[dict]:
    """Observed recall by days since the previous review, beside what FSRS predicted (review-state reviews)."""
    buckets = [{"from": lo, "to": hi, "n": 0, "ok": 0, "predicted": 0.0} for lo, hi in CURVE]
    for logs in data.logs.values():
        for prev, log in zip(logs, logs[1:]):
            if log.state_before != REVIEW:
                continue
            t = (log.at - prev.at).total_seconds() / 86400
            r = retrievability(prev.stability_after, t)
            for b in buckets:
                if t >= b["from"] and (b["to"] is None or t < b["to"] + 1):
                    b["n"] += 1
                    b["ok"] += log.rating >= PASS
                    b["predicted"] += r or 0
                    break
    return [{"from": b["from"], "to": b["to"], "n": b["n"],
             "observed": _rate(b["n"], b["ok"]) if b["n"] >= CURVE_MIN else None,
             "predicted": round(b["predicted"] / b["n"], 3) if b["n"] >= CURVE_MIN else None} for b in buckets]


# ------------------------------------------------------------------ meso


def kinds(data: Data, rows: list[dict]) -> dict:
    since = data.now - timedelta(days=WINDOW_DAYS)
    medians = _kind_medians(data)
    out = {}
    for kind in (srs.MEANING, srs.READING):
        cards = [c for c in data.cards if c.kind == kind]
        reviewed = [c for c in cards if data.logs.get(c.id)]
        n = ok = reviews = again = 0
        for c in cards:
            logs = data.logs.get(c.id, [])
            for i, log in enumerate(logs):
                if log.at < since:
                    continue
                if log.state_before == REVIEW:
                    n += 1
                    ok += log.rating >= PASS
                if i > 0:
                    reviews += 1
                    again += log.rating == 1
        out[kind] = {
            "cards": len(cards),
            "solid": sum(1 for c in cards if srs.is_solid(c)),
            "learning": sum(1 for c in reviewed if not srs.is_solid(c)),
            "retention": {"n": n, "ok": _rate(n, ok)},
            "reviews": reviews,
            "again_rate": _rate(reviews, again),
            "median_stability": _median([c.stability for c in reviewed if c.stability is not None]),
            "median_ms": round(medians[kind]) if medians[kind] else None,
        }
    return out


def families(data: Data, rows: list[dict]) -> list[dict]:
    since = data.now - timedelta(days=WINDOW_DAYS)
    item_ids = {i.slug: i.id for i in data.items.values()}
    groups: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in rows:
        groups[("theme", r["theme"])].append(r)
        if r["family"]:
            groups[("family", r["family"])].append(r)
    # The learner's own again rate, past each card's first presentation, over 30 days.
    per_item: dict[int, list[int]] = defaultdict(lambda: [0, 0, 0, 0])  # reviews, again, review-state n, ok
    for c in data.cards:
        for i, log in enumerate(data.logs.get(c.id, [])):
            if log.at < since:
                continue
            acc = per_item[c.item_id]
            if i > 0:
                acc[0] += 1
                acc[1] += log.rating == 1
            if log.state_before == REVIEW:
                acc[2] += 1
                acc[3] += log.rating >= PASS
    total_reviews = sum(v[0] for v in per_item.values())
    own_rate = (sum(v[1] for v in per_item.values()) / total_reviews) if total_reviews else 0
    threshold = max(WEAK_MIN_RATE, WEAK_FACTOR * own_rate)
    out = []
    for (kind, fid), members in groups.items():
        acc = [0, 0, 0, 0]
        for r in members:
            for k, v in enumerate(per_item.get(item_ids.get(r["slug"]), [0, 0, 0, 0])):
                acc[k] += v
        reviews, again, n, ok = acc
        looked = sum(r["lookups"]["recent"] for r in members)
        rate = _rate(reviews, again)
        weak = (reviews >= WEAK_MIN_REVIEWS and again >= WEAK_MIN_AGAINS and (rate or 0) >= threshold) \
            or looked >= WEAK_LOOKUPS
        status = "weak" if weak else ("few" if reviews < WEAK_MIN_REVIEWS else "ok")
        worst = [{"slug": r["slug"], "jp": r["jp"]}
                 for r in sorted(members, key=lambda r: -r["trouble"]) if r["trouble"] > 0][:5]
        out.append({
            "id": fid, "kind": kind, "words": len(members),
            "solid": sum(1 for r in members if r["meaning"] and r["meaning"]["solid"]),
            "reviews": reviews, "again": again, "again_rate": rate, "retention": {"n": n, "ok": _rate(n, ok)},
            "lapses": sum(c["lapses"] for r in members for c in (r["meaning"], r["reading_card"]) if c),
            "leeches": sum(1 for r in members if "leech" in r["tags"]),
            "lookups": looked, "wrong": sum(r["wrong"] for r in members), "status": status, "worst": worst,
        })
    order = {"weak": 0, "ok": 1, "few": 2}
    return sorted(out, key=lambda f: (order[f["status"]], f["kind"] != "family", -(f["again_rate"] or 0),
                                      -f["lookups"], f["id"]))


def calibration(data: Data) -> dict:
    sure, guess = [0, 0], [0, 0]
    hints = [0, 0]
    for a in data.answers:
        if a.confident is not None:
            acc = sure if a.confident else guess
            acc[0] += 1
            acc[1] += a.verdict == kana.CORRECT
        if a.first_typed:
            hints[0] += 1
            hints[1] += a.verdict == kana.CORRECT
    return {
        "sure": {"n": sure[0], "ok": _rate(*sure)},
        "guess": {"n": guess[0], "ok": _rate(*guess)},
        "golden": sum(1 for a in data.answers if a.confident is True and a.verdict == kana.WRONG),
        "hints": {"n": hints[0], "rescued": hints[1]},
    }


def exercises(db: Session, user: User, now: datetime) -> dict:
    since = now - timedelta(days=WINDOW_DAYS)

    def rates(rows) -> list[dict]:
        acc: dict[str, list[int]] = defaultdict(lambda: [0, 0])
        for key, correct in rows:
            acc[key][0] += 1
            acc[key][1] += bool(correct)
        return [{"id": k, "n": n, "ok": _rate(n, ok)} for k, (n, ok) in sorted(acc.items())]

    dojo = rates(db.execute(select(EarTrial.contrast, EarTrial.correct).where(
        EarTrial.user_id == user.id, EarTrial.created_at >= since)).all())
    jlpt = rates((LISTENING if section == LISTENING_DB else section, correct) for section, correct in db.execute(
        select(JlptResponse.section, JlptResponse.correct).where(
            JlptResponse.user_id == user.id, JlptResponse.mode == "drill", JlptResponse.created_at >= since)).all())
    stories = rates(db.execute(select(StoryAnswer.phase, StoryAnswer.correct).where(
        StoryAnswer.user_id == user.id, StoryAnswer.created_at >= since)).all())
    chars = list(db.scalars(select(WritingChar).where(WritingChar.user_id == user.id)))
    rounds = list(db.execute(select(TwinRound.total, TwinRound.correct).where(
        TwinRound.user_id == user.id, TwinRound.created_at >= since)).all())
    scenes = defaultdict(int)
    for rating in db.scalars(select(ScenePractice.rating).where(ScenePractice.user_id == user.id)):
        scenes[rating] += 1
    return {
        "dojo": dojo,
        "jlpt_drills": jlpt,
        "story_questions": stories,
        "writing": {"chars": len(chars), "attempts": sum(c.attempts for c in chars),
                    "misses": sum(c.misses for c in chars),
                    "missed_now": sorted(c.char for c in chars if c.misses >= 2 and c.streak < 3)},
        "twins": {"rounds": len(rounds), "questions": sum(t for t, _ in rounds), "correct": sum(c for _, c in rounds)},
        "scenes": dict(scenes),
    }


def advice(ov: dict, fams: list[dict], rows: list[dict], cal: dict) -> list[dict]:
    """What to do, as codes the app words (i18n bilan.advice.*): most useful first."""
    out = []
    # A theme is not named again when a fine family inside it (the days in "time", the counters in
    # "numbers-counters") is already named: one sentence per problem.
    themes_of = defaultdict(set)
    for r in rows:
        if r["family"]:
            themes_of[r["family"]].add(r["theme"])
    named_themes: set[str] = set()
    for f in fams:
        if f["status"] != "weak" or len([a for a in out if a["code"] == "family"]) >= 3:
            continue
        if f["kind"] == "theme" and f["id"] in named_themes:
            continue
        out.append({"code": "family", "id": f["id"], "kind": f["kind"]})
        if f["kind"] == "family":
            named_themes |= themes_of[f["id"]]
    count = {t: sum(1 for r in rows if t in r["tags"]) for t in TAGS}
    if count["looked_up"]:
        out.append({"code": "looked_up", "n": count["looked_up"]})
    if count["leech"]:
        out.append({"code": "leech", "n": count["leech"]})
    if count["sound_not_kanji"]:
        out.append({"code": "sound_not_kanji", "n": count["sound_not_kanji"]})
    if cal["golden"]:
        out.append({"code": "golden", "n": cal["golden"]})
    ret = ov["retention_30d"]["all"]
    if ret["n"] >= LOW_RETENTION_MIN and (ret["ok"] or 0) < LOW_RETENTION:
        out.append({"code": "retention_low", "ok": ret["ok"]})
    forecast = ov["forecast"]
    if forecast:
        typical = median(d["due"] for d in forecast) or 0
        peak = max(forecast[1:], key=lambda d: d["due"], default=None)
        if peak and peak["due"] >= max(20, 2 * typical):
            out.append({"code": "peak", "day": peak["day"], "n": peak["due"]})
    return out


# ------------------------------------------------------------------ the endpoints


# The analysis of a learner is kept in memory until something it reads changes (a review, a new card, a typed
# answer, a lookup, a written character, a twins round, a word known by ear), the hour turns (retrievability and
# windows move with the clock) or the language changes. Only a cache: a miss computes everything again, so a
# restarted or scaled pod is right at once. Exercises and time are read fresh each time (cheap queries).
CACHE_SIZE = 16
_cache: "OrderedDict[tuple, dict]" = OrderedDict()
_cache_lock = Lock()


def _fingerprint(db: Session, user: User) -> tuple:
    """Aggregates over the learner's rows (indexed by user), in one statement: a few milliseconds."""
    uid = user.id
    parts = [
        (Card.user_id, [func.count(Card.id), func.max(Card.id), func.max(Card.last_review), func.sum(Card.stability),
                        func.sum(case((Card.verified.is_(True), 1), else_=0))]),
        (ReviewLog.user_id, [func.count(ReviewLog.id), func.max(ReviewLog.id)]),
        (AnswerLog.user_id, [func.count(AnswerLog.id), func.max(AnswerLog.id)]),
        (LookupLog.user_id, [func.count(LookupLog.id), func.max(LookupLog.id)]),
        (WritingChar.user_id, [func.count(WritingChar.id), func.sum(WritingChar.attempts),
                               func.sum(WritingChar.misses)]),
        (TwinRound.user_id, [func.count(TwinRound.id), func.max(TwinRound.id)]),
        (EarWord.user_id, [func.count(EarWord.id), func.max(EarWord.id)]),
    ]
    cols = [select(agg).where(owner == uid).scalar_subquery() for owner, aggs in parts for agg in aggs]
    return tuple(db.execute(select(*cols)).one())


def _core(db: Session, user: User, now: datetime, lang: str) -> dict:
    """rows, overview, families, calibration and kinds: computed once per change of the learner's data."""
    hour = now.astimezone(timezone.utc).replace(minute=0, second=0, microsecond=0)
    key = (str(db.get_bind().url), user.id, lang, hour, _fingerprint(db, user))
    with _cache_lock:
        hit = _cache.get(key)
        if hit is not None:
            _cache.move_to_end(key)
            return hit
    data = load(db, user, now)
    rows = word_rows(data, lang)
    ov = overview(data)
    fams = families(data, rows)
    cal = calibration(data)
    core = {"rows": rows, "overview": ov, "families": fams, "calibration": cal, "kinds": kinds(data, rows),
            "tags": {t: sum(1 for r in rows if t in r["tags"]) for t in TAGS},
            "ids": {i.slug: i.id for i in data.items.values()}, "medians": _kind_medians(data)}
    with _cache_lock:
        _cache[key] = core
        while len(_cache) > CACHE_SIZE:
            _cache.popitem(last=False)
    return core


def bilan(db: Session, user: User, now: datetime, lang: str = FR) -> dict:
    core = _core(db, user, now, lang)
    rows, ov, fams, cal = core["rows"], core["overview"], core["families"], core["calibration"]
    return {
        "generated_at": now,
        "overview": ov,
        "kinds": core["kinds"],
        "families": fams,
        "calibration": cal,
        "exercises": exercises(db, user, now),
        "tags": core["tags"],
        "words": len(rows),
        "advice": advice(ov, fams, rows, cal),
        "time": time_spent.summary(db, user, now),
    }


def words(db: Session, user: User, now: datetime, lang: str = FR) -> list[dict]:
    return _core(db, user, now, lang)["rows"]


WORDS_PAGE = 30
WORDS_PAGE_MAX = 100
WORD_FILTERS = ("all",) + TAGS


def words_page(db: Session, user: User, now: datetime, lang: str = FR, filter: str = "all", offset: int = 0,
               limit: int = WORDS_PAGE) -> dict:
    """One page of the words (most trouble first), with the count of each filter: the screen is not 45,000 px
    tall and the answer not 345 KB."""
    core = _core(db, user, now, lang)
    rows = core["rows"]
    shown = rows if filter == "all" else [r for r in rows if filter in r["tags"]]
    page = shown[offset:offset + limit]
    nxt = offset + len(page)
    return {"rows": page, "total": len(shown), "counts": {"all": len(rows), **core["tags"]},
            "next_offset": nxt if nxt < len(shown) else None}


class UnknownWord(Exception):
    pass


def word(db: Session, user: User, slug: str, now: datetime, lang: str = FR) -> dict:
    """One word's row (or an empty one when never met), its whole review history and its lookups."""
    item = db.scalar(select(Item).where(Item.slug == slug))
    if item is None:
        raise UnknownWord(slug)
    rows = {r["slug"]: r for r in words(db, user, now, lang)}
    row = rows.get(slug) or {**_item_out(item, lang), "meaning": None, "reading_card": None, "tags": [],
                             "reasons": [], "lookups": None, "confused_with": []}
    looks = db.execute(
        select(LookupLog.kind, LookupLog.created_at, Story.slug, Story.title_jp)
        .outerjoin(Story, Story.id == LookupLog.story_id)
        .where(LookupLog.user_id == user.id, LookupLog.item_id == item.id)
        .order_by(LookupLog.created_at.desc())
    ).all()
    confused = [{**_item_out(o, lang)} for o in db.scalars(select(Item).where(Item.slug.in_(row["confused_with"])))]
    return {
        "word": row,
        "history": journal(db, user, None, JOURNAL_MAX * 5, slug, lang)["entries"],
        "lookups": [{"kind": k, "at": srs.as_utc(at), "story": s, "story_jp": t} for k, at, s, t in looks],
        "confused": confused,
        "example_jp": item.example_jp,
        "example_fr": pick(item.example_fr, item.example_en, lang),
    }


def journal(db: Session, user: User, before: int | None, limit: int, item_slug: str | None = None,
            lang: str = FR) -> dict:
    """The learner's review log, newest first, by pages of `limit` (next page: before=next_before)."""
    q = (select(ReviewLog, Card, Item).join(Card, Card.id == ReviewLog.card_id).join(Item, Item.id == Card.item_id)
         .where(ReviewLog.user_id == user.id))
    if before is not None:
        q = q.where(ReviewLog.id < before)
    if item_slug is not None:
        q = q.where(Item.slug == item_slug)
    rows = db.execute(q.order_by(ReviewLog.id.desc()).limit(limit + 1)).all()
    more = len(rows) > limit
    rows = rows[:limit]
    card_ids = {c.id for _, c, _ in rows}
    previous: dict[int, list[tuple[int, datetime]]] = defaultdict(list)
    answers: dict[tuple[int, datetime], AnswerLog] = {}
    if card_ids:
        for cid, lid, at in db.execute(select(ReviewLog.card_id, ReviewLog.id, ReviewLog.reviewed_at)
                                       .where(ReviewLog.user_id == user.id, ReviewLog.card_id.in_(card_ids))
                                       .order_by(ReviewLog.id)):
            previous[cid].append((lid, srs.as_utc(at)))
        for a in db.scalars(select(AnswerLog).where(AnswerLog.user_id == user.id, AnswerLog.card_id.in_(card_ids))):
            answers[(a.card_id, srs.as_utc(a.created_at))] = a
    confused_ids = {a.confused_with_item_id for a in answers.values() if a.confused_with_item_id}
    confused = dict(db.execute(select(Item.id, Item.slug).where(Item.id.in_(confused_ids))).all()) \
        if confused_ids else {}
    entries = []
    for log, card, item in rows:
        at = srs.as_utc(log.reviewed_at)
        before_this = [t for lid, t in previous[card.id] if lid < log.id]
        a = answers.get((card.id, at))
        entries.append({
            "id": log.id, "at": at, "day": days.today(at).isoformat(), "card_id": card.id, "kind": card.kind,
            "slug": item.slug, "jp": item.jp, "reading": item.reading,
            "meaning_fr": pick(item.meaning_fr, item.meaning_en, lang),
            "rating": log.rating, "state_before": log.state_before,
            "stability_after": round(log.stability_after, 2) if log.stability_after is not None else None,
            "interval_days": round(_days_between(at, log.due_after), 2),
            "elapsed_days": round(_days_between(before_this[-1], at), 2) if before_this else None,
            "duration_ms": log.duration_ms,
            "typed": a.typed if a else None, "verdict": a.verdict if a else None,
            "confident": a.confident if a else None, "first_typed": a.first_typed if a else None,
            "confused_with": confused.get(a.confused_with_item_id) if a else None,
        })
    return {"entries": entries, "next_before": entries[-1]["id"] if more and entries else None}


# ------------------------------------------------------------------ for an AI


_KANA = re.compile(r"^[ぁ-ゖァ-ヺー]{1,20}$")


def _kana_only(text: str | None) -> str | None:
    """A typed reading goes to an AI only when it is kana: anything else could be free text."""
    return text if text and _KANA.match(text) else None


def _card_compact(c: dict | None) -> dict | None:
    if not c:
        return None
    return {"st": c["state"], "s": c["stability"], "d": c["difficulty"], "R": c["retrievability"],
            "due": days.today(c["due"]).isoformat(), "n": c["reviews"], "again": c["again"], "lapses": c["lapses"],
            "last": c["last_rating"], "ms": c["median_ms"], "solid": c["solid"]}


LEGEND = {
    "words": "one row per word met; m meaning card (see the word, recall its meaning), r reading card (see the "
             "kanji, type the reading); st FSRS state (1 learning, 2 review, 3 relearning), s stability in days, "
             "d difficulty 1-10, R recall probability today, n reviews, again ratings 1 after the first "
             "presentation, lapses ratings 1 from review state, last last rating 1-4, ms median time of right "
             "answers (card shown to rating, capped at 60 s); lk lookups (recent = 14 days, story_recent in "
             "stories, peeks = reading peeked during a session); wrong typed readings, golden wrong while sure",
    "journal": "newest first: at, k card kind, rt rating 1-4, sb state before, sa stability after, iv interval "
               "given in days, el days since the previous review, ms duration, ty typed reading (kana only), "
               "v verdict, sure, first try before a hint, cw confused with",
    "time": "active seconds measured by the app (page visible, a touch in the last minute or audio playing), per "
            "Paris day over 30 days by activity, and per activity this week and last week; since: first day measured. "
            "overview.per_day minutes are only the time on review cards (card shown to first rating)",
    "rates": "ok is a share 0-1; retention counts ratings 2-4 on cards in review state; target is "
             "desired_retention",
}


def export(db: Session, user: User, now: datetime, lang: str = FR) -> dict:
    core = _core(db, user, now, lang)
    rows, ov, fams, cal = core["rows"], core["overview"], core["families"], core["calibration"]
    journal_rows = journal(db, user, None, EXPORT_JOURNAL, None, lang)["entries"]
    return {
        "v": 1,
        "app": "Akane (Japanese for a French speaker; FSRS, desired retention 0.9)",
        "generated_at": now,
        "lang": lang,
        "settings": {"new_per_day": user.new_per_day, "reading_per_day": user.reading_per_day,
                     "desired_retention": srs.DESIRED_RETENTION, "solid_days": srs.SOLID_DAYS},
        "legend": LEGEND,
        "overview": ov,
        "kinds": core["kinds"],
        "families": fams,
        "calibration": cal,
        "exercises": exercises(db, user, now),
        "advice": advice(ov, fams, rows, cal),
        "time": time_spent.summary(db, user, now),
        "words": [{
            "slug": r["slug"], "jp": r["jp"], "r": r["reading"], "fr": r["meaning_fr"], "theme": r["theme"],
            "fam": r["family"], "m": _card_compact(r["meaning"]), "rd": _card_compact(r["reading_card"]),
            "lk": r["lookups"], "wrong": r["wrong"], "golden": r["golden"], "cw": r["confused_with"],
            "wm": r["writing_misses"], "tags": r["tags"],
        } for r in rows],
        "journal": [{
            "at": e["at"], "slug": e["slug"], "k": e["kind"][0], "rt": e["rating"], "sb": e["state_before"],
            "sa": e["stability_after"], "iv": e["interval_days"], "el": e["elapsed_days"], "ms": e["duration_ms"],
            "ty": _kana_only(e["typed"]), "v": e["verdict"], "sure": e["confident"],
            "first": _kana_only(e["first_typed"]), "cw": e["confused_with"],
        } for e in journal_rows],
    }


# ------------------------------------------------------------------ for the night digest


def digest_part(db: Session, user: User, now: datetime) -> dict:
    """A few aggregates for get_learner_digest: numbers and content ids only."""
    core = _core(db, user, now, FR)
    rows, ids, fams, cal, medians = core["rows"], core["ids"], core["families"], core["calibration"], core["medians"]
    return {
        "weak": [{"f": f["id"], "n": f["reviews"], "again": f["again_rate"], "lk": f["lookups"]}
                 for f in fams if f["status"] == "weak"][:3],
        "leech": [ids[r["slug"]] for r in rows if "leech" in r["tags"]][:6],
        "looked": [[ids[r["slug"]], r["lookups"]["story_recent"]] for r in rows if "looked_up" in r["tags"]][:6],
        "kanji_gap": [ids[r["slug"]] for r in rows if "sound_not_kanji" in r["tags"]][:6],
        "slow": [ids[r["slug"]] for r in rows if "slow" in r["tags"]][:6],
        "golden": [ids[r["slug"]] for r in rows if "golden" in r["tags"]][:6],
        "cal": {"sure": [cal["sure"]["n"], cal["sure"]["ok"]], "guess": [cal["guess"]["n"], cal["guess"]["ok"]]},
        "ms": {k[0]: round(v) if v else None for k, v in medians.items()},
    }
