"""Le chemin des kana: the kana taught to a beginner, in teaching order (hiragana by rows, then dakuten and handakuten,
yōon, small っ and long vowels; then katakana the same way). backend/content/kana/kana.json, written for Akane, read at
runtime (not synced to the database) and checked by the content sync, so a broken file stops the release.

{lessons: [{id, script: "hira" | "kata", kind: "base" | "dakuten" | "handakuten" | "yoon" | "rule", note_fr/en?,
            words?: [{jp, r, fr, en}], kana: [{k, r, audio?, trick_fr/en?, note_fr/en?, pair?, look?, write?,
            quiz?: [{jp, options}]}]}]}

`k` is the card's key (a kana, a yōon pair, or for a rule lesson っ, ー or "long"), `r` its Hepburn romanization (empty
for a rule), `audio` the name of its sound file (audio/kana/<audio>.m4a; a katakana shares its hiragana's), `trick_*`
an original picture-and-sound mnemonic of a base hiragana (always labelled "Astuce" in the app), `pair` the hiragana a
katakana is taught against, `look` its look-alikes (the first distractors), `write` whether it has a handwriting card,
`quiz` the example words a rule is checked on (the first option is the right one).
Design: docs/superpowers/specs/2026-12-06-debutants-design.md.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, ValidationError, field_validator

from app.content.schema import ContentError, _errors_of, _Strict

KANA_FILE = Path(__file__).resolve().parents[2] / "content" / "kana" / "kana.json"
ID_RE = re.compile(r"^[hk]-[a-z]+$")
AUDIO_RE = re.compile(r"^[a-z]+$")
ROMAJI_RE = re.compile(r"^[a-zāīūēō']*$")
RULE_KEYS = {"っ", "ー", "long"}
SMALL_Y = set("ゃゅょャュョ")
SMALL_V = {"ァ": "ア", "ィ": "イ", "ゥ": "ウ", "ェ": "エ", "ォ": "オ", "ぁ": "あ", "ぃ": "い", "ぅ": "う", "ぇ": "え", "ぉ": "お"}


def is_hiragana(ch: str) -> bool:
    return "ぁ" <= ch <= "ゖ"


def is_katakana(ch: str) -> bool:
    return "ァ" <= ch <= "ヶ"


def to_hiragana(text: str) -> str:
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in text)


class Quiz(_Strict):
    jp: str = Field(min_length=1, max_length=12)
    options: list[str] = Field(min_length=4, max_length=4)


class Kana(_Strict):
    k: str = Field(min_length=1, max_length=4)
    r: str = Field(max_length=6)
    audio: str | None = Field(default=None, max_length=6)
    trick_fr: str | None = Field(default=None, min_length=1, max_length=140)
    trick_en: str | None = Field(default=None, min_length=1, max_length=140)
    note_fr: str | None = Field(default=None, min_length=1, max_length=140)
    note_en: str | None = Field(default=None, min_length=1, max_length=140)
    pair: str | None = Field(default=None, max_length=4)
    look: list[str] = Field(default_factory=list, max_length=4)
    write: bool = False
    quiz: list[Quiz] = Field(default_factory=list, max_length=8)

    @field_validator("r")
    @classmethod
    def _romaji(cls, v: str) -> str:
        if not ROMAJI_RE.fullmatch(v):
            raise ValueError(f"romaji {v!r}: lowercase Hepburn only")
        return v

    @field_validator("audio")
    @classmethod
    def _audio(cls, v):
        if v is not None and not AUDIO_RE.fullmatch(v):
            raise ValueError(f"audio {v!r}: a lowercase name")
        return v


class Word(_Strict):
    jp: str = Field(min_length=1, max_length=12)
    r: str = Field(min_length=1, max_length=20)
    fr: str = Field(min_length=1, max_length=40)
    en: str = Field(min_length=1, max_length=40)


class Lesson(_Strict):
    id: str = Field(min_length=3, max_length=12)
    script: Literal["hira", "kata"]
    kind: Literal["base", "dakuten", "handakuten", "yoon", "rule"]
    note_fr: str | None = Field(default=None, min_length=1, max_length=240)
    note_en: str | None = Field(default=None, min_length=1, max_length=240)
    words: list[Word] = Field(default_factory=list, max_length=4)
    kana: list[Kana] = Field(min_length=1, max_length=12)

    @field_validator("id")
    @classmethod
    def _id(cls, v: str) -> str:
        if not ID_RE.fullmatch(v):
            raise ValueError("id must match ^[hk]-[a-z]+$")
        return v


class KanaContent(_Strict):
    lessons: list[Lesson] = Field(min_length=1)

    def entries(self) -> list[tuple[Lesson, Kana]]:
        return [(lesson, k) for lesson in self.lessons for k in lesson.kana]

    def by_key(self) -> dict[str, tuple[Lesson, Kana]]:
        return {k.k: (lesson, k) for lesson, k in self.entries()}

    def keys(self, script: str | None = None) -> list[str]:
        return [k.k for lesson, k in self.entries() if script is None or lesson.script == script]


def validate(data: dict) -> KanaContent:
    data = {k: v for k, v in (data or {}).items() if k != "_doc"}
    try:
        content = KanaContent.model_validate(data)
    except ValidationError as e:
        raise ContentError(f"kana: {_errors_of(e)}") from e
    errors: list[str] = []
    ids: set[str] = set()
    keys: set[str] = set()
    seen_kata = False
    for lesson in content.lessons:
        where = f"kana [{lesson.id}]"
        if lesson.id in ids:
            errors.append(f"{where}: duplicate lesson id")
        ids.add(lesson.id)
        if lesson.script == "kata":
            seen_kata = True
        elif seen_kata:
            errors.append(f"{where}: every hiragana lesson comes before the katakana")
        if lesson.id[0] != ("h" if lesson.script == "hira" else "k"):
            errors.append(f"{where}: an id starting with h- for hiragana, k- for katakana")
        if lesson.kind != "base" and not (lesson.note_fr and lesson.note_en):
            errors.append(f"{where}: a lesson other than base explains its rule (note_fr and note_en)")
        if bool(lesson.note_fr) != bool(lesson.note_en):
            errors.append(f"{where}: note_fr and note_en go together")
        for e in lesson.kana:
            w = f"{where} {e.k}"
            if e.k in keys:
                errors.append(f"{w}: duplicate key")
            keys.add(e.k)
            if lesson.kind == "rule":
                if e.k not in RULE_KEYS:
                    errors.append(f"{w}: a rule's key is one of {sorted(RULE_KEYS)}")
                if len(e.quiz) < 2:
                    errors.append(f"{w}: a rule is checked on at least two example words")
                for q in e.quiz:
                    if len(set(q.options)) != 4:
                        errors.append(f"{w}: quiz {q.jp}: four different options")
                continue
            script_ok = is_hiragana if lesson.script == "hira" else is_katakana
            if not all(script_ok(c) for c in e.k):
                errors.append(f"{w}: written in the lesson's script only")
            if not e.r:
                errors.append(f"{w}: its romanization r")
            if not e.audio:
                errors.append(f"{w}: its sound file name (audio)")
            if e.quiz:
                errors.append(f"{w}: only a rule has a quiz")
            if (lesson.kind == "yoon") != (len(e.k) == 2 and e.k[1] in SMALL_Y):
                errors.append(f"{w}: a yōon lesson holds a kana and a small ゃゅょ, and only it does")
            if lesson.script == "hira" and lesson.kind == "base":
                if not (e.trick_fr and e.trick_en):
                    errors.append(f"{w}: a base hiragana has its trick (trick_fr and trick_en)")
            elif e.trick_fr or e.trick_en:
                errors.append(f"{w}: tricks are for the base hiragana only")
            if lesson.script == "kata" and e.pair != to_hiragana(e.k):
                errors.append(f"{w}: pair is its hiragana {to_hiragana(e.k)}")
            if e.write and lesson.kind != "base":
                errors.append(f"{w}: only base kana have a handwriting card")
            if bool(e.note_fr) != bool(e.note_en):
                errors.append(f"{w}: note_fr and note_en go together")
            for x in e.look:
                if x == e.k or not all(script_ok(c) for c in x):
                    errors.append(f"{w}: look-alike {x!r} is another kana of the same script")
    for lesson in content.lessons:
        for e in lesson.kana:
            for x in e.look:
                if x not in keys:
                    errors.append(f"kana [{lesson.id}] {e.k}: look-alike {x!r} is not taught")
    if errors:
        raise ContentError("\n".join(errors))
    return content


def load(path: Path = KANA_FILE) -> KanaContent:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ContentError(f"kana: cannot read {path}: {e}") from e
    return validate(data)


@lru_cache(maxsize=1)
def content() -> KanaContent:
    return load()


def units(text: str) -> list[str]:
    """The kana keys a reading needs, in order: a kana with its small ゃゅょ is one key (きゃ), a small vowel of
    extended katakana needs its big vowel (ティ needs テ and イ), っ ッ need っ, ー needs ー. Anything else (kanji,
    punctuation) is left out."""
    out: list[str] = []
    for c in text:
        if c in SMALL_Y and out and out[-1] and len(out[-1]) == 1:
            out[-1] = out[-1] + c
        elif c in SMALL_V:
            out.append(SMALL_V[c])
        elif c in ("っ", "ッ"):
            out.append("っ")
        elif c == "ー":
            out.append("ー")
        elif is_hiragana(c) or is_katakana(c):
            out.append(c)
    return out
