"""Les jumeaux (Labo flag `twins`): groups of 2 to 4 look-alike words, contrasted side by side then in 3 to 6
interleaved questions, only once each word is known on its own (its meaning card in Review).

Interleaving helps most with highly similar, confusable categories (discriminative contrast), but learning similar
new words together in blocks hurts: nothing here touches the daily new words, and no round changes an FSRS card.
Each group has its own small calendar instead (1, 3, 7, 14, 30 days). Design:
docs/superpowers/specs/2026-12-03-jumeaux-design.md.
"""
from __future__ import annotations

import random
from collections import defaultdict
from datetime import datetime, time, timedelta, timezone

import fsrs
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.content import kanji as kanji_content
from app.content import twins as twins_content
from app.content.schema import has_kanji
from app.models import AnswerLog, Card, Item, TwinGroup, TwinRound, User
from app.services import days, events, kana, srs
from app.services.language import FR, pick

FEATURE = "twins"
INTERVALS = (1, 3, 7, 14, 30)
MIN_WORDS, MAX_WORDS = 2, 4
NEAR_MIN_MORA = 5  # near-homophones: at least 4 mora shared, one differing
SMALL_KANA = set("ゃゅょぁぃぅぇぉゎ")
REPEATED_MIN = 2  # a wrong reading typed this often that is another word's reading makes a pair
ORIGIN_ORDER = {"mine": 0, "curated": 1, "kanji": 2, "kana": 3}
KINDS = ("meaning", "word", "reading", "sentence")
BLANK = "＿＿"


class NotFound(Exception):
    pass


class NotReady(Exception):
    pass


class Invalid(Exception):
    pass


def key_of(slugs) -> str:
    return "+".join(sorted(slugs))


def chunks(words: list) -> list[list]:
    """Cut a family (sorted by frequency) into balanced groups of 2 to 4; a lone word makes no group."""
    n = len(words)
    if n < MIN_WORDS:
        return []
    parts = -(-n // MAX_WORDS)
    size, extra = divmod(n, parts)
    out, start = [], 0
    for i in range(parts):
        end = start + size + (1 if i < extra else 0)
        out.append(words[start:end])
        start = end
    return out


def _group(slugs: list[str], origin: str, hook: dict | None = None) -> dict:
    return {"key": key_of(slugs), "slugs": slugs, "origin": origin,
            "hook_fr": (hook or {}).get("hook_fr"), "hook_en": (hook or {}).get("hook_en")}


def _kanji_families(words: list[Item]) -> list[list[Item]]:
    """Words of the same length, the same but for one character, a kanji on both sides, and sharing a kanji."""
    by: dict[tuple, list[Item]] = defaultdict(list)
    for w in words:
        jp = w.jp
        if len(jp) < 2:
            continue
        for i, ch in enumerate(jp):
            rest = jp[:i] + jp[i + 1:]
            if has_kanji(ch) and has_kanji(rest):
                by[(len(jp), i, rest)].append(w)
    return [v for v in by.values() if len(v) >= MIN_WORDS]


def mora(reading: str) -> list[str]:
    """The mora of a reading: a small ゃ, ゅ, ょ (or ぁ...) joins the kana before it; っ, ん and ー count alone."""
    out: list[str] = []
    for ch in kana.normalize(reading):
        if ch in SMALL_KANA and out:
            out[-1] += ch
        else:
            out.append(ch)
    return out


def _kana_families(words: list[Item]) -> list[list[Item]]:
    """Words a learner plausibly mixes up by ear or when typing a reading, of the same kind (part of speech):
    - homophones written with different kanji (橋 / 箸, 回 / 階);
    - near-homophones: the same number of mora, at least 5, all the same but one (難しい / 恥ずかしい).
    Words of 4 mora or fewer one mora apart (弁当 / 伝統, 新聞 / 半分) share too little to be confused: noise."""
    by: dict[tuple, list[Item]] = defaultdict(list)
    for w in words:
        if not has_kanji(w.jp):
            continue
        m = mora(w.reading)
        by[(w.pos, "same", "".join(m))].append(w)
        if len(m) < NEAR_MIN_MORA:
            continue
        for i in range(len(m)):
            by[(w.pos, "near", len(m), i, "".join(m[:i]) + "_" + "".join(m[i + 1:]))].append(w)
    return [v for v in by.values() if len({w.jp for w in v}) >= MIN_WORDS]


def static_groups(items: list[Item]) -> dict[str, dict]:
    """Every group anyone can have: written by hand, then by kanji, then by kana (the first rule to find a set of
    words keeps it). Computed from the words in a few milliseconds, never stored."""
    words = sorted((i for i in items if i.kind == "word"), key=lambda i: (i.freq_rank, i.id))
    slugs = {w.slug for w in words}
    out: dict[str, dict] = {}
    for g in twins_content.curated():
        if all(s in slugs for s in g["words"]):
            grp = _group(list(g["words"]), "curated", g)
            out.setdefault(grp["key"], grp)
    rank = {w.slug: (w.freq_rank, w.id) for w in words}
    for origin, families in (("kanji", _kanji_families(words)), ("kana", _kana_families(words))):
        for family in families:
            family = sorted({w.slug for w in family}, key=rank.get)
            for chunk in chunks(family):
                if any(set(chunk) <= set(g["slugs"]) for g in out.values()):
                    continue  # already inside a group written by hand (or found by kanji)
                grp = _group(chunk, origin)
                out.setdefault(grp["key"], grp)
    return out


def partners(items: list[Item]) -> dict[str, set[str]]:
    """For each word, the words it is a twin of in some group (written by hand, by kanji or by kana)."""
    out: dict[str, set[str]] = defaultdict(set)
    for g in static_groups(items).values():
        for s in g["slugs"]:
            out[s].update(x for x in g["slugs"] if x != s)
    return out


def spread_new_words(db: Session, user: User, now: datetime, first: list[Item], candidates: list[Item],
                     quota: int) -> list[Item]:
    """The day's new words, never two twins on the same Paris day (learning look-alike new words together hurts):
    a candidate whose twin was introduced today, or is already chosen, waits for another day. `first` (the night
    plan's focus) is kept as it is; `candidates` come in order. Switch `twins` off: the candidates as they come."""
    if quota <= 0:
        return []
    if not is_on(user):
        return candidates[:quota]
    twin_of = partners(_all_items(db))
    today_ = days.today(now)
    taken = {slug for slug, at in db.execute(
        select(Item.slug, Card.introduced_at).join(Card, Card.item_id == Item.id).where(
            Card.user_id == user.id, Card.kind == srs.MEANING))
        if at is not None and days.today(srs.as_utc(at)) == today_}
    taken |= {i.slug for i in first}
    out = []
    for item in candidates:
        if len(out) >= quota:
            break
        if twin_of.get(item.slug, set()) & taken:
            continue
        out.append(item)
        taken.add(item.slug)
    return out


def _own_pairs(db: Session, user: User, items_by_id: dict[int, Item]) -> set[frozenset]:
    """Pairs of item slugs from this learner's own answers: confusions, and a wrong reading typed REPEATED_MIN times
    that is another word's reading. Never another learner's."""
    pairs: set[frozenset] = set()
    rows = db.execute(
        select(AnswerLog.item_id, AnswerLog.confused_with_item_id).where(
            AnswerLog.user_id == user.id, AnswerLog.verdict == kana.WRONG,
            AnswerLog.confused_with_item_id.is_not(None))
    ).all()
    for a, b in rows:
        if a in items_by_id and b in items_by_id and a != b:
            pairs.add(frozenset((items_by_id[a].slug, items_by_id[b].slug)))
    count = func.count(AnswerLog.id)
    repeated = db.execute(
        select(AnswerLog.item_id, AnswerLog.normalized)
        .where(AnswerLog.user_id == user.id, AnswerLog.verdict == kana.WRONG, AnswerLog.normalized != "")
        .group_by(AnswerLog.item_id, AnswerLog.normalized).having(count >= REPEATED_MIN)
    ).all()
    if repeated:
        by_reading: dict[str, list[Item]] = defaultdict(list)
        for it in items_by_id.values():
            if it.kind == "word":
                by_reading[kana.normalize(it.reading)].append(it)
        for item_id, typed in repeated:
            if item_id not in items_by_id:
                continue
            for other in by_reading.get(typed, [])[:1]:
                if other.id != item_id:
                    pairs.add(frozenset((items_by_id[item_id].slug, other.slug)))
    return pairs


def user_groups(db: Session, user: User, items: list[Item]) -> dict[str, dict]:
    """The static groups and this learner's own pairs; `yours` marks the groups born of their confusions."""
    groups = {k: {**g, "yours": False} for k, g in static_groups(items).items()}
    by_id = {i.id: i for i in items}
    for pair in _own_pairs(db, user, by_id):
        holders = [g for g in groups.values() if pair <= set(g["slugs"])]
        if holders:
            for g in holders:
                g["yours"] = True
        else:
            g = _group(sorted(pair), "mine")
            groups[g["key"]] = {**g, "yours": True}
    return groups


def _card_states(db: Session, user: User) -> tuple[set[int], set[int]]:
    """(item ids known on their own: a meaning card in Review; item ids with any card)."""
    known, met = set(), set()
    for item_id, kind, state in db.execute(select(Card.item_id, Card.kind, Card.state).where(Card.user_id == user.id)):
        met.add(item_id)
        if kind == srs.MEANING and state == int(fsrs.State.Review):
            known.add(item_id)
    return known, met


def _calendar(db: Session, user: User) -> dict[str, TwinGroup]:
    return {g.key: g for g in db.scalars(select(TwinGroup).where(TwinGroup.user_id == user.id))}


def _day_start(now: datetime) -> datetime:
    return datetime.combine(days.today(now), time(0), tzinfo=days.PARIS).astimezone(timezone.utc)


# The contrast card and the questions ----------------------------------------------------------------------------


def _affix(texts: list[str]) -> tuple[int, int]:
    """Lengths of the prefix and of the suffix every text shares (never overlapping in the shortest one)."""
    shortest = min(len(t) for t in texts)
    pre = 0
    while pre < shortest and len({t[pre] for t in texts}) == 1:
        pre += 1
    suf = 0
    while suf < shortest - pre and len({t[-1 - suf] for t in texts}) == 1:
        suf += 1
    return pre, suf


def _parts(text: str, texts: list[str], kanji_anywhere: bool) -> list[dict]:
    """Each character, shared (dimmed) when it is in the prefix or suffix all the texts share, or, for the written
    words, a kanji written in every one of them (学 in 学生, 学校 and 大学). ん in ばんごはん is not shared."""
    pre, suf = _affix(texts)
    common = set.intersection(*(set(t) for t in texts)) if kanji_anywhere else set()
    return [{"t": ch, "shared": i < pre or i >= len(text) - suf or (has_kanji(ch) and ch in common)}
            for i, ch in enumerate(text)]


def contrast(group: dict, items: dict[str, Item], lang: str) -> list[dict]:
    """Each word with its characters marked shared (dimmed) or not, and the keyword of each kanji that differs."""
    words = [items[s] for s in group["slugs"]]
    jps = [w.jp for w in words]
    readings = [w.reading for w in words]
    kc = kanji_content.content()
    out = []
    for w in words:
        parts = _parts(w.jp, jps, True)
        keys = []
        for ch in dict.fromkeys(p["t"] for p in parts if not p["shared"]):
            if has_kanji(ch):
                k = kc.kanji.get(ch)
                keys.append({"char": ch, "meaning": pick(k["meaning_fr"], k["meaning_en"], lang) if k else ""})
        out.append({
            "slug": w.slug, "jp": w.jp, "reading": w.reading, "meaning": pick(w.meaning_fr, w.meaning_en, lang),
            "parts": parts, "reading_parts": _parts(w.reading, readings, False), "keys": keys,
        })
    return out


def _available(kind: str, target: Item, words: list[Item]) -> bool:
    if kind == "meaning" or kind == "word":
        return len({w.meaning_fr for w in words}) == len(words)
    if kind == "reading":
        return len({kana.normalize(w.reading) for w in words}) == len(words)
    if kind == "sentence":
        return bool(target.example_jp and target.jp in target.example_jp and target.example_fr)
    return False


def _order_targets(slugs: list[str], n: int, rng: random.Random) -> list[str]:
    """Every word once, then more; never the same word twice in a row."""
    for _ in range(50):
        first = slugs[:]
        rng.shuffle(first)
        extra = [rng.choice(slugs) for _ in range(n - len(slugs))]
        seq = first + extra
        rng.shuffle(seq)
        if all(a != b for a, b in zip(seq, seq[1:])):
            return seq
    seq = []  # fallback: round-robin
    while len(seq) < n:
        seq += slugs
    return seq[:n]


def questions(group: dict, items: dict[str, Item], seed: str, lang: str) -> list[dict]:
    """len(words) + 2 questions (3 to 6), interleaved, the kinds taking turns, each skipped when ambiguous."""
    words = [items[s] for s in group["slugs"]]
    rng = random.Random(seed)
    n = min(6, max(3, len(words) + 2))
    targets = _order_targets(group["slugs"], n, rng)
    kinds = list(KINDS)
    rng.shuffle(kinds)
    out = []
    for i, slug in enumerate(targets):
        target = items[slug]
        kind = next((kinds[(i + j) % len(kinds)] for j in range(len(kinds))
                     if _available(kinds[(i + j) % len(kinds)], target, words)), "word")
        order = words[:]
        rng.shuffle(order)
        meaning = {w.slug: pick(w.meaning_fr, w.meaning_en, lang) for w in words}
        q = {"kind": kind, "target": slug, "prompt": "", "hint": None, "audio": None, "choices": []}
        if kind == "word":
            q["prompt"] = target.jp
            q["choices"] = [{"slug": w.slug, "label": meaning[w.slug], "jp": False} for w in order]
        else:
            q["choices"] = [{"slug": w.slug, "label": w.jp, "jp": True} for w in order]
            if kind == "meaning":
                q["prompt"] = meaning[slug]
            elif kind == "reading":
                q["prompt"] = target.reading
                q["audio"] = slug
            else:
                q["prompt"] = target.example_jp.replace(target.jp, BLANK, 1)
                q["hint"] = pick(target.example_fr, target.example_en, lang)
        out.append(q)
    return out


def _round(group: dict, items: dict[str, Item], user: User, now: datetime, lang: str) -> dict:
    hook = pick(group["hook_fr"], group["hook_en"], lang) if group.get("hook_fr") else None
    return {
        "key": group["key"], "origin": group["origin"], "yours": group.get("yours", False), "hook": hook,
        "words": contrast(group, items, lang),
        "questions": questions(group, items, f"{user.id}:{group['key']}:{days.today(now).isoformat()}", lang),
    }


# The API ----------------------------------------------------------------------------------------------------------


def is_on(user: User) -> bool:
    return events.flags_of(user)[FEATURE]


def _all_items(db: Session) -> list[Item]:
    return list(db.scalars(select(Item)))


def _ready(group: dict, ids: dict[str, int], known: set[int]) -> bool:
    return all(ids[s] in known for s in group["slugs"])


def _due_at(state: TwinGroup | None) -> datetime | None:
    return srs.as_utc(state.due) if state else None


def today(db: Session, user: User, now: datetime, lang: str = FR) -> dict | None:
    """The session's twin round: at most one a day, for a ready and due group, the learner's own confusions first."""
    if not is_on(user):
        return None
    played = db.scalar(select(TwinRound.id).where(
        TwinRound.user_id == user.id, TwinRound.source == "session", TwinRound.created_at >= _day_start(now)))
    if played is not None:
        return None
    items = _all_items(db)
    known, _ = _card_states(db, user)
    if not known:
        return None
    by_slug = {i.slug: i for i in items}
    ids = {i.slug: i.id for i in items}
    cal = _calendar(db, user)
    candidates = []
    for g in user_groups(db, user, items).values():
        if not _ready(g, ids, known):
            continue
        due = _due_at(cal.get(g["key"]))
        if due is not None and due > now:
            continue
        rank = min(by_slug[s].freq_rank for s in g["slugs"])
        never = due is None
        candidates.append(((not g["yours"], ORIGIN_ORDER[g["origin"]], not never,
                            due.timestamp() if due else 0, rank, g["key"]), g))
    if not candidates:
        return None
    return _round(min(candidates, key=lambda c: c[0])[1], by_slug, user, now, lang)


def list_groups(db: Session, user: User, now: datetime, lang: str = FR) -> dict:
    items = _all_items(db)
    by_slug = {i.slug: i for i in items}
    ids = {i.slug: i.id for i in items}
    known, met = _card_states(db, user)
    cal = _calendar(db, user)
    ready, waiting = [], 0
    for g in user_groups(db, user, items).values():
        if _ready(g, ids, known):
            st = cal.get(g["key"])
            due = _due_at(st)
            ready.append({
                "key": g["key"], "origin": g["origin"], "yours": g["yours"],
                "words": [{"slug": s, "jp": by_slug[s].jp, "reading": by_slug[s].reading,
                           "meaning": pick(by_slug[s].meaning_fr, by_slug[s].meaning_en, lang)} for s in g["slugs"]],
                "step": st.step if st else None, "due": due, "due_now": due is None or due <= now,
            })
        elif any(ids[s] in met for s in g["slugs"]):
            waiting += 1
    ready.sort(key=lambda g: (not g["yours"], not g["due_now"], g["due"] or now, ORIGIN_ORDER[g["origin"]], g["key"]))
    return {"groups": ready, "waiting": waiting}


def _ready_group(db: Session, user: User, key: str) -> tuple[dict, dict[str, Item]]:
    items = _all_items(db)
    group = user_groups(db, user, items).get(key)
    if group is None:
        raise NotFound(key)
    known, _ = _card_states(db, user)
    if not _ready(group, {i.slug: i.id for i in items}, known):
        raise NotReady(key)
    return group, {i.slug: i for i in items}


def practice(db: Session, user: User, key: str, now: datetime, lang: str = FR) -> dict:
    group, items = _ready_group(db, user, key)
    return _round(group, items, user, now, lang)


def record(db: Session, user: User, key: str, source: str, answers: list[dict], now: datetime) -> dict:
    """Judge a round (targets and choices within the group), keep it, and move the group's calendar: all right,
    one step up (the first time: 3 days); one wrong, back to 1 day. No FSRS card changes."""
    group, _ = _ready_group(db, user, key)
    slugs = set(group["slugs"])
    for a in answers:
        if a["target"] not in slugs or a["chosen"] not in slugs:
            raise Invalid("answers outside the group")
    correct = sum(1 for a in answers if a["target"] == a["chosen"])
    state = db.scalar(select(TwinGroup).where(TwinGroup.user_id == user.id, TwinGroup.key == key))
    perfect = correct == len(answers)
    if state is None:
        step = 1 if perfect else 0
        state = TwinGroup(user_id=user.id, key=key, step=step, due=now)
        db.add(state)
    else:
        step = min(state.step + 1, len(INTERVALS) - 1) if perfect else 0
    interval = INTERVALS[step]
    state.step, state.due, state.updated_at = step, now + timedelta(days=interval), now
    db.add(TwinRound(user_id=user.id, key=key, source=source, total=len(answers), correct=correct,
                     answers=answers, created_at=now))
    events.add_event(db, user, "twins_round", now, feature=FEATURE,
                     props={"origin": group["origin"], "yours": group.get("yours", False), "source": source,
                            "total": len(answers), "correct": correct})
    db.commit()
    return {"correct": correct, "total": len(answers), "step": step, "interval_days": interval,
            "due": srs.as_utc(state.due)}
