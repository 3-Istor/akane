from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

Section = Literal["vocab", "grammar", "reading"]
DrillSection = Literal["vocab", "grammar", "reading", "listening"]  # listening: drills only, never in the test


class JlptItemOut(BaseModel):
    """A bank item as the browser sees it: never the answer nor the explanation."""

    id: str
    level: str
    section: str
    type: str
    stem: str | None = None
    target: str | None = None
    passage: str | None = None
    question: str | None = None
    options: list[str]


class LevelStatus(BaseModel):
    p: float
    status: Literal["solid", "in_progress", "not_yet"]


class Estimate(BaseModel):
    theta: float
    se: float
    # Ends of the 90 % posterior range in logits (absent from results stored before they existed).
    lo: float | None = None
    hi: float | None = None
    n: int
    reached: str
    low: str
    high: str
    beyond: bool
    levels: dict[str, LevelStatus]


class TestResult(BaseModel):
    overall: Estimate
    # vocab, grammar, reading: None with fewer than 4 answers; listening: always None (drilled, never tested).
    sections: dict[str, Estimate | None]


class AnswerIn(BaseModel):
    item_id: str = Field(min_length=1, max_length=40)
    choice: int | None = Field(default=None, ge=0, le=3)  # None: "I don't know"


class CorrectionOut(BaseModel):
    item: JlptItemOut
    choice: int | None
    answer: int
    correct: bool
    explanation_fr: str  # in the language of the request


class TestOut(BaseModel):
    id: int
    started_at: datetime
    finished_at: datetime | None
    answered: int
    min_items: int
    max_items: int
    item: JlptItemOut | None  # the question to answer; None once finished
    result: TestResult | None = None
    answers: list[CorrectionOut] | None = None  # once finished: every answer with its correction


class HistoryEntry(BaseModel):
    id: int
    finished_at: datetime
    overall: Estimate


class InProgress(BaseModel):
    id: int
    answered: int


class OverviewOut(BaseModel):
    last: HistoryEntry | None
    last_result: TestResult | None
    history: list[HistoryEntry]  # oldest first
    in_progress: InProgress | None
    next_test_at: datetime | None  # retest suggested no sooner
    weakest: Section | None
    bank: dict[str, int]  # items per level


class DrillOut(BaseModel):
    section: DrillSection
    items: list[JlptItemOut]


class WordBrief(BaseModel):
    slug: str
    jp: str
    reading: str
    meaning_fr: str


class DrillAnswerOut(BaseModel):
    script: list[str] | None = None  # listening: what was said, shown once answered
    correct: bool
    answer: int
    explanation_fr: str
    word: WordBrief | None = None  # the Akane word the item tests, when there is one
    can_add: bool = False  # missed, and no review card for that word yet


class AddWordIn(BaseModel):
    item_id: str = Field(min_length=1, max_length=40)


class AddWordOut(BaseModel):
    added: bool
