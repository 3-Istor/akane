from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

MAX_TRIALS = 30


class DojoWordOut(BaseModel):
    slug: str
    jp: str
    reading: str
    meaning: str  # in the language of the request
    accent: int | None
    audio_slug: str | None


class DojoPairOut(BaseModel):
    id: str
    contrast: str
    words: list[str]


class DojoOut(BaseModel):
    contrasts: list[str]
    words: list[DojoWordOut]
    pairs: list[DojoPairOut]


class TrialIn(BaseModel):
    pair_id: str = Field(min_length=1, max_length=80)
    kind: Literal["pick", "odd"]
    voice: str | None = Field(default=None, max_length=24, pattern=r"^[a-z0-9_-]+$")
    target: str = Field(min_length=1, max_length=40)  # the word that was said (pick) or the odd one (odd)
    answer: str = Field(min_length=1, max_length=40)


class RoundIn(BaseModel):
    trials: list[TrialIn] = Field(min_length=1, max_length=MAX_TRIALS)


class Score(BaseModel):
    trials: int = 0
    correct: int = 0


class ContrastProgress(BaseModel):
    contrast: str
    week: Score
    last_week: Score
    total: Score


class WeekScore(Score):
    week_start: date


class ProgressOut(BaseModel):
    week_start: date
    contrasts: list[ContrastProgress]
    weeks: list[WeekScore]  # oldest first, the current week last
