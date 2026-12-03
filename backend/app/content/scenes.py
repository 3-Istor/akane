"""Parler pour de vrai: everyday scenes to say things in Japanese. backend/content/scenes/scenes.json, read at
runtime (not synced to the database) and checked by the content sync, so a broken file stops the release.

{scenes: [{slug, icon, jp, title_fr/en, place_fr/en, role_fr/en, tip_fr/en, stories: [story slug],
  tasks: [{id, prompt_fr/en, cue?: {segments: [{t, r?}], fr, en}, answers: [[token]], distractors: [token, token],
           words: [word slug], note_fr?/note_en?}]}]}

A token is {t, r?, alt?}: `t` the writing, `r` its reading in kana (required once `t` is not only kana),
`alt` other writings of the same token. The first answer is the model: its tokens are the word tiles, with the
two distractors. Design: docs/superpowers/specs/2026-12-03-parler-design.md.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from pydantic import Field, ValidationError, field_validator, model_validator

from app.content.schema import ContentError, _check_reading, _check_slug, _errors_of, _is_kana, _Strict

SCENES_FILE = Path(__file__).resolve().parents[2] / "content" / "scenes" / "scenes.json"
PUNCT = set("。、？！?!.,…「」・ 　")
MIN_SCENES, MAX_SCENES = 8, 12


def is_punct(text: str) -> bool:
    return bool(text) and all(c in PUNCT for c in text)


def _kana_only(text: str) -> bool:
    return all(_is_kana(c) for c in text)


class Token(_Strict):
    t: str = Field(min_length=1, max_length=30)
    r: str | None = None
    alt: list[str] | None = None

    @field_validator("r")
    @classmethod
    def _reading(cls, v):
        return None if v is None else _check_reading(v)

    @model_validator(mode="after")
    def _needs_reading(self):
        if self.r is None and not is_punct(self.t) and not _kana_only(self.t):
            raise ValueError(f"token {self.t!r} needs its reading r")
        return self


class Cue(_Strict):
    segments: list[Token] = Field(min_length=1)
    fr: str = Field(min_length=1)
    en: str = Field(min_length=1)


class Task(_Strict):
    id: str
    prompt_fr: str = Field(min_length=1, max_length=120)
    prompt_en: str = Field(min_length=1, max_length=120)
    cue: Cue | None = None
    answers: list[list[Token]] = Field(min_length=2, max_length=4)
    distractors: list[Token] = Field(min_length=2, max_length=2)
    words: list[str] = Field(default_factory=list)
    note_fr: str | None = Field(default=None, max_length=160)
    note_en: str | None = Field(default=None, max_length=160)

    _id = field_validator("id")(_check_slug)

    def tiles(self) -> list[Token]:
        return [tok for tok in self.answers[0] if not is_punct(tok.t)]


class Scene(_Strict):
    slug: str
    icon: str = Field(min_length=1, max_length=1)
    jp: str = Field(min_length=1)
    title_fr: str = Field(min_length=1, max_length=40)
    title_en: str = Field(min_length=1, max_length=40)
    place_fr: str = Field(min_length=1, max_length=200)
    place_en: str = Field(min_length=1, max_length=200)
    role_fr: str = Field(min_length=1, max_length=40)
    role_en: str = Field(min_length=1, max_length=40)
    tip_fr: str = Field(min_length=1, max_length=260)
    tip_en: str = Field(min_length=1, max_length=260)
    stories: list[str] = Field(default_factory=list)
    tasks: list[Task] = Field(min_length=4, max_length=6)

    _slug = field_validator("slug")(_check_slug)


class ScenesContent(_Strict):
    scenes: list[Scene]

    def by_slug(self, slug: str) -> Scene | None:
        return next((s for s in self.scenes if s.slug == slug), None)


def text_of(tokens: list[Token]) -> str:
    return "".join(t.t for t in tokens)


def validate(data: dict, word_slugs: set[str] | None = None, story_slugs: set[str] | None = None) -> ScenesContent:
    try:
        content = ScenesContent.model_validate(data)
    except ValidationError as e:
        raise ContentError(f"scenes: {_errors_of(e)}") from e
    errors: list[str] = []
    if not MIN_SCENES <= len(content.scenes) <= MAX_SCENES:
        errors.append(f"scenes: {MIN_SCENES} to {MAX_SCENES} scenes, not {len(content.scenes)}")
    seen: set[str] = set()
    for s in content.scenes:
        if s.slug in seen:
            errors.append(f"scenes [{s.slug}]: duplicate slug")
        seen.add(s.slug)
        for story in s.stories:
            if story_slugs is not None and story not in story_slugs:
                errors.append(f"scenes [{s.slug}]: unknown story {story!r}")
        ids: set[str] = set()
        for task in s.tasks:
            where = f"scenes [{s.slug}/{task.id}]"
            if task.id in ids:
                errors.append(f"{where}: duplicate task id")
            ids.add(task.id)
            if (task.note_fr is None) != (task.note_en is None):
                errors.append(f"{where}: a note in both languages or none")
            for w in task.words:
                if word_slugs is not None and w not in word_slugs:
                    errors.append(f"{where}: unknown word {w!r}")
            texts = [text_of(a) for a in task.answers]
            if len(set(texts)) != len(texts):
                errors.append(f"{where}: two answers are the same")
            for a in task.answers:
                if not any(not is_punct(t.t) for t in a):
                    errors.append(f"{where}: an answer has no word")
            tiles = task.tiles()
            if len(tiles) < 2:
                errors.append(f"{where}: the model answer makes fewer than 2 tiles")
            model = {t.t for t in tiles}
            extra = [d.t for d in task.distractors]
            if len(set(extra)) != 2 or any(is_punct(d) or d in model for d in extra):
                errors.append(f"{where}: two different distractors, not tiles of the model answer")
    if errors:
        raise ContentError("\n".join(errors))
    return content


def load(path: Path = SCENES_FILE, word_slugs: set[str] | None = None,
         story_slugs: set[str] | None = None) -> ScenesContent:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ContentError(f"scenes: cannot read {path}: {e}") from e
    return validate(data, word_slugs, story_slugs)


@lru_cache(maxsize=1)
def content() -> ScenesContent:
    return load()
