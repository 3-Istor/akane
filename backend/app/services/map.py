"""Les quartiers du sanctuaire: the map of the learner's words, computed at each request (no table).

One lantern per word of the 12 themes. Its light (`level`, the third field of a lantern) comes from its MEANING card,
with the same definition of retained as app/services/retained.py:
  U not seen (no card, or a card never reviewed), L learning (stability < 7 days), A anchored (7 days and more, or
  21 days and more not verified yet), R retained (srs.is_solid).
Each seen word is then in exactly one STATE (`state`, counted in `counts`, the sheet's tabs), checked in this order:
  f fragile: not retained (L or A) and it truly resists, by Mon bilan's codes: a leech (bilan.is_leech, over its
    meaning and reading cards, the first review of each card left out), a confusion (typed reading or twins), looked up
    3 times or more in stories in 14 days (lookups.pressing_item_ids), or a golden error in the last 14 days. A
    retained word is never fragile;
  E needs reviving: anchored or retained, and its recall today (FSRS-6, as Mon bilan) is under 0.8;
  then L, A or R as its light.
So U + L + A + R + E + f = total. A lantern's flags carry f or E (never both); a faded retained lantern keeps its R
light, at half strength.
Every query filters on the learner. Design: docs/superpowers/specs/2026-12-05-quartiers.md, sections 3, 5, 6 and 8.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from statistics import median

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.content import quartiers as content
from app.models import AnswerLog, Card, DayLog, Item, ReviewLog, TwinRound, User
from app.services import days, kana, lookups, retained, srs
from app.services.bilan import REVIEW, family_of, is_leech, retrievability
from app.services.language import FR, pick

ANCHOR_DAYS = 7
FADED_BELOW = 0.8
BREAK_DAYS = 5
GOLDEN_DAYS = 14
DISCOVER_DAYS = 7
DEFAULT_CARD_MS = 8000
MEDIAN_LOGS = 300
STATES = ("U", "L", "A", "R")
ALLEY_DISTRICTS = {"days": "clocher", "relative": "clocher", "numbers": "boulier", "counters": "boulier"}

FRAGILE, FADED = 1, 2  # bits of a lantern's flags


class UnknownDistrict(Exception):
    pass


@dataclass
class Word:
    id: int
    slug: str
    jp: str
    reading: str
    meaning: str
    tier: int
    n5: bool
    freq_rank: int
    family: str | None
    state: str = "U"
    faded: bool = False
    fragile: bool = False
    due: bool = False
    recall: float | None = None
    solid_today: datetime | None = None

    @property
    def kind(self) -> str:
        """The word's one state: U, f (fragile), E (needs reviving), else its light L, A or R."""
        if self.state == "U":
            return "U"
        if self.fragile:
            return "f"
        if self.faded:
            return "E"
        return self.state

    @property
    def flags(self) -> int:
        k = self.kind
        return FRAGILE if k == "f" else FADED if k == "E" else 0


@dataclass
class District:
    spec: dict
    index: int
    words: list[Word] = field(default_factory=list)


def _tag_map() -> dict[str, int]:
    return {d["tag"]: i for i, d in enumerate(content.districts())}


def _theme_tag(tags: list | None) -> str | None:
    for tag in tags or []:
        if not tag.startswith("jlpt-"):
            return tag
    return None


def _items(db: Session, lang: str) -> list[District]:
    specs = content.districts()
    by_tag = _tag_map()
    tiers = content.tiers()
    out = [District(spec=s, index=i) for i, s in enumerate(specs)]
    rows = db.execute(select(Item.id, Item.slug, Item.jp, Item.reading, Item.meaning_fr, Item.meaning_en, Item.tags,
                             Item.freq_rank, Item.pos).where(Item.kind == "word")).all()
    for id_, slug, jp, reading, mfr, men, tags, rank, pos in rows:
        i = by_tag.get(_theme_tag(tags))
        if i is None:
            continue
        fam = family_of(_FamilyProbe(slug, pos))
        out[i].words.append(Word(id=id_, slug=slug, jp=jp, reading=reading, meaning=pick(mfr, men, lang),
                                 tier=tiers.get(slug) or content.fallback_tier(tags), n5="jlpt-n5" in (tags or []),
                                 freq_rank=rank, family=fam))
    for d in out:
        d.words.sort(key=lambda w: (w.tier, not w.n5, w.freq_rank, w.slug))
    return out


@dataclass
class _FamilyProbe:
    slug: str
    pos: str


def _leech_ids(db: Session, uid: int, item_of: dict[int, int]) -> set[int]:
    """Mon bilan's leeches (bilan.is_leech): over the meaning and reading cards of each word (`item_of`: card id to
    item id, the learner's cards), the lapses and the "again" ratings past each card's first review (its
    presentation).

    One pass over the learner's own review log, each card's first review found by a window function, summed per card
    in SQL and per word here. No self-join and no join with cards: on tables never analysed (a fresh database, before
    autovacuum) PostgreSQL guessed one row for the self-join and nested it, rescanning the learner's whole log once
    per card (300 ms for 15,000 reviews); this plan has nothing to guess."""
    logs = (select(ReviewLog.card_id, ReviewLog.rating, ReviewLog.state_before, ReviewLog.reviewed_at,
                   func.min(ReviewLog.reviewed_at).over(partition_by=ReviewLog.card_id).label("first_at"))
            .where(ReviewLog.user_id == uid).subquery())
    again = (logs.c.rating == 1)
    lapses = func.sum(case((again & (logs.c.state_before == REVIEW), 1), else_=0))
    agains = func.sum(case((again & (logs.c.reviewed_at > logs.c.first_at), 1), else_=0))
    per_item: dict[int, list[int]] = {}
    for card_id, lp, a in db.execute(select(logs.c.card_id, lapses, agains).group_by(logs.c.card_id)).all():
        item_id = item_of.get(card_id)
        if item_id is None:
            continue
        t = per_item.setdefault(item_id, [0, 0])
        t[0] += lp or 0
        t[1] += a or 0
    return {item_id for item_id, (lp, a) in per_item.items() if is_leech(lp, a)}


def _confused_ids(db: Session, uid: int) -> set[int]:
    """Both words of a confusion, as Mon bilan: a typed reading that was another word's, or a twin taken for another."""
    out: set[int] = set()
    for a, b in db.execute(select(AnswerLog.item_id, AnswerLog.confused_with_item_id).where(
            AnswerLog.user_id == uid, AnswerLog.confused_with_item_id.is_not(None)).distinct()).all():
        out |= {a, b}
    slugs: set[str] = set()
    for answers in db.scalars(select(TwinRound.answers).where(TwinRound.user_id == uid)):
        for a in answers or []:
            target, chosen = a.get("target"), a.get("chosen")
            if target and chosen and target != chosen:
                slugs |= {target, chosen}
    if slugs:
        out |= set(db.scalars(select(Item.id).where(Item.slug.in_(slugs))))
    return out


def _fragile_ids(db: Session, user: User, now: datetime, item_of: dict[int, int]) -> set[int]:
    """Words that truly resist, by Mon bilan's codes (leech, confused, looked_up, golden in the last 14 days). The
    caller keeps only the words not retained."""
    uid = user.id
    golden = set(db.scalars(select(AnswerLog.item_id).where(
        AnswerLog.user_id == uid, AnswerLog.confident.is_(True), AnswerLog.verdict == kana.WRONG,
        AnswerLog.created_at >= now - timedelta(days=GOLDEN_DAYS)).distinct()))
    pressing = set(lookups.pressing_item_ids(db, user, now))
    return _leech_ids(db, uid, item_of) | _confused_ids(db, uid) | golden | pressing


def _apply_cards(db: Session, user: User, districts: list[District], now: datetime) -> None:
    rows = db.execute(select(Card.id, Card.item_id, Card.kind, Card.stability, Card.last_review, Card.verified,
                             Card.due).where(Card.user_id == user.id)).all()
    cards = {item_id: (stab, last, verified, due)
             for _id, item_id, kind, stab, last, verified, due in rows if kind == srs.MEANING}
    fragile = _fragile_ids(db, user, now, {r[0]: r[1] for r in rows})
    today = days.today(now)
    for d in districts:
        for w in d.words:
            c = cards.get(w.id)
            if c is None or c[1] is None:
                continue
            stab, last, verified, due = c
            stab = stab or 0.0
            last = srs.as_utc(last)
            if stab < ANCHOR_DAYS:
                w.state = "L"
            elif stab >= srs.SOLID_DAYS and verified:
                w.state = "R"
                if days.today(last) == today:
                    w.solid_today = last
            else:
                w.state = "A"
            w.recall = retrievability(stab, (now - last).total_seconds() / 86400)
            w.fragile = w.state in ("L", "A") and w.id in fragile
            w.faded = not w.fragile and w.state in ("A", "R") and w.recall is not None and w.recall < FADED_BELOW
            w.due = srs.as_utc(due) <= now


def _counts(words: list[Word]) -> dict:
    """Words by state, mutually exclusive: U + L + A + R + E + f = total."""
    c = {"total": len(words), "U": 0, "L": 0, "A": 0, "R": 0, "E": 0, "f": 0}
    for w in words:
        c[w.kind] += 1
    return c


def _tiers(words: list[Word]) -> list[dict]:
    out = []
    prev_ok = True
    for tier in content.TIERS:
        ws = [w for w in words if w.tier == tier]
        c = _counts(ws)
        # A ring is drawn paler while the ring inside has fewer than half its words anchored or retained, by their
        # light (faded or fragile ones included); never locked.
        out.append({"tier": tier, **c, "pale": not prev_ok})
        prev_ok = not ws or sum(w.state in ("A", "R") for w in ws) * 2 >= len(ws)
    return out


def _seed(*parts) -> int:
    return int(hashlib.sha256(":".join(str(p) for p in parts).encode()).hexdigest()[:12], 16)


def _revive(words: list[Word]) -> list[Word]:
    """Words to revive: faded, or fragile and due; the most faded first."""
    out = [w for w in words if w.faded or (w.fragile and w.due)]
    return sorted(out, key=lambda w: (w.recall if w.recall is not None else 0, w.slug))


def word_of_day(d: District, uid: int, day: date) -> dict | None:
    """A fragile word due today, else a word in learning, else a faded one, else a retained one ("a memory");
    never a word not seen. Stable for the Paris day."""
    seen = [w for w in d.words if w.state != "U"]
    groups = (("fragile", [w for w in seen if w.fragile and w.due]), ("learning", [w for w in seen if w.state == "L"]),
              ("faded", [w for w in seen if w.faded]), ("memory", [w for w in seen if w.state == "R"]))
    for why, ws in groups:
        if ws:
            w = ws[_seed(uid, day.isoformat(), d.spec["id"]) % len(ws)]
            return {"slug": w.slug, "jp": w.jp, "reading": w.reading, "meaning_fr": w.meaning, "why": why}
    return None


def curiosity(d: District, day: date, lang: str, words: dict[str, Word] | None = None) -> dict:
    cur = d.spec["curiosities"]
    c = cur[(day.toordinal() + d.index) % len(cur)]
    w = (words or {}).get(c["slug"])
    return {"text_fr": pick(c["text_fr"], c["text_en"], lang), "slug": c["slug"],
            "jp": w.jp if w else None, "reading": w.reading if w else None, "meaning_fr": w.meaning if w else None}


def _focus(user: User, today: date) -> dict:
    """The focus still in force: discover until its day, revive on its day only."""
    f = user.map_focus or {}
    out = {}
    disc = f.get("discover")
    if isinstance(disc, dict) and disc.get("until", "") >= today.isoformat():
        out["discover"] = disc
    rev = f.get("revive")
    if isinstance(rev, dict) and rev.get("day") == today.isoformat():
        out["revive"] = rev
    return out


def _action(d: District, focus: dict) -> dict:
    revive = _revive(d.words)
    if revive:
        return {"kind": "revive", "count": len(revive)}
    for tier in content.TIERS:
        unseen = sum(1 for w in d.words if w.tier == tier and w.state == "U")
        if unseen:
            disc = focus.get("discover") or {}
            active = disc.get("theme") == d.spec["theme"]
            return {"kind": "discover", "tier": tier, "count": unseen, "active": active,
                    "until": disc.get("until") if active else None}
    return {"kind": "memory", "story": d.spec["story"]}


def _median_ms(db: Session, uid: int) -> float:
    values = [v for v in db.scalars(select(ReviewLog.duration_ms).where(
        ReviewLog.user_id == uid, ReviewLog.duration_ms.is_not(None))
        .order_by(ReviewLog.reviewed_at.desc()).limit(MEDIAN_LOGS)) if v and v > 0]
    return median(min(v, 60_000) for v in values) if values else DEFAULT_CARD_MS


def _minutes(cards: int, ms: float) -> int:
    """About how long `cards` reviews take, rounded to 5 minutes, at least 5."""
    return max(5, int(round(cards * ms / 60_000 / 5)) * 5)


def _after_break(db: Session, uid: int, districts: list[District], today: date) -> dict | None:
    last = db.scalar(select(func.max(DayLog.day)).where(DayLog.user_id == uid))
    if last is None or (today - last).days <= BREAK_DAYS:
        return None
    faded = sorted(((sum(w.faded for w in d.words), d) for d in districts), key=lambda x: (-x[0], x[1].index))
    faded = [(n, d) for n, d in faded if n > 0]
    due = sum(1 for _, d in faded for w in d.words if w.due and w.state != "U")
    return {
        "days": (today - last).days,
        "faded": [d.spec["id"] for _, d in faded],
        "minutes": _minutes(due, _median_ms(db, uid)) if due else 0,
        "action": faded[0][1].spec["id"] if faded else None,
    }


def _kon_district(districts: list[District]) -> str:
    def score(d: District):
        return (len(_revive(d.words)), sum(w.state == "L" for w in d.words), -d.index)
    best = max(districts, key=score)
    if score(best)[:2] == (0, 0):
        return districts[0].spec["id"]
    return best.spec["id"]


def _alleys(d: District, lang: str) -> list[dict]:
    out = []
    for fam in ("days", "relative", "numbers", "counters"):
        if ALLEY_DISTRICTS[fam] != d.spec["id"]:
            continue
        ws = [w for w in d.words if w.family == fam]
        if ws:
            out.append({"id": fam, **_counts(ws), "lanterns": [[w.slug, w.tier, w.state, w.flags] for w in ws]})
    return out


def _header(d: District, lang: str) -> dict:
    s = d.spec
    return {"id": s["id"], "theme": s["theme"], "name_jp": s["name_jp"], "name_reading": s["name_reading"],
            "name_fr": pick(s["name_fr"], s["name_en"], lang), "resident": s["resident"],
            "line_jp": s["line_jp"], "line_fr": pick(s["line_fr"], s["line_en"], lang)}


def _load(db: Session, user: User, now: datetime, lang: str) -> list[District]:
    districts = _items(db, lang)
    _apply_cards(db, user, districts, now)
    return districts


def map_out(db: Session, user: User, now: datetime, lang: str = FR) -> dict:
    """GET /api/map."""
    today = days.today(now)
    districts = _load(db, user, now, lang)
    focus = _focus(user, today)
    solid_today = [w for d in districts for w in d.words if w.solid_today is not None]
    last_retained = max(solid_today, key=lambda w: w.solid_today) if solid_today else None
    out = []
    for d in districts:
        by_slug = {w.slug: w for w in d.words}
        out.append({
            **_header(d, lang),
            "counts": _counts(d.words),
            "tiers": _tiers(d.words),
            "lanterns": [[w.slug, w.tier, w.state, w.flags] for w in d.words],
            "alleys": _alleys(d, lang),
            "word_of_day": word_of_day(d, user.id, today),
            "curiosity": curiosity(d, today, lang, by_slug),
            "action": _action(d, focus),
        })
    return {
        "as_of": now.astimezone(days.PARIS).isoformat(),
        "day": today.isoformat(),
        "retained_total": retained.words(db, user),
        "after_break": _after_break(db, user.id, districts, today),
        "kon_district": _kon_district(districts),
        "last_retained": {"slug": last_retained.slug, "jp": last_retained.jp, "reading": last_retained.reading,
                          "meaning_fr": last_retained.meaning} if last_retained else None,
        "focus": focus or None,
        "districts": out,
    }


def _word_out(w: Word) -> dict:
    return {"slug": w.slug, "jp": w.jp, "reading": w.reading, "meaning_fr": w.meaning, "tier": w.tier,
            "state": w.state, "kind": w.kind, "faded": w.faded, "fragile": w.fragile}


def district_out(db: Session, user: User, district_id: str, now: datetime, lang: str = FR) -> dict:
    """GET /api/map/{district}: the sheet, with every word by state."""
    districts = _load(db, user, now, lang)
    d = next((x for x in districts if x.spec["id"] == district_id), None)
    if d is None:
        raise UnknownDistrict(district_id)
    today = days.today(now)
    focus = _focus(user, today)
    groups = {"R": [], "A": [], "L": [], "f": [], "E": [], "U": []}
    for w in d.words:
        groups[w.kind].append(_word_out(w))
    return {
        **_header(d, lang),
        "counts": _counts(d.words),
        "tiers": _tiers(d.words),
        "word_of_day": word_of_day(d, user.id, today),
        "curiosity": curiosity(d, today, lang, {w.slug: w for w in d.words}),
        "action": _action(d, focus),
        "revive": [w.slug for w in _revive(d.words)],
        "words": groups,
    }


# ---------------------------------------------------------------- focus: "Découvrir des mots d'ici", "Raviver"


def _district(district_id: str) -> dict:
    spec = next((s for s in content.districts() if s["id"] == district_id), None)
    if spec is None:
        raise UnknownDistrict(district_id)
    return spec


def set_focus(db: Session, user: User, district_id: str, kind: str, now: datetime, tier: int | None = None) -> dict:
    """discover: for 7 days, the day's new words come first from this district (and ring) within the quota; one
    district at a time. revive: today, this district's due cards come first in the session (never a card not due)."""
    spec = _district(district_id)
    today = days.today(now)
    f = dict(_focus(user, today))
    if kind == "discover":
        if tier is None:
            districts = _load(db, user, now, FR)
            d = next(x for x in districts if x.spec["id"] == district_id)
            tier = next((t for t in content.TIERS if any(w.tier == t and w.state == "U" for w in d.words)), 1)
        f["discover"] = {"theme": spec["theme"], "district": district_id, "tier": tier,
                         "until": (today + timedelta(days=DISCOVER_DAYS - 1)).isoformat()}
    else:
        f["revive"] = {"theme": spec["theme"], "district": district_id, "day": today.isoformat()}
    user.map_focus = f
    db.commit()
    return f


def clear_focus(db: Session, user: User, kind: str | None, now: datetime) -> dict:
    f = dict(_focus(user, days.today(now)))
    if kind is None:
        f = {}
    else:
        f.pop(kind, None)
    user.map_focus = f or None
    db.commit()
    return f


# ---------------------------------------------------------------- read by POST /api/session/start


def _theme_items(db: Session, tag: str, item_ids: set[int] | None = None) -> list[tuple[int, str, list, int]]:
    q = select(Item.id, Item.slug, Item.tags, Item.freq_rank).where(Item.kind == "word")
    if item_ids is not None:
        q = q.where(Item.id.in_(item_ids))
    return [r for r in db.execute(q).all() if _theme_tag(r[2]) == tag]


def _tag_of_theme(theme: str) -> str | None:
    return next((s["tag"] for s in content.districts() if s["theme"] == theme), None)


def discover_first(db: Session, user: User, now: datetime, candidates: list[Item], has_card) -> list[Item]:
    """New-word candidates of the discovered district first (its ring, then the others by ring), then the usual
    ones; the caller keeps the quota."""
    disc = _focus(user, days.today(now)).get("discover")
    tag = _tag_of_theme(disc["theme"]) if disc else None
    if not tag:
        return candidates
    tiers = content.tiers()
    want = disc.get("tier") or 1
    rows = [r for r in _theme_items(db, tag)]
    known = set(db.scalars(has_card))
    rows = [r for r in rows if r[0] not in known]
    if not rows:
        return candidates
    rank = lambda r: (tiers.get(r[1], content.fallback_tier(r[2])) != want,
                      tiers.get(r[1], content.fallback_tier(r[2])), "jlpt-n5" not in (r[2] or []), r[3], r[1])
    ids = [r[0] for r in sorted(rows, key=rank)]
    items = {i.id: i for i in db.scalars(select(Item).where(Item.id.in_(ids)))}
    first = [items[i] for i in ids if i in items]
    taken = {i.id for i in first}
    return first + [c for c in candidates if c.id not in taken]


def revive_first(db: Session, user: User, now: datetime, cards: list) -> list:
    """Due cards (CardOut) of the district to revive today first; never a card that is not due."""
    rev = _focus(user, days.today(now)).get("revive")
    tag = _tag_of_theme(rev["theme"]) if rev else None
    if not tag or not cards:
        return cards
    slugs = {c.item.slug for c in cards}
    ids = set(db.scalars(select(Item.id).where(Item.slug.in_(slugs))))
    mine = {r[1] for r in _theme_items(db, tag, ids)}
    first = [c for c in cards if c.item.slug in mine]
    return first + [c for c in cards if c.item.slug not in mine]
