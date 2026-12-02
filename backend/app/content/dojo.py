"""The ear dojo's minimal pairs: backend/content/dojo/pairs.json, read at runtime (not synced to the database).

{contrasts: [id...], words: [{slug, jp, reading, meaning_fr, meaning_en, accent?, audio_slug?}],
 pairs: [{id, contrast, words: [slug, slug(, slug)]}]}

`accent` is the pitch accent as a dictionary number (0 flat, n: the pitch falls after mora n); the voice tool
uses it to say the word with that accent. `audio_slug` names a word of words/*.json read the same way, whose
single-voice audio (/audio/words/<slug>.m4a) the Labo demo may play.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, ValidationError, field_validator, model_validator

from app.content.schema import ContentError, _check_reading, _check_slug, _errors_of, _Strict

DOJO_FILE = Path(__file__).resolve().parents[2] / "content" / "dojo" / "pairs.json"

Contrast = Literal["long_vowel", "geminate", "moraic_n", "tsu_su", "ra_da", "voicing", "yoon", "pitch"]
CONTRASTS: tuple[str, ...] = Contrast.__args__
SMALL = set("ゃゅょぁぃぅぇぉャュョァィゥェォ")


def morae(reading: str) -> list[str]:
    """Split kana into morae: a small ゃ/ゅ/ょ (or small vowel) joins the kana before it; っ, ん and ー count."""
    out: list[str] = []
    for c in reading:
        if c in SMALL and out:
            out[-1] += c
        else:
            out.append(c)
    return out


class DojoWord(_Strict):
    slug: str
    jp: str
    reading: str
    meaning_fr: str
    meaning_en: str
    accent: int | None = Field(default=None, ge=0)
    audio_slug: str | None = None

    _slug = field_validator("slug")(_check_slug)
    _reading = field_validator("reading")(_check_reading)

    @model_validator(mode="after")
    def _accent_fits(self):
        if self.accent is not None and self.accent > len(morae(self.reading)):
            raise ValueError(f"accent {self.accent} is past the last mora of {self.reading}")
        return self


class DojoPair(_Strict):
    id: str
    contrast: Contrast
    words: list[str] = Field(min_length=2, max_length=3)

    _id = field_validator("id")(_check_slug)


class DojoContent(_Strict):
    contrasts: list[Contrast]
    words: list[DojoWord]
    pairs: list[DojoPair]


def validate(data: dict) -> DojoContent:
    try:
        content = DojoContent.model_validate(data)
    except ValidationError as e:
        raise ContentError(f"dojo: {_errors_of(e)}") from e
    errors: list[str] = []
    words = {}
    for w in content.words:
        if w.slug in words:
            errors.append(f"dojo [{w.slug}]: duplicate word slug")
        words[w.slug] = w
    if sorted(content.contrasts) != sorted(CONTRASTS):
        errors.append("dojo: contrasts must list every contrast once")
    used: set[str] = set()
    seen_pairs: set[str] = set()
    for p in content.pairs:
        if p.id in seen_pairs:
            errors.append(f"dojo [{p.id}]: duplicate pair id")
        seen_pairs.add(p.id)
        if len(set(p.words)) != len(p.words):
            errors.append(f"dojo [{p.id}]: a word appears twice")
        for s in p.words:
            if s not in words:
                errors.append(f"dojo [{p.id}]: unknown word {s!r}")
        used.update(p.words)
        ws = [words[s] for s in p.words if s in words]
        if p.contrast == "pitch":
            if len({w.reading for w in ws}) != 1 or any(w.accent is None for w in ws):
                errors.append(f"dojo [{p.id}]: a pitch pair has one reading and an accent on every word")
            elif len({w.accent if w.accent else len(morae(w.reading)) for w in ws}) != len(ws):
                # In isolation a flat word and one falling after its last mora sound the same.
                errors.append(f"dojo [{p.id}]: these accents sound the same on a word said alone")
        elif len({w.reading for w in ws}) != len(ws):
            errors.append(f"dojo [{p.id}]: words of a pair are read differently")
    for s in words:
        if s not in used:
            errors.append(f"dojo [{s}]: word in no pair")
    if errors:
        raise ContentError("\n".join(errors))
    return content


def load(path: Path = DOJO_FILE) -> DojoContent:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ContentError(f"dojo: cannot read {path}: {e}") from e
    return validate(data)


@lru_cache(maxsize=1)
def content() -> DojoContent:
    return load()
