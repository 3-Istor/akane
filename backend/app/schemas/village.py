from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

# Fields named *_fr carry the text in the language of the request (see schemas/profile.py).

IdeaStatus = Literal["nouvelle", "prevue", "faite", "pas_pour_nous"]
IdeaCategory = Literal["idee", "souci", "contenu", "autre"]
IdeaMood = Literal["joie", "bof", "gene", "coeur"]

MESSAGE_MAX = 500
IDEA_MAX = 1000


class AvatarOut(BaseModel):
    character: str
    bandana: str
    accessory: str | None
    background: str


class PersonOut(BaseModel):
    """What anyone may see of a learner: id, public name (None: no usable name) and avatar."""

    id: int
    name: str | None
    avatar: AvatarOut


class SealOut(BaseModel):
    key: str
    kanji: str
    title_fr: str


class EarnedSealOut(SealOut):
    unlocked_at: datetime


class LearnerOut(PersonOut):
    me: bool
    since: datetime
    seals: int
    recent_seals: list[SealOut]
    last_active: datetime | None


class ReactionCount(BaseModel):
    reaction: str
    count: int
    mine: bool


class StoryBrief(BaseModel):
    slug: str
    title_jp: str
    title_fr: str


class ActivityOut(BaseModel):
    id: str  # 'achievement:<id>', 'story:<id>' or 'session:<id>'
    kind: Literal["achievement", "story", "session"]
    user_id: int
    at: datetime
    achievement: SealOut | None = None
    story: StoryBrief | None = None
    reactions: list[ReactionCount] = []


class VillageOut(BaseModel):
    me: int
    learners: list[LearnerOut]
    activity: list[ActivityOut]


class VillagerOut(BaseModel):
    """A learner's card. Never their mistakes, reviews, retention or lookups."""

    id: int
    name: str | None
    me: bool
    avatar: AvatarOut
    since: datetime
    sessions: int
    stories_read: int
    words_retained: int
    achievements: list[EarnedSealOut]
    companions: list[str]
    activity: list[ActivityOut]


class ReactionIn(BaseModel):
    target: str = Field(max_length=40)
    reaction: str = Field(max_length=20)


class ReactionsOut(BaseModel):
    target: str
    reactions: list[ReactionCount]


class MessageIn(BaseModel):
    body: str = Field(default="", max_length=2000)  # checked again once cleaned (500)
    sticker: str | None = Field(default=None, max_length=40)


class MessageOut(BaseModel):
    id: int
    author: PersonOut
    body: str
    sticker: str | None
    created_at: datetime
    mine: bool
    can_delete: bool


class PlaceOut(BaseModel):
    messages: list[MessageOut]
    deleted: list[int]
    cursor: datetime  # pass it back as `since` to learn which messages were deleted meanwhile


class IdeaIn(BaseModel):
    body: str = Field(max_length=4000)
    category: IdeaCategory | None = None
    mood: IdeaMood | None = None
    screen: str | None = Field(default=None, max_length=40, pattern=r"^[a-zA-Z0-9_-]+$")


class IdeaStatusIn(BaseModel):
    status: IdeaStatus


class IdeaOut(BaseModel):
    id: int
    author: PersonOut
    body: str
    category: str | None
    mood: str | None
    screen: str | None  # for the author and the admins only
    status: str
    votes: int
    voted: bool
    mine: bool
    can_delete: bool
    created_at: datetime


class IdeasOut(BaseModel):
    ideas: list[IdeaOut]
    is_admin: bool
