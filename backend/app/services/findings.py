"""Le carnet de Kon: the findings of a night plan, checked and counted by the server.

The night agent names a code of Mon bilan (a tag of some of the learner's words, or a weak family) and writes one
short sentence of tone. Here every item must carry that flag in Mon bilan right now, else the plan is refused with a
message the agent can act on; the numbers the learner sees (lapses, lookups, wrong readings, times...) are computed
here from the tables and kept with the plan, never taken from the agent's text. A claim carries no digit, and any
Japanese in it must be one of the finding's own words. Design: docs/superpowers/specs/2026-12-05-carnet-de-kon-design.md."""
import re
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Item, User
from app.schemas.night import FAMILY_CODE, FindingIn
from app.services import bilan
from app.services.language import FR

# Japanese in a claim: kana, kanji and the prolonged sound mark. What may stay once the finding's words are removed:
# punctuation and the particles that join two words (何曜日と何時).
_JAPANESE = re.compile(r"[぀-ヿ㐀-䶿一-鿿々〆ー]")
_JOINERS = re.compile(r"[「」『』・、。，．\sとや]")
# The traces of "sound known, kanji not yet" (bilan._tag), shown as its evidence.
SOUND_TRACES = ("by_ear", "reading_looked", "reading_card", "reading_wrong", "writing", "looked_while_known")
MAX_PARTNERS = 3
MAX_CANDIDATES = 8


class FindingRejected(ValueError):
    """A finding names an item without its flag, an unknown or healthy family, or Japanese not of its words."""


def _base(item: Item) -> dict:
    return {"id": item.id, "slug": item.slug, "jp": item.jp, "reading": item.reading}


def _cards(row: dict) -> list[dict]:
    return [c for c in (row.get("meaning"), row.get("reading_card")) if c]


def _evidence(code: str, row: dict, partners: dict[str, Item]) -> dict:
    """The numbers of one flagged word, as Mon bilan counts them."""
    if code == "leech":
        cards = _cards(row)
        return {"lapses": sum(c["lapses"] for c in cards), "again": sum(c["again"] for c in cards)}
    if code == "confused":
        others = [partners[s] for s in row.get("confused_with", []) if s in partners][:MAX_PARTNERS]
        return {"wrong": row.get("wrong", 0), "with": [_base(o) for o in others]}
    if code == "looked_up":
        return {"n": (row.get("lookups") or {}).get("story_recent", 0)}
    if code == "sound_not_kanji":
        return {"traces": [{"code": r["code"], **({"n": r["n"]} if "n" in r else {})}
                           for r in row.get("reasons", []) if r.get("code") in SOUND_TRACES][:3]}
    if code == "slow":
        reason = next((r for r in row.get("reasons", []) if r.get("code") == "slow"), {})
        return {"kind": reason.get("kind"), "ms": round(reason["ms"]) if reason.get("ms") else None,
                "usual": reason.get("usual")}
    if code == "golden":
        return {"n": row.get("golden", 0)}
    return {}


def _japanese_left(text: str, words: set[str]) -> str:
    for word in sorted((w for w in words if w), key=len, reverse=True):
        text = text.replace(word, " ")
    return "".join(_JAPANESE.findall(_JOINERS.sub(" ", text)))


def check(db: Session, user: User, findings: list[FindingIn], now: datetime) -> list[dict]:
    """The findings as stored with the plan: each with its items and their numbers. Raises FindingRejected."""
    if not findings:
        return []
    core = bilan._core(db, user, now, FR)
    rows, ids = core["rows"], core["ids"]
    by_id = {ids[r["slug"]]: r for r in rows if r["slug"] in ids}
    wanted = {i for f in findings for i in f.item_ids}
    partner_slugs = {s for i in wanted if i in by_id for s in by_id[i].get("confused_with", [])}
    families = {f["id"]: f for f in core["families"]}
    for f in findings:
        if f.code == FAMILY_CODE and f.family in families:
            partner_slugs |= {w["slug"] for w in families[f.family]["worst"]}
    items = {i.id: i for i in db.scalars(select(Item).where(Item.id.in_(wanted)))} if wanted else {}
    partners = {i.slug: i for i in db.scalars(select(Item).where(Item.slug.in_(partner_slugs)))} \
        if partner_slugs else {}
    out = []
    for n, f in enumerate(findings, start=1):
        unknown = [i for i in f.item_ids if i not in items]
        if unknown:
            raise FindingRejected(f"finding {n} ({f.code}): unknown item ids {unknown}")
        stored = {"code": f.code, "family": f.family, "claim_fr": f.claim_fr, "claim_en": f.claim_en,
                  "items": [], "family_evidence": None}
        if f.code == FAMILY_CODE:
            fam = families.get(f.family)
            if fam is None or fam["status"] != "weak":
                weak = [x["id"] for x in core["families"] if x["status"] == "weak"]
                raise FindingRejected(f"finding {n} (weak_family): {f.family!r} is not a weak family in Mon bilan; "
                                      f"weak families now: {weak or 'none'}")
            outside = [i for i in f.item_ids
                       if i not in by_id or f.family not in (by_id[i].get("family"), by_id[i].get("theme"))]
            if outside:
                raise FindingRejected(f"finding {n} (weak_family): items {outside} are not words of {f.family!r}")
            stored["family_evidence"] = {
                "family": fam["id"], "kind": fam["kind"], "words": fam["words"], "solid": fam["solid"],
                "reviews": fam["reviews"], "again": fam["again"], "again_rate": fam["again_rate"],
                "lookups": fam["lookups"],
            }
            chosen = [items[i] for i in f.item_ids] or [partners[w["slug"]] for w in fam["worst"]
                                                         if w["slug"] in partners][:MAX_PARTNERS]
            stored["items"] = [_base(i) for i in chosen]
        else:
            bad = [i for i in f.item_ids if i not in by_id or f.code not in by_id[i]["tags"]]
            if bad:
                flagged = [ids[r["slug"]] for r in rows if f.code in r["tags"] and r["slug"] in ids][:MAX_CANDIDATES]
                raise FindingRejected(
                    f"finding {n} ({f.code}): items {bad} do not carry the flag {f.code} in Mon bilan; "
                    f"items that do now: {flagged or 'none'}")
            stored["items"] = [{**_base(items[i]), **_evidence(f.code, by_id[i], partners)} for i in f.item_ids]
        words = set()
        for it in stored["items"]:
            words |= {it["jp"], it["reading"]} | {w for o in it.get("with", []) for w in (o["jp"], o["reading"])}
        for field in ("claim_fr", "claim_en"):
            left = _japanese_left(getattr(f, field), words)
            if left:
                raise FindingRejected(f"finding {n} ({f.code}): {field} cites Japanese that is not one of its "
                                      f"words: {left[:20]}")
        out.append(stored)
    return out
