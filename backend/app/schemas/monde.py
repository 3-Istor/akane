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
    answer: str | None = Field(default=None, max_length=40)


class StepOut(BaseModel):
    ok: bool
    reply: list[dict]
    answer: str | None  # the right option once found, or after two wrong tries
    next: str | None  # the next step of the quest, None once it is done
    done: bool
