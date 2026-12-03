from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

Origin = Literal["mine", "curated", "kanji", "kana"]
Kind = Literal["meaning", "word", "reading", "sentence"]


class TwinPart(BaseModel):
    t: str
    shared: bool  # in every word of the group: dimmed


class TwinKey(BaseModel):
    char: str  # a kanji that tells this word apart
    meaning: str  # its short keyword, in the language of the request


class TwinWord(BaseModel):
    slug: str
    jp: str
    reading: str
    meaning: str
    parts: list[TwinPart]
    reading_parts: list[TwinPart]
    keys: list[TwinKey]


class TwinChoice(BaseModel):
    slug: str
    label: str
    jp: bool  # the label is Japanese (a word), else a meaning


class TwinQuestion(BaseModel):
    kind: Kind
    target: str
    prompt: str  # a meaning, a word, a reading, or the example sentence with ＿＿ in place of the word
    hint: str | None = None  # the sentence's translation
    audio: str | None = None  # the slug whose audio says the prompt (reading questions)
    choices: list[TwinChoice]


class TwinRoundOut(BaseModel):
    key: str
    origin: Origin
    yours: bool
    hook: str | None
    words: list[TwinWord]
    questions: list[TwinQuestion]


class TwinTodayOut(BaseModel):
    round: TwinRoundOut | None


class TwinListWord(BaseModel):
    slug: str
    jp: str
    reading: str
    meaning: str


class TwinGroupOut(BaseModel):
    key: str
    origin: Origin
    yours: bool
    words: list[TwinListWord]
    step: int | None
    due: datetime | None
    due_now: bool


class TwinListOut(BaseModel):
    groups: list[TwinGroupOut]
    waiting: int  # groups with a word met but not every word known yet


class TwinAnswer(BaseModel):
    kind: Kind
    target: str = Field(min_length=1, max_length=255)
    chosen: str = Field(min_length=1, max_length=255)


class TwinRoundIn(BaseModel):
    key: str = Field(min_length=3, max_length=200)
    source: Literal["session", "practice"]
    answers: list[TwinAnswer] = Field(min_length=3, max_length=6)


class TwinResultOut(BaseModel):
    correct: int
    total: int
    step: int
    interval_days: int
    due: datetime
