from typing import Literal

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
    # pick and give: {object id: count}; talk and go: nothing (or the place one reached).
    answer: str | dict[str, int] | None = None

    def model_post_init(self, __context) -> None:
        if isinstance(self.answer, str) and len(self.answer) > 80:
            raise ValueError("answer too long")
        if isinstance(self.answer, dict) and len(self.answer) > 12:
            raise ValueError("too many objects")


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


class WordsIn(BaseModel):
    slugs: list[str] = Field(min_length=1, max_length=10)


class DebugItemIn(BaseModel):
    item: str = Field(min_length=1, max_length=40)
