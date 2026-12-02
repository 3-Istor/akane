"""Les kanji: backend/content/kanji/, read at runtime (not synced to the database).

- kanji.json, built by tools/kanji/build_kanji.py (never edited by hand): for every kanji of Akane's words, its on and
  kun readings and meanings (KANJIDIC2, EDRDG, CC BY-SA 4.0), its strokes in order as SVG paths in a 109 x 109 box,
  its top-level components and its phonetic element (KanjiVG, CC BY-SA 3.0); and the sound families
  (`families`: the jōyō kanji sharing a phonetic element, with the reading most of them share).
- meanings.json, written by hand for Akane: a short French and English keyword for every component.
- keywords.json, written by hand for Akane: a short French and English keyword that replaces the KANJIDIC2 meaning
  where it reads oddly (晴 "éclaircir" becomes "beau temps"), for a kanji of Akane or a member of a family. The edited
  meanings are a derivative of KANJIDIC2, under the same licence (CC BY-SA 4.0). Applied when the content loads, so
  kanji.json keeps the KANJIDIC2 meanings as built.
"""
from __future__ import annotations

import json
import unicodedata
from functools import lru_cache
from pathlib import Path

from app.content.schema import EM_DASH, ContentError

KANJI_DIR = Path(__file__).resolve().parents[2] / "content" / "kanji"
DATA_FILE = KANJI_DIR / "kanji.json"
MEANINGS_FILE = KANJI_DIR / "meanings.json"
KEYWORDS_FILE = KANJI_DIR / "keywords.json"


def plain(kana: str) -> str:
    """The reading without its dakuten and handakuten: ボウ -> ホウ, ジ -> シ."""
    return unicodedata.normalize("NFC", "".join(
        ch for ch in unicodedata.normalize("NFD", kana) if ch not in ("\u3099", "\u309a")
    ))


def match(on: list[str], reading: str) -> str:
    """How a kanji reads in a family: by its main on reading (the first KANJIDIC2 lists), 'same' as the family,
    'near' (a dakuten apart) or 'other'. 聞 (ブン, モン) is 'other' in the family of 門 (モン)."""
    if not on:
        return "other"
    if on[0] == reading:
        return "same"
    if plain(on[0]) == plain(reading):
        return "near"
    return "other"


def apply_keywords(data: dict, keywords: dict) -> list[str]:
    """Put the hand-written keywords in place of the KANJIDIC2 meanings; the characters found nowhere."""
    found = set()
    entries = list(data.get("kanji", {}).items())
    entries += [(m["c"], m) for fam in data.get("families", {}).values() for m in fam["members"]]
    for c, entry in entries:
        if c in keywords:
            entry["meaning_fr"], entry["meaning_en"] = keywords[c].get("fr"), keywords[c].get("en")
            found.add(c)
    return [c for c in keywords if c not in found]


class KanjiContent:
    def __init__(self, kanji: dict, families: dict, meanings: dict):
        self.kanji = kanji
        self.families = families
        self.meanings = meanings
        # Families a kanji heads (its own character is the phonetic element).
        self.headed: dict[str, list[str]] = {}
        for key, fam in families.items():
            self.headed.setdefault(fam["head"], []).append(key)
        self.order = {c: n for n, c in enumerate(kanji)}


def validate(data: dict, meanings: dict, keywords: dict | None = None) -> KanjiContent:
    errors: list[str] = []
    for c, kw in (keywords or {}).items():
        if not kw.get("fr") or not kw.get("en"):
            errors.append(f"kanji keywords [{c}]: a keyword in French and English")
        if EM_DASH in (kw.get("fr") or "") + (kw.get("en") or ""):
            errors.append(f"kanji keywords [{c}]: em dash")
    for c in apply_keywords(data, keywords or {}):
        errors.append(f"kanji keywords [{c}]: neither a kanji of Akane nor a family member")
    kanji = data.get("kanji")
    families = data.get("families")
    if not isinstance(kanji, dict) or not isinstance(families, dict):
        raise ContentError("kanji: kanji.json needs `kanji` and `families` objects")
    for c, k in kanji.items():
        if len(c) != 1:
            errors.append(f"kanji [{c}]: one character per entry")
        if not k.get("strokes"):
            errors.append(f"kanji [{c}]: no strokes")
        if not k.get("meaning_fr") or not k.get("meaning_en"):
            errors.append(f"kanji [{c}]: a meaning in French and English")
        for comp in k.get("components", []):
            if comp["c"] not in meanings:
                errors.append(f"kanji [{c}]: component {comp['c']} has no keyword in meanings.json")
    for key, fam in families.items():
        if fam["reading"] not in [r for m in fam["members"] for r in m["on"]]:
            errors.append(f"kanji family [{key}]: its reading is nobody's")
        counts = [match(m["on"], fam["reading"]) for m in fam["members"]]
        if "same" not in counts or counts.count("same") + counts.count("near") < 2:
            errors.append(f"kanji family [{key}]: fewer than two members read alike")
    for c, m in meanings.items():
        if not m.get("fr") or not m.get("en"):
            errors.append(f"kanji meanings [{c}]: a keyword in French and English")
        if EM_DASH in m.get("fr", "") + m.get("en", ""):
            errors.append(f"kanji meanings [{c}]: em dash")
    if errors:
        raise ContentError("\n".join(errors))
    return KanjiContent(kanji, families, meanings)


def load(
    data_file: Path = DATA_FILE, meanings_file: Path = MEANINGS_FILE, keywords_file: Path = KEYWORDS_FILE
) -> KanjiContent:
    try:
        data = json.loads(Path(data_file).read_text(encoding="utf-8"))
        meanings = json.loads(Path(meanings_file).read_text(encoding="utf-8"))
        keywords = json.loads(Path(keywords_file).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ContentError(f"kanji: cannot read {data_file}, {meanings_file} or {keywords_file}: {e}") from e
    return validate(data, meanings, keywords)


@lru_cache(maxsize=1)
def content() -> KanjiContent:
    return load()
