"""L'expédition survie (Labo flag `survival`): the survival word pack, added to the reviews like a story's
words, and the private expedition log. Design: docs/superpowers/specs/2026-12-02-kon-veillee-survie-design.md."""
from datetime import datetime

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.content.packs import PackRef, pack_by_slug
from app.models import Card, ExpeditionLog, Item, User
from app.services import events, kana, srs
from app.services.language import EN, FR, pick
from app.services.placement import _missing_items, story_word_due

PACK = "survie"
FEATURE = "survival"
LOG_LIMIT = 100


class SwitchedOff(Exception):
    """The learner switched the survival test off in the Labo: nothing is added until it is back on."""


def is_on(user: User) -> bool:
    return events.flags_of(user)[FEATURE]


def _pack():
    pack = pack_by_slug(PACK)
    if pack is None:
        raise LookupError(PACK)
    return pack


def _items(db: Session, slugs: list[str]) -> dict[str, Item]:
    return {i.slug: i for i in db.scalars(select(Item).where(Item.slug.in_(slugs)))} if slugs else {}


def _in_reviews(db: Session, user: User, item_ids: list[int]) -> set[int]:
    if not item_ids:
        return set()
    return set(
        db.scalars(
            select(Card.item_id).where(Card.user_id == user.id, Card.kind == srs.MEANING, Card.item_id.in_(item_ids))
        )
    )


def overview(db: Session, user: User, lang: str = FR) -> dict:
    pack = _pack()
    items = _items(db, pack.slugs())
    mine = _in_reviews(db, user, [i.id for i in items.values()])
    groups = {g.id: {"id": g.id, "name": g.name_en if lang == EN else g.name_fr, "jp": g.jp, "words": []}
              for g in pack.groups}
    for w in pack.words:
        item = items.get(w.ref if isinstance(w, PackRef) else w.slug)
        if item is None:  # not synced yet
            continue
        groups[w.group]["words"].append({
            "slug": item.slug,
            "jp": item.jp,
            "reading": item.reading,
            "meaning_fr": pick(item.meaning_fr, item.meaning_en, lang),
            "example_jp": item.example_jp,
            "example_fr": pick(item.example_fr, item.example_en, lang) if item.example_jp else item.example_fr,
            "in_game": w.in_game,
            "first_night": w.first_night,
            "in_reviews": item.id in mine,
        })
    words = [w for g in groups.values() for w in g["words"]]
    return {
        "on": is_on(user),
        "slug": pack.slug,
        "title": pack.title_en if lang == EN else pack.title_fr,
        "groups": [g for g in groups.values() if g["words"]],
        "total": len(words),
        "added": sum(w["in_reviews"] for w in words),
    }


def add_words(db: Session, user: User, slugs: list[str], now: datetime) -> int:
    """Meaning cards for the pack's words among `slugs` (others are ignored), spread like a story's words:
    three a day from tomorrow, after the words already waiting, in the pack's order.
    Raises SwitchedOff when the learner turned the test off."""
    if not is_on(user):
        raise SwitchedOff()
    order = {s: n for n, s in enumerate(_pack().slugs())}
    wanted = [s for s in dict.fromkeys(slugs) if s in order]
    items = sorted(_missing_items(db, user, wanted), key=lambda i: order[i.slug])
    if not items:
        return 0
    waiting = db.scalar(
        select(func.count(Card.id)).where(Card.user_id == user.id, Card.kind == srs.MEANING, Card.introduced_at > now)
    ) or 0
    for n, item in enumerate(items):
        db.add(srs.new_card(user.id, item.id, story_word_due(now, waiting + n), kind=srs.MEANING))
    events.add_event(db, user, "survival_add", now, feature=FEATURE, props={"n": len(items)})
    db.commit()
    return len(items)


def _match(db: Session, text: str, lang: str) -> dict | None:
    """The word a log entry names, by its writing or its reading; a pack word first."""
    reading = kana.normalize(text)
    katakana = "".join(chr(ord(c) + 0x60) if "ぁ" <= c <= "ゖ" else c for c in reading)
    candidates = db.scalars(
        select(Item).where(or_(Item.jp == text, Item.reading.in_({text, reading, katakana})))
    )
    found = sorted(candidates, key=lambda i: (i.kind != "pack", i.freq_rank, i.id))
    if not found:
        return None
    item = found[0]
    return {"slug": item.slug, "jp": item.jp, "reading": item.reading,
            "meaning_fr": pick(item.meaning_fr, item.meaning_en, lang)}


def _entry(db: Session, row: ExpeditionLog, lang: str) -> dict:
    return {
        "id": row.id,
        "words": [{"text": w, "match": _match(db, w, lang)} for w in row.words or []],
        "note": row.note,
        "created_at": srs.as_utc(row.created_at),
    }


def log(db: Session, user: User, lang: str = FR) -> list[dict]:
    """The learner's own entries, newest first. Nobody else's, ever."""
    rows = db.scalars(
        select(ExpeditionLog)
        .where(ExpeditionLog.user_id == user.id)
        .order_by(ExpeditionLog.created_at.desc(), ExpeditionLog.id.desc())
        .limit(LOG_LIMIT)
    )
    return [_entry(db, r, lang) for r in rows]


def add_entry(db: Session, user: User, words: list[str], note: str, now: datetime, lang: str = FR) -> dict:
    """Raises SwitchedOff when the learner turned the test off (reading and deleting stay possible)."""
    if not is_on(user):
        raise SwitchedOff()
    row = ExpeditionLog(user_id=user.id, words=words, note=note, created_at=now)
    db.add(row)
    # The event carries counts only, never the text.
    events.add_event(db, user, "expedition_log", now, feature=FEATURE, props={"words": len(words), "note": bool(note)})
    db.commit()
    return _entry(db, row, lang)


def delete_entry(db: Session, user: User, entry_id: int) -> bool:
    row = db.scalar(select(ExpeditionLog).where(ExpeditionLog.id == entry_id, ExpeditionLog.user_id == user.id))
    if row is None:
        return False
    db.delete(row)
    db.commit()
    return True
