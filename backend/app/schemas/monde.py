from typing import Any, Literal

from pydantic import BaseModel, Field


class PositionIn(BaseModel):
    zone: str = Field(min_length=1, max_length=40)
    x: int = Field(ge=0, le=200)
    y: int = Field(ge=0, le=200)
    facing: Literal["n", "s", "e", "w"] = "s"


class PositionOut(BaseModel):
    zone: str
    x: int
    y: int
    facing: str


class StepIn(BaseModel):
    # choose: an option id; read: an arrow id; listen: an object id; build: the sentence put together;
    # pick and give: {object id: count}; place: {layout: [{id, x, y, rot}], piece: id}; talk and go: nothing.
    answer: str | dict[str, Any] | None = None

    def model_post_init(self, __context) -> None:
        if isinstance(self.answer, str) and len(self.answer) > 80:
            raise ValueError("answer too long")
        if isinstance(self.answer, dict) and len(self.answer) > 12:
            raise ValueError("too many objects")
        layout = self.answer.get("layout") if isinstance(self.answer, dict) else None
        if isinstance(layout, list) and len(layout) > 80:
            raise ValueError("too many pieces")


class StepOut(BaseModel):
    ok: bool
    reply: list[dict]
    answer: str | dict | None  # the right answer once found, or after two misses
    miss: str | None = None  # option, arrow, obj, count, sentence, elsewhere
    next: str | None  # the next step of the quest, None once it is done
    done: bool
    granted: list[dict] = []  # objects the step gave (the apples picked)
    rewards: list[dict] = []  # the quest's rewards, once, when it is done
    inventory: list[dict] = []
    offer: list[dict] = []  # new words met in the quest, not in the reviews yet
    flags: list[str] = []
    house: dict | None = None  # the house's pieces when the step gave or placed some


class WordsIn(BaseModel):
    slugs: list[str] = Field(min_length=1, max_length=10)


class DebugItemIn(BaseModel):
    item: str = Field(min_length=1, max_length=40)


class PieceIn(BaseModel):
    id: int
    x: int = Field(ge=0, le=40)
    y: int = Field(ge=0, le=40)
    rot: int = Field(default=0, ge=0, le=3)


class HouseIn(BaseModel):
    """The whole layout of the room: the pieces placed (world_items ids); every other one goes back to the bag."""
    pieces: list[PieceIn] = Field(max_length=80)


class EmoteIn(BaseModel):
    emote: Literal["wave", "bow", "heart", "laugh", "surprise", "sleepy"]


class WorldSettingsIn(BaseModel):
    """"Voyager discrètement" (invisible to others, who stay visible to you) and the house open to visits."""
    hidden: bool | None = None
    house_public: bool | None = None


class WorldSettingsOut(BaseModel):
    hidden: bool
    house_public: bool


class SecretIn(BaseModel):
    """Where the app stands when the learner touched the secret's prop or inhabitant (taken when reachable)."""
    zone: str | None = Field(default=None, max_length=40)
    x: int | None = Field(default=None, ge=0, le=200)
    y: int | None = Field(default=None, ge=0, le=200)
