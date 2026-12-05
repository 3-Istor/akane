"""Les quartiers du sanctuaire: the districts of the progress map and the rings of their words.

- `backend/content/quartiers.json`: the 12 districts, one per theme file of `words/` (name, resident and their line,
  the story told there, 5 to 10 curiosities each tied to a word).
- `backend/content/tiers.csv`: one row per word, its ring (`tier` 1 to 3), proposed by `tools/content/tiers.py` and
  checked by hand. A word missing from it gets the fallback ring (`fallback_tier`), so a new word never breaks the map.

Both are read at runtime (never synced to the database) and validated by the content sync.
Design: docs/superpowers/specs/2026-12-05-quartiers.md, sections 2, 5.4 and 7."""
from __future__ import annotations

import csv
import json
from functools import lru_cache
from pathlib import Path

from app.content.schema import EM_DASH, ContentError

CONTENT = Path(__file__).resolve().parents[2] / "content"
QUARTIERS_FILE = CONTENT / "quartiers.json"
TIERS_FILE = CONTENT / "tiers.csv"
TIERS = (1, 2, 3)
KEYS = {"id", "theme", "tag", "name_jp", "name_reading", "name_fr", "name_en", "resident", "line_jp", "line_fr",
        "line_en", "story", "curiosities"}
MIN_CURIOSITIES, MAX_CURIOSITIES = 5, 10
MAX_TEXT = 200


def _walk_strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from _walk_strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from _walk_strings(v)


def validate_districts(data, words: dict[str, str] | None = None, story_slugs: set[str] | None = None) -> list[dict]:
    """`words`: slug -> theme (file stem) of every word, to check the curiosities' words and the themes."""
    if not isinstance(data, dict) or not isinstance(data.get("districts"), list):
        raise ContentError("quartiers: an object with `districts`")
    errors: list[str] = []
    ids, themes = set(), set()
    for n, d in enumerate(data["districts"]):
        label = f"quartiers [{d.get('id', n) if isinstance(d, dict) else n}]"
        if not isinstance(d, dict) or set(d) != KEYS:
            errors.append(f"{label}: exactly the keys {sorted(KEYS)}")
            continue
        if d["id"] in ids:
            errors.append(f"{label}: duplicate id")
        if d["theme"] in themes:
            errors.append(f"{label}: theme {d['theme']} twice")
        ids.add(d["id"])
        themes.add(d["theme"])
        if any(EM_DASH in s for s in _walk_strings(d)):
            errors.append(f"{label}: em dash")
        if story_slugs is not None and d["story"] not in story_slugs:
            errors.append(f"{label}: unknown story {d['story']}")
        cur = d["curiosities"]
        if not isinstance(cur, list) or not MIN_CURIOSITIES <= len(cur) <= MAX_CURIOSITIES:
            errors.append(f"{label}: {MIN_CURIOSITIES} to {MAX_CURIOSITIES} curiosities")
            continue
        for i, c in enumerate(cur):
            if not isinstance(c, dict) or set(c) != {"slug", "text_fr", "text_en"}:
                errors.append(f"{label} curiosity {i}: exactly slug, text_fr, text_en")
                continue
            if words is not None and c["slug"] not in words:
                errors.append(f"{label} curiosity {i}: unknown word {c['slug']}")
            elif words is not None and words[c["slug"]] != d.get("theme"):
                # The sheet shows the curiosity's word (reading, meaning, gloss) from the district's own words.
                errors.append(f"{label} curiosity {i}: {c['slug']} is not a word of this district")
            for key in ("text_fr", "text_en"):
                if not isinstance(c[key], str) or not c[key].strip() or len(c[key]) > MAX_TEXT:
                    errors.append(f"{label} curiosity {i}: {key} of 1 to {MAX_TEXT} characters")
    if words is not None:
        missing = set(words.values()) - themes
        if missing:
            errors.append(f"quartiers: no district for {sorted(missing)}")
        unknown = themes - set(words.values())
        if unknown:
            errors.append(f"quartiers: unknown themes {sorted(unknown)}")
    if errors:
        raise ContentError("\n".join(errors))
    return data["districts"]


def parse_tiers(text: str, words: dict[str, str] | None = None) -> dict[str, int]:
    """slug -> tier. `words`: slug -> theme; a row must name an existing word in its own theme."""
    rows = list(csv.DictReader(text.splitlines()))
    errors: list[str] = []
    out: dict[str, int] = {}
    for n, r in enumerate(rows, start=2):
        slug = (r.get("slug") or "").strip()
        label = f"tiers.csv line {n} [{slug or '-'}]"
        try:
            tier = int(r.get("tier") or "")
        except ValueError:
            tier = None
        if tier not in TIERS:
            errors.append(f"{label}: tier must be 1, 2 or 3")
        if slug in out:
            errors.append(f"{label}: duplicate slug")
        if any(EM_DASH in (v or "") for v in r.values() if isinstance(v, str)):
            errors.append(f"{label}: em dash")
        if words is not None:
            if slug not in words:
                errors.append(f"{label}: unknown word")
            elif r.get("theme") and r["theme"] != words[slug]:
                errors.append(f"{label}: theme {r['theme']} but the word is in {words[slug]}")
        if tier in TIERS:
            out[slug] = tier
    if errors:
        raise ContentError("\n".join(errors))
    return out


def fallback_tier(tags: list[str] | None) -> int:
    """A word not in tiers.csv yet: ring 2 for an N5 word, else ring 3 (it lands at the end of its row)."""
    return 2 if "jlpt-n5" in (tags or []) else 3


def load(content_dir: Path = CONTENT, words: dict[str, str] | None = None, story_slugs: set[str] | None = None):
    """Validates both files (the content sync); returns (districts, tiers)."""
    content_dir = Path(content_dir)
    districts = validate_districts(json.loads((content_dir / "quartiers.json").read_text(encoding="utf-8")),
                                   words, story_slugs)
    tiers_path = content_dir / "tiers.csv"
    tiers = parse_tiers(tiers_path.read_text(encoding="utf-8"), words) if tiers_path.exists() else {}
    return districts, tiers


@lru_cache(maxsize=1)
def districts() -> tuple[dict, ...]:
    return tuple(validate_districts(json.loads(QUARTIERS_FILE.read_text(encoding="utf-8"))))


@lru_cache(maxsize=1)
def tiers() -> dict[str, int]:
    return parse_tiers(TIERS_FILE.read_text(encoding="utf-8")) if TIERS_FILE.exists() else {}
