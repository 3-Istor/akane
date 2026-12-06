"""Pourquoi ce kanji, pourquoi ce mot: backend/content/kanji/origins.json, read at runtime (not synced to the database).

Short French and English explanations of how a kanji was formed (pictogram, ideogram, compound ideogram 会意,
phono-semantic compound 形声 with the part that gives the sound and the part that gives the meaning, phonetic loan
仮借) and of why a word is made of its kanji (先生, "born before"). Written by hand from the raw etymologies of the
English Wiktionary (CC BY-SA 4.0) that tools/kanji/origins.py fetches through kaikki.org; each entry keeps the page it
comes from (`src`), and the app shows the credit. A real origin is history, never a mnemonic: when the source calls the
traditional explanation disputed or wrong, the text says so. No entry where the source has nothing reliable.

    {"source": {...},
     "kanji": {"先": {"type": "compound", "parts": [{"c": "止", "role": "meaning", "fr": "pied", "en": "foot"}, ...],
                      "fr": "...", "en": "...", "variant": "晝"?, "src": "https://en.wiktionary.org/wiki/..."}},
     "words": {"sensei": {"literal_fr": "né avant"?, "literal_en": "born before"?, "fr": "...", "en": "...",
                          "src": "https://en.wiktionary.org/wiki/..."}}}

Validated by the content sync: every kanji in kanji.json, every word a word of Akane.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from app.content.schema import EM_DASH, ContentError

ORIGINS_FILE = Path(__file__).resolve().parents[2] / "content" / "kanji" / "origins.json"
TYPES = ("pictogram", "ideogram", "compound", "phono_semantic", "loan")
ROLES = ("meaning", "sound", "form")
SRC_PREFIX = "https://en.wiktionary.org/wiki/"
MAX_TEXT = 420
MAX_LITERAL = 80
MAX_PART = 40
KANJI_KEYS = {"type", "parts", "fr", "en", "variant", "src"}
WORD_KEYS = {"literal_fr", "literal_en", "fr", "en", "src"}


@dataclass(frozen=True)
class Origins:
    kanji: dict
    words: dict


def _text(errors: list[str], label: str, entry: dict, key: str, limit: int, required: bool = True) -> None:
    v = entry.get(key)
    if v is None and not required:
        return
    if not isinstance(v, str) or not v.strip():
        errors.append(f"{label}: `{key}` a non-empty text")
    elif len(v) > limit:
        errors.append(f"{label}: `{key}` longer than {limit} characters")
    elif EM_DASH in v:
        errors.append(f"{label}: em dash in `{key}`")


def _src(errors: list[str], label: str, entry: dict) -> None:
    src = entry.get("src")
    if not isinstance(src, str) or not src.startswith(SRC_PREFIX):
        errors.append(f"{label}: `src` a page of {SRC_PREFIX}")


def validate(data, kanji_chars: set[str] | None = None, word_slugs: set[str] | None = None) -> Origins:
    if not isinstance(data, dict) or not isinstance(data.get("kanji"), dict) or not isinstance(data.get("words"), dict):
        raise ContentError("origins: an object with `kanji` and `words`")
    errors: list[str] = []
    for ch, e in data["kanji"].items():
        label = f"origins kanji [{ch}]"
        if not isinstance(e, dict):
            errors.append(f"{label}: an object")
            continue
        if extra := set(e) - KANJI_KEYS:
            errors.append(f"{label}: unknown keys {sorted(extra)}")
        if kanji_chars is not None and ch not in kanji_chars:
            errors.append(f"{label}: not a kanji of Akane's words")
        if e.get("type") not in TYPES:
            errors.append(f"{label}: `type` one of {TYPES}")
        _text(errors, label, e, "fr", MAX_TEXT)
        _text(errors, label, e, "en", MAX_TEXT)
        _src(errors, label, e)
        variant = e.get("variant")
        if variant is not None and (not isinstance(variant, str) or len(variant) != 1 or variant == ch):
            errors.append(f"{label}: `variant` another single character")
        parts = e.get("parts", [])
        if not isinstance(parts, list):
            errors.append(f"{label}: `parts` a list")
            continue
        for n, p in enumerate(parts):
            plabel = f"{label} part {n}"
            if not isinstance(p, dict) or set(p) != {"c", "role", "fr", "en"}:
                errors.append(f"{plabel}: exactly `c`, `role`, `fr` and `en`")
                continue
            if not isinstance(p["c"], str) or not 1 <= len(p["c"]) <= 2:
                errors.append(f"{plabel}: `c` one character")
            if p["role"] not in ROLES:
                errors.append(f"{plabel}: `role` one of {ROLES}")
            _text(errors, plabel, p, "fr", MAX_PART)
            _text(errors, plabel, p, "en", MAX_PART)
    for slug, e in data["words"].items():
        label = f"origins word [{slug}]"
        if not isinstance(e, dict):
            errors.append(f"{label}: an object")
            continue
        if extra := set(e) - WORD_KEYS:
            errors.append(f"{label}: unknown keys {sorted(extra)}")
        if word_slugs is not None and slug not in word_slugs:
            errors.append(f"{label}: not a word of Akane")
        _text(errors, label, e, "fr", MAX_TEXT)
        _text(errors, label, e, "en", MAX_TEXT)
        if ("literal_fr" in e) != ("literal_en" in e):
            errors.append(f"{label}: `literal_fr` and `literal_en` together")
        _text(errors, label, e, "literal_fr", MAX_LITERAL, required=False)
        _text(errors, label, e, "literal_en", MAX_LITERAL, required=False)
        _src(errors, label, e)
    if errors:
        raise ContentError("\n".join(errors))
    return Origins(kanji=data["kanji"], words=data["words"])


def load(path: Path = ORIGINS_FILE, kanji_chars: set[str] | None = None, word_slugs: set[str] | None = None) -> Origins:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ContentError(f"origins: cannot read {path}: {e}") from e
    return validate(data, kanji_chars, word_slugs)


@lru_cache(maxsize=1)
def content() -> Origins:
    return load()
