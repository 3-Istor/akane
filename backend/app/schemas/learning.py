from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class MeOut(BaseModel):
    display_name: str
    new_per_day: int
    placement_done: bool


class SettingsIn(BaseModel):
    new_per_day: int = Field(ge=0, le=30)


class ItemOut(BaseModel):
    slug: str
    jp: str
    reading: str
    meaning_fr: str
    pos: str
    example_jp: str | None
    example_fr: str | None


class CardOut(BaseModel):
    card_id: int
    is_new: bool
    item: ItemOut
    intervals: dict[str, int]


class StoryBrief(BaseModel):
    slug: str
    title_jp: str
    title_fr: str
    theme: str


class SessionOut(BaseModel):
    due: list[CardOut]
    new: list[CardOut]
    story: StoryBrief | None
    completed_today: bool


class ReviewIn(BaseModel):
    card_id: int
    rating: int = Field(ge=1, le=4)
    duration_ms: int | None = Field(default=None, ge=0)


class ReviewOut(BaseModel):
    card_id: int
    due: datetime
    became_solid: bool
    solid_count: int


class WeekOut(BaseModel):
    days: list[bool]
    done: int
    goal: int


class PlacementItemOut(BaseModel):
    slug: str
    jp: str
    reading: str


class PlacementOut(BaseModel):
    items: list[PlacementItemOut]


class PlacementIn(BaseModel):
    known: list[str] = Field(default_factory=list, max_length=100)
    unknown: list[str] = Field(default_factory=list, max_length=100)
    recognized: list[str] = Field(default_factory=list, max_length=100)


class PlacementResult(BaseModel):
    known_count: int
    recognized_count: int = 0


class StoryListItem(BaseModel):
    slug: str
    title_jp: str
    title_fr: str
    theme: str
    level: int
    read: bool


class StoryWord(BaseModel):
    jp: str
    reading: str
    meaning_fr: str


class StoryFull(StoryListItem):
    segments: list
    translation_fr: str
    word_slugs: list[str]
    # Dictionary form of every word linked from a segment (`s`), keyed by slug.
    words: dict[str, StoryWord] = {}


class FinishIn(BaseModel):
    add_words: bool = False
    word_slugs: list[str] | None = Field(default=None, max_length=50)


class FinishOut(BaseModel):
    added: int


class DayCount(BaseModel):
    day: str
    reviews: int


class LookupIn(BaseModel):
    kind: Literal["reading", "meaning"]
    item_slug: str | None = None
    story_slug: str | None = None
    segment_index: int | None = Field(default=None, ge=0)


class LookupCounts(BaseModel):
    reading: int
    meaning: int


class TopLookup(BaseModel):
    slug: str
    jp: str
    reading: str
    meaning_fr: str
    count: int


class StatsOut(BaseModel):
    solid: int
    learning: int
    total_reviews: int
    retention_30d: float | None
    week: WeekOut
    per_day: list[DayCount]
    lookups_30d: LookupCounts
    top_lookups: list[TopLookup]
