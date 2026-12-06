"""Les nouveautés: what changes in Akane, version by version (#/nouveautes).
backend/content/news.json, written by hand, read at runtime (not synced to the database) and checked by the content
sync, so a broken file stops the release. Design: docs/superpowers/specs/2026-12-06-nouveautes-design.md.

{entries: [{id, date, version, kind, title_fr/en, text_fr/en, link?, labo?, action?}]}, newest first.

- `date` an ISO day, `version` a semver "X.Y.Z" (the release the entry ships with); both never increase down the list.
- `kind`: nouveau, a_tester, correction, japon.
- `link`: an app route to try it ("#/atelier"); the frontend's test checks every link against its router.
- `labo`: a Labo switch (schemas.events.FLAGS) the screen offers to turn on or off.
- `action`: one of ACTIONS, an offer the app draws only when the account allows it (lib/news.js).
"""
from __future__ import annotations

import json
import re
from datetime import date as Date
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, ValidationError, field_validator

from app.content.schema import ContentError, _errors_of, _Strict
from app.schemas.events import FLAGS

NEWS_FILE = Path(__file__).resolve().parents[2] / "content" / "news.json"
ID_RE = re.compile(r"^[a-z0-9-]+$")
SEMVER_RE = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")
# A hash route of the app, with an optional query: "#/atelier", "#/ecrire/dictee?kanji=水".
LINK_RE = re.compile(r"^#/[a-z0-9/_-]*(\?[^\s#]*)?$")
# Offers an entry may carry; each one is drawn by the app's registry (frontend/src/lib/news.js) only when the account
# allows it. level_offer: "Indique ton vrai niveau" (the beginners' path, GET /api/me `level_offer`).
ACTIONS = ("level_offer",)
KINDS = ("nouveau", "a_tester", "correction", "japon")


def semver(value: str) -> tuple[int, int, int]:
    m = SEMVER_RE.fullmatch(value)
    if not m:
        raise ValueError(f"version {value!r} is not X.Y.Z")
    return int(m[1]), int(m[2]), int(m[3])


class NewsEntry(_Strict):
    id: str = Field(min_length=1, max_length=40)
    date: Date
    version: str
    kind: Literal["nouveau", "a_tester", "correction", "japon"]
    title_fr: str = Field(min_length=1, max_length=70)
    title_en: str = Field(min_length=1, max_length=70)
    text_fr: str = Field(min_length=20, max_length=420)
    text_en: str = Field(min_length=20, max_length=420)
    link: str | None = None
    labo: str | None = None
    action: str | None = None

    @field_validator("id")
    @classmethod
    def _id(cls, v: str) -> str:
        if not ID_RE.fullmatch(v):
            raise ValueError("id must match ^[a-z0-9-]+$")
        return v

    @field_validator("date", mode="before")
    @classmethod
    def _iso_day(cls, v):
        if not isinstance(v, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
            raise ValueError("date must be an ISO day YYYY-MM-DD")
        return v

    @field_validator("version")
    @classmethod
    def _version(cls, v: str) -> str:
        semver(v)
        return v

    @field_validator("link")
    @classmethod
    def _link(cls, v):
        if v is not None and not LINK_RE.fullmatch(v):
            raise ValueError(f"link {v!r} is not an app route such as #/atelier")
        return v

    @field_validator("labo")
    @classmethod
    def _labo(cls, v):
        if v is not None and v not in FLAGS:
            raise ValueError(f"labo {v!r} is not a Labo switch")
        return v

    @field_validator("action")
    @classmethod
    def _action(cls, v):
        if v is not None and v not in ACTIONS:
            raise ValueError(f"action {v!r} is not one of {list(ACTIONS)}")
        return v


class NewsContent(_Strict):
    entries: list[NewsEntry] = Field(min_length=1)

    @property
    def ids(self) -> list[str]:
        return [e.id for e in self.entries]


def validate(data: dict) -> NewsContent:
    data = {k: v for k, v in (data or {}).items() if k != "_doc"}
    try:
        content = NewsContent.model_validate(data)
    except ValidationError as e:
        raise ContentError(f"news: {_errors_of(e)}") from e
    errors: list[str] = []
    seen: set[str] = set()
    for i, x in enumerate(content.entries):
        where = f"news [{x.id}]"
        if x.id in seen:
            errors.append(f"{where}: duplicate id")
        seen.add(x.id)
        if i:
            prev = content.entries[i - 1]
            if x.date > prev.date:
                errors.append(f"{where}: dated after {prev.id}, which comes first (newest first)")
            if semver(x.version) > semver(prev.version):
                errors.append(f"{where}: version {x.version} after {prev.version} (newest first)")
    if errors:
        raise ContentError("\n".join(errors))
    return content


def load(path: Path = NEWS_FILE) -> NewsContent:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ContentError(f"news: cannot read {path}: {e}") from e
    return validate(data)


@lru_cache(maxsize=1)
def content() -> NewsContent:
    return load()
