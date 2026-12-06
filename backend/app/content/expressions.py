"""Écrire, le parcours: everyday set phrases and common onomatopoeia to write by hand.
backend/content/writing/expressions.json, written for Akane, read at runtime (not synced to the database) and checked
by the content sync, so a broken file stops the release. The order of the file is the order of the path.

{expressions: [{id, kind: "phrase" | "mimetic", tokens: [{t, r?}], meaning_fr/en, note_fr/en,
                example: {tokens: [{t, r?}], fr, en}}]}

A token's `r` (its reading in kana) is required once `t` holds a kanji, and only then. The expression has at most
MAX_WRITTEN characters to write. Design: docs/superpowers/specs/2026-12-06-ecrire-parcours-design.md.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, ValidationError, field_validator, model_validator

from app.content.schema import ContentError, _check_reading, _errors_of, _is_kana, _Strict

EXPRESSIONS_FILE = Path(__file__).resolve().parents[2] / "content" / "writing" / "expressions.json"
PUNCT = set("。、？！?!.,…「」・")
MAX_WRITTEN = 12
ID_RE = re.compile(r"^[a-z0-9-]+$")


def is_kanji(ch: str) -> bool:
    return "一" <= ch <= "鿿" or "㐀" <= ch <= "䶿" or ch == "々"


def writable(ch: str) -> bool:
    return _is_kana(ch) or is_kanji(ch)


class Token(_Strict):
    t: str = Field(min_length=1, max_length=20)
    r: str | None = None

    @field_validator("t")
    @classmethod
    def _text(cls, v: str) -> str:
        if not all(writable(c) or c in PUNCT for c in v):
            raise ValueError(f"token {v!r}: only kana, kanji and Japanese punctuation, no space")
        return v

    @field_validator("r")
    @classmethod
    def _reading(cls, v):
        return None if v is None else _check_reading(v)

    @model_validator(mode="after")
    def _reading_iff_kanji(self):
        has_kanji = any(is_kanji(c) for c in self.t)
        if has_kanji and self.r is None:
            raise ValueError(f"token {self.t!r} needs its reading r")
        if not has_kanji and self.r is not None:
            raise ValueError(f"token {self.t!r} has no kanji: no reading r")
        return self


class Example(_Strict):
    tokens: list[Token] = Field(min_length=1)
    fr: str = Field(min_length=1, max_length=160)
    en: str = Field(min_length=1, max_length=160)


class Expression(_Strict):
    id: str = Field(min_length=1, max_length=40)
    kind: Literal["phrase", "mimetic"]
    tokens: list[Token] = Field(min_length=1)
    meaning_fr: str = Field(min_length=1, max_length=60)
    meaning_en: str = Field(min_length=1, max_length=60)
    note_fr: str = Field(min_length=1, max_length=200)
    note_en: str = Field(min_length=1, max_length=200)
    example: Example

    @field_validator("id")
    @classmethod
    def _id(cls, v: str) -> str:
        if not ID_RE.fullmatch(v):
            raise ValueError("id must match ^[a-z0-9-]+$")
        return v

    @property
    def text(self) -> str:
        return "".join(t.t for t in self.tokens)

    @property
    def reading(self) -> str:
        return "".join(t.r or t.t for t in self.tokens)

    @property
    def kanji(self) -> list[str]:
        return [c for c in self.text if is_kanji(c)]


class ExpressionsContent(_Strict):
    expressions: list[Expression] = Field(min_length=1)

    def by_id(self, key: str) -> Expression | None:
        return next((e for e in self.expressions if e.id == key), None)


def validate(data: dict) -> ExpressionsContent:
    data = {k: v for k, v in (data or {}).items() if k != "_doc"}
    try:
        content = ExpressionsContent.model_validate(data)
    except ValidationError as e:
        raise ContentError(f"expressions: {_errors_of(e)}") from e
    errors: list[str] = []
    seen: set[str] = set()
    texts: set[str] = set()
    for x in content.expressions:
        where = f"expressions [{x.id}]"
        if x.id in seen:
            errors.append(f"{where}: duplicate id")
        seen.add(x.id)
        if x.text in texts:
            errors.append(f"{where}: the same text as another expression")
        texts.add(x.text)
        n = sum(1 for c in x.text if writable(c))
        if not 0 < n <= MAX_WRITTEN:
            errors.append(f"{where}: 1 to {MAX_WRITTEN} characters to write, not {n}")
        if any(c in PUNCT for c in x.text):
            errors.append(f"{where}: no punctuation in the expression itself")
        if not any(writable(c) for t in x.example.tokens for c in t.t):
            errors.append(f"{where}: the example has no word")
    if errors:
        raise ContentError("\n".join(errors))
    return content


def load(path: Path = EXPRESSIONS_FILE) -> ExpressionsContent:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ContentError(f"expressions: cannot read {path}: {e}") from e
    return validate(data)


@lru_cache(maxsize=1)
def content() -> ExpressionsContent:
    return load()
