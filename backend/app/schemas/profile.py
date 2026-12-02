from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.services.text import one_line

CosmeticKind = Literal["character", "bandana", "accessory", "background"]
Language = Literal["fr", "en"]

# Fields named *_fr carry the text in the language of the request (French when
# the English is missing): the names stay so the browser reads one shape.


class UnlockOut(BaseModel):
    kind: CosmeticKind
    id: str
    label_fr: str


class AchievementBrief(BaseModel):
    """An achievement just unlocked, as carried by learning responses."""

    key: str
    kanji: str
    title_fr: str
    unlocks: list[UnlockOut] = []


class AchievementOut(BaseModel):
    key: str
    kanji: str
    title_fr: str
    description_fr: str
    group: str
    unlocked_at: datetime | None
    unlocks: list[UnlockOut]


class AchievementsOut(BaseModel):
    achievements: list[AchievementOut]
    unlocked: list[AchievementBrief] = []  # unlocked by this very request (past progress caught up)


class CosmeticOut(BaseModel):
    id: str
    label_fr: str
    unlocked: bool
    unlock_title_fr: str | None  # title of the achievement that unlocks it, None for the starter set


class BandanaOut(CosmeticOut):
    hex: str


class CatalogOut(BaseModel):
    characters: list[CosmeticOut]
    bandanas: list[BandanaOut]
    accessories: list[CosmeticOut]
    backgrounds: list[CosmeticOut]


class ProfileOut(BaseModel):
    nickname: str | None  # None: the public name is display_name
    display_name: str
    character: str
    bandana: str
    accessory: str | None
    background: str
    language: Language | None = None  # None: the device's language
    catalog: CatalogOut
    # GET: seals that fell during this very request (catch-up), shown once. PUT: always [].
    unlocked: list[AchievementBrief] = []


class ProfileIn(BaseModel):
    """nickname: absent leaves it unchanged, null goes back to the account name.
    language: absent leaves it unchanged, null follows the device."""

    nickname: str | None = Field(default=None, max_length=200)
    character: str = Field(max_length=20)
    bandana: str = Field(max_length=20)
    accessory: str | None = Field(max_length=20)
    background: str = Field(max_length=30)
    language: Language | None = None

    @field_validator("nickname")
    @classmethod
    def _nickname(cls, v: str | None) -> str | None:
        if v is None:
            return None
        v = one_line(v)
        if not 1 <= len(v) <= 40:
            raise ValueError("nickname must be 1 to 40 characters")
        if "@" in v:
            raise ValueError("nickname cannot hold an @: others would read it as an e-mail address")
        return v
