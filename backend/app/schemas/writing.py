from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

# Fields named `meaning` and `fr` carry the text in the language of the request (`fr` keeps its name).

MAX_CHARS = 40


# Écrire, pas à pas (docs/superpowers/specs/2026-12-03-ecrire-progressif-design.md): where the learner is with a
# written item. "new": no handwriting card yet (traced over its shadow first); "learning": FSRS learning or
# relearning; "review": FSRS review (written from memory, the shadow only as a malus).
Stage = Literal["new", "learning", "review"]
MAX_KEY = 300


class TokenOut(BaseModel):
    t: str
    r: str | None
    # A word whose kanji are not all in the learner's reviews yet: its reading in kana is accepted.
    accept_kana: bool


class SentenceOut(BaseModel):
    id: str
    story_slug: str
    story_title: str
    text: str
    tokens: list[TokenOut]
    fr: str | None  # the sentence of the translation, when the lines pair up
    key: str  # "s:<story slug>:<n>", its handwriting card
    stage: Stage
    intervals: dict[str, int]  # seconds until it comes back, per rating "1".."4" (FSRS preview, no fuzz)


class SentencesOut(BaseModel):
    sentences: list[SentenceOut]


class WordOut(BaseModel):
    slug: str
    jp: str
    reading: str
    meaning: str
    accept_kana: bool
    key: str  # "w:<slug>", its handwriting card
    stage: Stage
    intervals: dict[str, int]


class WordsOut(BaseModel):
    words: list[WordOut]


def _writable(ch: str) -> bool:
    o = ord(ch)
    return 0x3041 <= o <= 0x3096 or 0x30A1 <= o <= 0x30FA or o == 0x30FC or 0x4E00 <= o <= 0x9FFF \
        or 0x3400 <= o <= 0x4DBF or o == 0x3005


class CharIn(BaseModel):
    char: str = Field(min_length=1, max_length=1)
    ok: bool

    @field_validator("char")
    @classmethod
    def _kana_or_kanji(cls, value: str) -> str:
        if not _writable(value):
            raise ValueError("only kana and kanji are written")
        return value


class AttemptIn(BaseModel):
    exercise: Literal["dictation", "copy", "french"]
    chars: list[CharIn] = Field(min_length=1, max_length=MAX_CHARS)


class MissOut(BaseModel):
    char: str
    misses: int
    attempts: int
    meaning: str | None = None


class MissesOut(BaseModel):
    kanji: list[MissOut]
    kana: list[MissOut]


class ReviewIn(BaseModel):
    """The learner's own rating of a written item, after its last step. `shadow`: the shadow was shown during a
    step from memory (the malus: at most Hard, Again for an item in review)."""

    key: str = Field(min_length=3, max_length=MAX_KEY, pattern=r"^(w:[^:]+|s:[^:]+:\d{1,4})$")
    rating: int = Field(ge=1, le=4)
    shadow: bool = False


class ReviewOut(BaseModel):
    key: str
    stage: Stage  # after this rating
    rating: int  # the rating kept, after the malus
    due: datetime
