"""Les jumeaux written by hand: backend/content/twins.json, read at runtime (not synced to the database).

A JSON array of `{words: [2 to 4 word slugs], hook_fr, hook_en}`: classic traps (今日 / 今年, 朝 / 昼 / 晩ご飯,
貸す / 借りる...) with a one-line hook telling them apart. The other groups are computed from the words
(app/services/twins.py). Validated by the content sync; design: docs/superpowers/specs/2026-12-03-jumeaux-design.md.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from app.content.schema import EM_DASH, ContentError

TWINS_FILE = Path(__file__).resolve().parents[2] / "content" / "twins.json"
MIN_WORDS = 2
MAX_WORDS = 4
MAX_HOOK = 200


def validate(data, word_slugs: set[str] | None = None) -> list[dict]:
    if not isinstance(data, list):
        raise ContentError("twins: a JSON array of groups")
    errors: list[str] = []
    seen: set[frozenset] = set()
    for n, group in enumerate(data):
        label = f"twins [{n}]"
        if not isinstance(group, dict) or set(group) != {"words", "hook_fr", "hook_en"}:
            errors.append(f"{label}: exactly `words`, `hook_fr` and `hook_en`")
            continue
        words = group["words"]
        if not isinstance(words, list) or not MIN_WORDS <= len(words) <= MAX_WORDS or len(set(words)) != len(words):
            errors.append(f"{label}: 2 to 4 different words")
            continue
        if frozenset(words) in seen:
            errors.append(f"{label}: the same group twice")
        seen.add(frozenset(words))
        if word_slugs is not None:
            for slug in words:
                if slug not in word_slugs:
                    errors.append(f"{label}: unknown word {slug}")
        for key in ("hook_fr", "hook_en"):
            text = group[key]
            if not isinstance(text, str) or not text.strip() or len(text) > MAX_HOOK:
                errors.append(f"{label}: {key} of 1 to {MAX_HOOK} characters")
            elif EM_DASH in text:
                errors.append(f"{label}: em dash in {key}")
    if errors:
        raise ContentError("\n".join(errors))
    return data


def load(path: Path = TWINS_FILE, word_slugs: set[str] | None = None) -> list[dict]:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ContentError(f"twins: cannot read {path}: {e}") from e
    return validate(data, word_slugs)


@lru_cache(maxsize=1)
def curated() -> list[dict]:
    return load()
