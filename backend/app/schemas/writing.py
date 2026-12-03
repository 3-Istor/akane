from typing import Literal

from pydantic import BaseModel, Field, field_validator

# Fields named `meaning` and `fr` carry the text in the language of the request (`fr` keeps its name).

MAX_CHARS = 40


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


class SentencesOut(BaseModel):
    sentences: list[SentenceOut]


class WordOut(BaseModel):
    slug: str
    jp: str
    reading: str
    meaning: str
    accept_kana: bool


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
