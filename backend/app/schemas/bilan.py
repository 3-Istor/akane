"""Mon bilan: the learner's own analysis (app/services/bilan.py)."""
from datetime import datetime

from pydantic import BaseModel


class CardStats(BaseModel):
    kind: str
    state: int
    stability: float | None
    difficulty: float | None
    retrievability: float | None
    due: datetime
    last_review: datetime | None
    reviews: int
    again: int
    lapses: int
    last_rating: int | None
    ok_count: int
    median_ms: float | None
    solid: bool


class WordLookups(BaseModel):
    recent: int
    story_recent: int
    reading: int
    meaning: int
    peeks: int
    total: int


class WordRow(BaseModel):
    slug: str
    jp: str
    reading: str
    meaning_fr: str | None
    theme: str
    family: str | None
    kanji: bool
    meaning: CardStats | None
    reading_card: CardStats | None
    lookups: WordLookups | None
    wrong: int = 0
    golden: int = 0
    close: int = 0
    confused_with: list[str]
    writing_misses: int = 0
    tags: list[str]
    reasons: list[dict]
    trouble: int = 0


class WordPage(BaseModel):
    rows: list[WordRow]
    total: int  # rows of this filter
    counts: dict[str, int]  # rows of each filter ("all" and each tag)
    next_offset: int | None


class JournalEntry(BaseModel):
    id: int
    at: datetime
    day: str
    card_id: int
    kind: str
    slug: str
    jp: str
    reading: str
    meaning_fr: str | None
    rating: int
    state_before: int | None
    stability_after: float | None
    interval_days: float
    elapsed_days: float | None
    duration_ms: int | None
    typed: str | None
    verdict: str | None
    confident: bool | None
    first_typed: str | None
    confused_with: str | None


class JournalOut(BaseModel):
    entries: list[JournalEntry]
    next_before: int | None


class WordLookup(BaseModel):
    kind: str
    at: datetime
    story: str | None
    story_jp: str | None


class ConfusedWord(BaseModel):
    slug: str
    jp: str
    reading: str
    meaning_fr: str | None


class WordDetailOut(BaseModel):
    word: WordRow
    history: list[JournalEntry]
    lookups: list[WordLookup]
    confused: list[ConfusedWord]
    example_jp: str | None
    example_fr: str | None


class BilanOut(BaseModel):
    generated_at: datetime
    overview: dict
    kinds: dict
    families: list[dict]
    calibration: dict
    exercises: dict
    tags: dict[str, int]
    words: int
    advice: list[dict]
    time: dict | None = None
