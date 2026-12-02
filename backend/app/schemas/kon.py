from typing import Literal

from pydantic import BaseModel, Field

MistakeKind = Literal["golden", "confusion", "typo"]


class KonWord(BaseModel):
    slug: str
    jp: str
    meaning_fr: str  # in the language of the request


class KonOther(BaseModel):
    jp: str
    meaning_fr: str


class KonMistake(BaseModel):
    answer_id: int
    kind: MistakeKind
    word: KonWord
    kon_reading: str  # the learner's own past answer, which Kon "wrote"
    choices: list[str]  # the right reading, Kon's, and a near one, shuffled
    confused_with: KonOther | None = None


class KonMistakeOut(BaseModel):
    mistake: KonMistake | None


class KonLessonIn(BaseModel):
    answer_id: int
    typed: str = Field(min_length=1, max_length=40)
    via: Literal["choice", "typed"]


class KonLessonOut(BaseModel):
    verdict: Literal["correct", "close", "wrong"]
    reading: str
    kon_reading: str
