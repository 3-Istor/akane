"""Les kanji: one kanji with its components, its words in Akane and its sound families."""
from __future__ import annotations

import random

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.content import kanji as content
from app.models import Card, EarWord, Item, User
from app.schemas.kanji import KanjiBrief, KanjiListOut, KanjiOut
from app.services import atelier, srs
from app.services.events import flags_of
from app.services.language import pick
from app.services.origins import kanji_origin

MAX_CHOICES = 4


plain = content.plain
match = content.match


def word_status(db: Session, user: User) -> dict[int, str]:
    """item id -> 'solid' or 'learning', for every word with a card (either kind)."""
    solid = Card.verified.is_(True) & (func.coalesce(Card.stability, 0) >= srs.SOLID_DAYS)
    rows = db.execute(select(Card.item_id, solid).where(Card.user_id == user.id)).all()
    out: dict[int, str] = {}
    for item_id, is_solid in rows:
        if is_solid:
            out[item_id] = "solid"
        else:
            out.setdefault(item_id, "learning")
    return out


def met_kanji(db: Session, user: User) -> dict[str, bool]:
    """kanji -> solid?, for every kanji written in a word the learner has in the reviews."""
    status = word_status(db, user)
    if not status:
        return {}
    out: dict[str, bool] = {}
    for item_id, jp in db.execute(select(Item.id, Item.jp).where(Item.id.in_(status))).all():
        for ch in jp:
            out[ch] = out.get(ch, False) or status[item_id] == "solid"
    return out


def list_kanji(db: Session, user: User, lang: str) -> KanjiListOut:
    c = content.content()
    met = met_kanji(db, user)
    return KanjiListOut(kanji=[
        KanjiBrief(char=ch, meaning=pick(k["meaning_fr"], k["meaning_en"], lang), strokes=len(k["strokes"]),
                   met=ch in met, solid=met.get(ch, False))
        for ch, k in c.kanji.items()
    ])


def _family(c: content.KanjiContent, key: str, role: str, met: dict, lang: str) -> dict:
    fam = c.families[key]
    reading = fam["reading"]
    members = []
    for m in fam["members"]:
        members.append({
            "char": m["c"], "on": m["on"], "meaning": pick(m["meaning_fr"], m["meaning_en"], lang),
            "match": match(m["on"], reading), "in_akane": m["c"] in c.kanji, "met": m["c"] in met,
        })
    near = [m for m in members if m["match"] == "near"]
    near_readings = list(dict.fromkeys(m["on"][0] for m in near))
    head = fam["head"]
    keyword = c.meanings.get(head)
    head_meaning = pick(keyword["fr"], keyword["en"], lang) if keyword else None
    if head_meaning is None and head in c.kanji:
        head_meaning = pick(c.kanji[head]["meaning_fr"], c.kanji[head]["meaning_en"], lang)
    return {
        "phonetic": head, "phonetic_meaning": head_meaning or "", "role": role, "reading": reading,
        "same": sum(1 for m in members if m["match"] == "same"), "near": len(near), "near_readings": near_readings,
        "total": len(members), "members": members,
    }


def _guess(c: content.KanjiContent, ch: str, k: dict, fam: dict | None, met: dict) -> dict | None:
    """Kon asks "how is it read, do you think?" when the kanji is new but its sound family is not."""
    if fam is None or ch in met or not k["on"]:
        return None
    known = [m["char"] for m in fam["members"] if m["char"] != ch and m["met"]]
    if not known:
        return None
    rng = random.Random(ord(ch))
    taken = {plain(fam["reading"])} | {plain(r) for r in k["on"]}
    pool = sorted({f["reading"] for f in c.families.values()} - {fam["reading"], *k["on"]})
    pool = [r for r in pool if plain(r) not in taken]
    choices = list(dict.fromkeys([fam["reading"], k["on"][0]]))
    choices += rng.sample(pool, MAX_CHOICES - len(choices))
    rng.shuffle(choices)
    return {"family": fam["phonetic"], "known": known, "choices": choices}


def get_kanji(db: Session, user: User, ch: str, lang: str) -> KanjiOut | None:
    c = content.content()
    k = c.kanji.get(ch)
    if k is None:
        return None
    met = met_kanji(db, user)
    status = word_status(db, user)
    # Known by ear, the kanji still to learn (ticked at the end of a story), until its reading card is solid.
    for item_id in db.scalars(select(EarWord.item_id).where(EarWord.user_id == user.id)):
        if status.get(item_id) == "learning":
            status[item_id] = "ear"
    items = db.execute(
        select(Item).where(Item.jp.contains(ch), Item.kind == "word").order_by(Item.freq_rank)
    ).scalars().all()
    words = [
        {"slug": i.slug, "jp": i.jp, "reading": i.reading, "meaning": pick(i.meaning_fr, i.meaning_en, lang),
         "status": status.get(i.id)}
        for i in items
    ]
    components = []
    workshop = flags_of(user).get("atelier", True)
    for comp in k["components"]:
        keyword = c.meanings[comp["c"]]
        components.append({
            "char": comp["c"], "meaning": pick(keyword["fr"], keyword["en"], lang), "original": comp.get("original"),
            "phonetic": comp["phon"], "page": next((x for x in (comp["c"], comp.get("original")) if x in c.kanji), None),
            "lesson": workshop and atelier.in_path(comp["c"]),
        })
    families = []
    member = None
    if k["phon"] in c.families:
        member = _family(c, k["phon"], "member", met, lang)
        families.append(member)
    for key in c.headed.get(ch, []):
        if key != k["phon"]:
            families.append(_family(c, key, "head", met, lang))
    guess = _guess(c, ch, k, member, met) if flags_of(user).get("kanji", True) else None
    return KanjiOut(
        char=ch, meaning=pick(k["meaning_fr"], k["meaning_en"], lang), on=k["on"], kun=k["kun"],
        strokes=k["strokes"], components=components, words=words, families=families, met=ch in met, guess=guess,
        origin=kanji_origin(ch, lang),
    )
