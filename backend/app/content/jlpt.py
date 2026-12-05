"""The JLPT item bank (`backend/content/jlpt/`): original items, validated here.

Items live in `items/*.json` (JSON arrays). They are read from the files and kept in
memory; the database stores only item ids. Listening scripts (`listening/*.json`) have their audio
(`frontend/public/audio/jlpt/<id>.m4a`, tools/voice/prompt-jlpt.md) and are drilled only: the adaptive test and
its estimate leave listening out (too few items, no N3, difficulties not seeded; see the design note).
"""
import json
from functools import lru_cache
from itertools import permutations
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ValidationError, field_validator, model_validator

from app.content.schema import ContentError, _check_slug, _errors_of, _is_kana, _Strict, has_kanji, load_words

CONTENT_DIR = Path(__file__).resolve().parents[2] / "content"
BANK_DIR = CONTENT_DIR / "jlpt" / "items"
LISTENING_DIR = CONTENT_DIR / "jlpt" / "listening"

Level = Literal["N5", "N4", "N3"]
LEVELS = ("N5", "N4", "N3")
ItemType = Literal[
    "kanji_reading", "orthography", "context", "paraphrase", "grammar_form", "sentence_order", "reading_short"
]
SECTION_OF = {
    "kanji_reading": "vocab",
    "orthography": "vocab",
    "context": "vocab",
    "paraphrase": "vocab",
    "grammar_form": "grammar",
    "sentence_order": "grammar",
    "reading_short": "reading",
}
SECTIONS = ("vocab", "grammar", "reading")
LISTENING = "listening"
# jlpt_responses.section is a String(8): a listening answer is stored as "listen" (never shown as such).
LISTENING_DB = "listen"

# Starting difficulties (logits), from the research (2.3): a level, plus an offset per type.
LEVEL_B = {"N5": -2.0, "N4": -0.7, "N3": 0.7, "N2": 2.0}
TYPE_OFFSET = {
    "kanji_reading": -0.2,
    "orthography": 0.0,
    "context": 0.1,
    "paraphrase": 0.3,
    "grammar_form": 0.0,
    "sentence_order": 0.3,
    "reading_short": 0.2,
}
MAX_B_SHIFT = 0.5

GAP = "（　）"
BLANK = "＿＿"
STAR = "＿★＿"


def seed_b(level: str, type_: str) -> float:
    return LEVEL_B[level] + TYPE_OFFSET[type_]


def _squash(text: str) -> str:
    return "".join(text.split())


def _is_katakana_word(text: str) -> bool:
    t = _squash(text)
    return bool(t) and all("ァ" <= c <= "ヺ" or c == "ー" for c in t)


class Option(_Strict):
    t: str
    ok: bool = False

    @field_validator("t")
    @classmethod
    def _filled(cls, v):
        if not v.strip():
            raise ValueError("empty option")
        return v


class JlptItem(_Strict):
    id: str
    level: Level
    type: ItemType
    b: float
    stem: str | None = None
    target: str | None = None
    sentence: str | None = None  # sentence_order: the whole sentence, pieces in place
    passage: str | None = None
    question: str | None = None
    options: list[Option]
    explanation_fr: str
    explanation_en: str
    word: str | None = None  # slug of the Akane word the item tests (vocabulary only)

    _id = field_validator("id")(_check_slug)

    @property
    def section(self) -> str:
        return SECTION_OF[self.type]

    @property
    def answer(self) -> int:
        return next(n for n, o in enumerate(self.options) if o.ok)

    @model_validator(mode="after")
    def _check(self):
        if len(self.options) != 4:
            raise ValueError("an item has 4 options")
        if sum(o.ok for o in self.options) != 1:
            raise ValueError("exactly one option must be correct")
        if len({_squash(o.t) for o in self.options}) != 4:
            raise ValueError("options must be distinct")
        if abs(self.b - seed_b(self.level, self.type)) > MAX_B_SHIFT + 1e-9:
            raise ValueError(f"b {self.b} is more than {MAX_B_SHIFT} away from its seed {seed_b(self.level, self.type)}")
        if self.word is not None:
            _check_slug(self.word)
            if self.section != "vocab":
                raise ValueError("only vocabulary items name a word")

        if self.type == "reading_short":
            if not self.passage or not self.question:
                raise ValueError("a short reading needs a passage and a question")
            if self.stem or self.target:
                raise ValueError("a short reading has no stem or target")
            return self
        if self.passage or self.question:
            raise ValueError("only a short reading has a passage")
        if not self.stem:
            raise ValueError("stem is required")

        if self.type in ("kanji_reading", "orthography", "paraphrase"):
            if not self.target or self.stem.count(self.target) != 1:
                raise ValueError("target must appear exactly once in the stem")
        elif self.target:
            raise ValueError(f"a {self.type} item has no target")

        if self.type == "kanji_reading":
            if not has_kanji(self.target):
                raise ValueError("a kanji reading target needs kanji")
            for o in self.options:
                if not all(_is_kana(c) for c in _squash(o.t)):
                    raise ValueError(f"kanji reading options must be kana: {o.t!r}")
        if self.type == "orthography":
            if has_kanji(self.target):
                raise ValueError("an orthography target is written in kana")
            for o in self.options:
                if not (has_kanji(o.t) or _is_katakana_word(o.t)):
                    raise ValueError(f"orthography options must be written in kanji or katakana: {o.t!r}")
        if self.type in ("context", "grammar_form") and self.stem.count(GAP) != 1:
            raise ValueError(f"a gap sentence needs exactly one {GAP}")
        if self.type == "sentence_order":
            self._check_order()
        return self

    def _check_order(self):
        if self.stem.count(STAR) != 1 or self.stem.replace(STAR, "").count(BLANK) != 3:
            raise ValueError(f"a sentence order stem has three {BLANK} and one {STAR}")
        if not self.sentence:
            raise ValueError("a sentence order item needs the whole sentence")
        parts = self.stem.replace(STAR, "\0S").replace(BLANK, "\0B").split("\0")
        slots = [p[0] for p in parts[1:]]
        star_slot = slots.index("S")
        goal = _squash(self.sentence)
        stars = set()
        for order in permutations(range(4)):
            text = parts[0] + "".join(self.options[i].t + parts[k + 1][1:] for k, i in enumerate(order))
            if _squash(text) == goal:
                stars.add(order[star_slot])
        if not stars:
            raise ValueError("the pieces do not rebuild the sentence")
        if stars != {self.answer}:
            raise ValueError("the correct option must be the piece in the ★ slot")


class ListeningScript(_Strict):
    """A listening item waiting for its audio: read by one VOICEVOX voice."""

    id: str
    level: Literal["N5", "N4"]
    type: Literal["immediate_response", "key_points"]
    script: list[str]
    question: str | None = None
    options: list[Option]
    explanation_fr: str
    explanation_en: str

    _id = field_validator("id")(_check_slug)

    @property
    def section(self) -> str:
        return LISTENING

    @property
    def answer(self) -> int:
        return next(n for n, o in enumerate(self.options) if o.ok)

    @property
    def b(self) -> float:
        """The level's seed difficulty: only to order a drill, never to estimate."""
        return LEVEL_B[self.level]

    @model_validator(mode="after")
    def _check(self):
        if not self.script or not all(line.strip() for line in self.script):
            raise ValueError("script lines must not be empty")
        if len(self.options) not in (3, 4) or sum(o.ok for o in self.options) != 1:
            raise ValueError("3 or 4 options, exactly one correct")
        if self.type == "key_points" and not self.question:
            raise ValueError("a key points item needs a question")
        return self


def _load(directory: Path, model, check=None) -> list:
    out, errors, seen = [], [], {}
    for path in sorted(Path(directory).glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as e:
            errors.append(f"{path.name} [-]: invalid JSON: {e}")
            continue
        if not isinstance(data, list):
            errors.append(f"{path.name} [-]: expected a JSON array")
            continue
        for n, raw in enumerate(data):
            label = raw.get("id", f"#{n}") if isinstance(raw, dict) else f"#{n}"
            try:
                obj = model.model_validate(raw)
            except ValidationError as e:
                errors.append(f"{path.name} [{label}]: {_errors_of(e)}")
                continue
            if obj.id in seen:
                errors.append(f"{path.name} [{obj.id}]: duplicate id (also in {seen[obj.id]})")
            seen.setdefault(obj.id, path.name)
            if check:
                errors.extend(f"{path.name} [{obj.id}]: {msg}" for msg in check(obj))
            out.append(obj)
    if errors:
        raise ContentError("\n".join(errors))
    return out


def load_bank(directory: Path = BANK_DIR, word_slugs: set[str] | None = None) -> list[JlptItem]:
    """word_slugs defaults to the words of `backend/content/words`."""
    if word_slugs is None:
        word_slugs = {w.slug for w in load_words(CONTENT_DIR / "words")}

    def check(item: JlptItem):
        if item.word is not None and item.word not in word_slugs:
            yield f"unknown word {item.word!r}"

    return _load(directory, JlptItem, check)


def load_listening(directory: Path = LISTENING_DIR) -> list[ListeningScript]:
    return _load(directory, ListeningScript)


@lru_cache
def bank() -> tuple[JlptItem, ...]:
    """The repository's bank, read once per process."""
    return tuple(load_bank(BANK_DIR))


@lru_cache
def bank_by_id() -> dict[str, JlptItem]:
    return {i.id: i for i in bank()}


@lru_cache
def listening() -> tuple[ListeningScript, ...]:
    """The repository's listening items, read once per process."""
    return tuple(load_listening(LISTENING_DIR))


@lru_cache
def listening_by_id() -> dict[str, ListeningScript]:
    return {i.id: i for i in listening()}
