import json
import re
from pathlib import Path

from pydantic import BaseModel, ConfigDict, ValidationError, field_validator, model_validator

SLUG_RE = re.compile(r"^[a-z0-9-]+$")
EM_DASH = "—"


class ContentError(Exception):
    """One or more problems in content files; message lists file and slug for each."""


def has_kanji(text: str) -> bool:
    return any(
        "一" <= c <= "鿿" or "㐀" <= c <= "䶿" or c == "々" for c in text
    )


def _is_kana(c: str) -> bool:
    return "ぁ" <= c <= "ゖ" or "ァ" <= c <= "ヺ" or c == "ー"


def _check_slug(v: str) -> str:
    if not SLUG_RE.fullmatch(v):
        raise ValueError("slug must match ^[a-z0-9-]+$")
    return v


def _check_reading(v: str) -> str:
    if not v or not all(_is_kana(c) for c in v):
        raise ValueError(f"reading must be only hiragana, katakana or ー: {v!r}")
    return v


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def _no_em_dash(self):
        def walk(v, path):
            if isinstance(v, str):
                if EM_DASH in v:
                    raise ValueError(f"em dash not allowed in {path}")
            elif isinstance(v, BaseModel):
                for name in type(v).model_fields:
                    walk(getattr(v, name), f"{path}.{name}" if path else name)
            elif isinstance(v, (list, tuple)):
                for i, x in enumerate(v):
                    walk(x, f"{path}[{i}]")

        walk(self, "")
        return self


class WordIn(_Strict):
    slug: str
    jp: str
    reading: str
    meaning_fr: str
    meaning_en: str | None = None
    pos: str
    example_jp: str | None = None
    example_fr: str | None = None
    example_en: str | None = None
    freq_rank: int
    tags: list[str]

    _slug = field_validator("slug")(_check_slug)
    _reading = field_validator("reading")(_check_reading)

    @model_validator(mode="after")
    def _example_pair(self):
        if (self.example_jp is None) != (self.example_fr is None):
            raise ValueError("example_jp and example_fr must be given together")
        if self.example_en is not None and self.example_jp is None:
            raise ValueError("example_en needs example_jp")
        return self


class Segment(_Strict):
    t: str
    r: str | None = None
    g: str | None = None  # French gloss
    ge: str | None = None  # English gloss
    s: str | None = None  # slug of the vocabulary word this segment represents

    @field_validator("s")
    @classmethod
    def _s(cls, v):
        return v if v is None else _check_slug(v)

    @field_validator("r")
    @classmethod
    def _r(cls, v):
        return v if v is None else _check_reading(v)

    @model_validator(mode="after")
    def _kanji_needs_reading(self):
        if has_kanji(self.t) and not self.r:
            raise ValueError(f"segment with kanji needs a reading: {self.t!r}")
        if self.ge is not None and self.g is None:
            raise ValueError(f"segment with an English gloss needs a French one: {self.t!r}")
        return self


class StoryIn(_Strict):
    slug: str
    title_jp: str
    title_fr: str
    title_en: str | None = None
    theme: str
    level: int
    sort_order: int
    segments: list[Segment]
    translation_fr: str
    translation_en: str | None = None
    word_slugs: list[str]

    _slug = field_validator("slug")(_check_slug)


def _json_files(directory: Path) -> list[Path]:
    return sorted(Path(directory).glob("*.json"))


def _errors_of(exc: ValidationError) -> str:
    return "; ".join(
        f"{'.'.join(str(p) for p in e['loc']) or '(root)'}: {e['msg']}" for e in exc.errors()
    )


def load_words(directory: Path) -> list[WordIn]:
    words: list[WordIn] = []
    errors: list[str] = []
    seen_slug: dict[str, str] = {}
    seen_rank: dict[int, str] = {}
    for path in _json_files(directory):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as e:
            errors.append(f"{path.name} [-]: invalid JSON: {e}")
            continue
        if not isinstance(data, list):
            errors.append(f"{path.name} [-]: expected a JSON array of words")
            continue
        for i, raw in enumerate(data):
            label = raw.get("slug", f"#{i}") if isinstance(raw, dict) else f"#{i}"
            try:
                w = WordIn.model_validate(raw)
            except ValidationError as e:
                errors.append(f"{path.name} [{label}]: {_errors_of(e)}")
                continue
            if w.slug in seen_slug:
                errors.append(f"{path.name} [{w.slug}]: duplicate slug (also in {seen_slug[w.slug]})")
            if w.freq_rank in seen_rank:
                errors.append(
                    f"{path.name} [{w.slug}]: duplicate freq_rank {w.freq_rank} "
                    f"(also in {seen_rank[w.freq_rank]})"
                )
            seen_slug.setdefault(w.slug, path.name)
            seen_rank.setdefault(w.freq_rank, path.name)
            words.append(w)
    if errors:
        raise ContentError("\n".join(errors))
    return words


def load_stories(directory: Path, word_slugs: set[str] | None = None) -> list[StoryIn]:
    """word_slugs defaults to the words found in the sibling ``words`` directory."""
    if word_slugs is None:
        word_slugs = {w.slug for w in load_words(Path(directory).parent / "words")}
    stories: list[StoryIn] = []
    errors: list[str] = []
    seen: dict[str, str] = {}
    for path in _json_files(directory):
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as e:
            errors.append(f"{path.name} [-]: invalid JSON: {e}")
            continue
        label = raw.get("slug", "-") if isinstance(raw, dict) else "-"
        try:
            s = StoryIn.model_validate(raw)
        except ValidationError as e:
            errors.append(f"{path.name} [{label}]: {_errors_of(e)}")
            continue
        if s.slug in seen:
            errors.append(f"{path.name} [{s.slug}]: duplicate slug (also in {seen[s.slug]})")
        seen.setdefault(s.slug, path.name)
        for ws in s.word_slugs:
            if ws not in word_slugs:
                errors.append(f"{path.name} [{s.slug}]: unknown word slug {ws!r}")
        for n, seg in enumerate(s.segments):
            if seg.s is not None and seg.s not in word_slugs:
                errors.append(f"{path.name} [{s.slug}]: segment {n} has unknown word slug {seg.s!r}")
        stories.append(s)
    if errors:
        raise ContentError("\n".join(errors))
    return stories
