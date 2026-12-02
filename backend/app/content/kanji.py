"""Les kanji: backend/content/kanji/, read at runtime (not synced to the database).

- kanji.json, built by tools/kanji/build_kanji.py (never edited by hand): for every kanji of Akane's words, its on and
  kun readings and meanings (KANJIDIC2, EDRDG, CC BY-SA 4.0), its strokes in order as SVG paths in a 109 x 109 box,
  its top-level components and its phonetic element (KanjiVG, CC BY-SA 3.0); and the sound families
  (`families`: the jōyō kanji sharing a phonetic element, with the reading most of them share).
- meanings.json, written by hand for Akane: a short French and English keyword for every component.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from app.content.schema import EM_DASH, ContentError

KANJI_DIR = Path(__file__).resolve().parents[2] / "content" / "kanji"
DATA_FILE = KANJI_DIR / "kanji.json"
MEANINGS_FILE = KANJI_DIR / "meanings.json"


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


def validate(data: dict, meanings: dict) -> KanjiContent:
    errors: list[str] = []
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
        if fam.get("same", 0) < 2:
            errors.append(f"kanji family [{key}]: fewer than two members read alike")
    for c, m in meanings.items():
        if not m.get("fr") or not m.get("en"):
            errors.append(f"kanji meanings [{c}]: a keyword in French and English")
        if EM_DASH in m.get("fr", "") + m.get("en", ""):
            errors.append(f"kanji meanings [{c}]: em dash")
    if errors:
        raise ContentError("\n".join(errors))
    return KanjiContent(kanji, families, meanings)


def load(data_file: Path = DATA_FILE, meanings_file: Path = MEANINGS_FILE) -> KanjiContent:
    try:
        data = json.loads(Path(data_file).read_text(encoding="utf-8"))
        meanings = json.loads(Path(meanings_file).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ContentError(f"kanji: cannot read {data_file} or {meanings_file}: {e}") from e
    return validate(data, meanings)


@lru_cache(maxsize=1)
def content() -> KanjiContent:
    return load()
