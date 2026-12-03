from typing import Literal

from pydantic import BaseModel, Field

Rating = Literal["easy", "hesitated", "stuck"]
Mode = Literal["tiles", "typing"]


class TokenOut(BaseModel):
    t: str
    r: str | None = None
    alt: list[str] | None = None


class CueOut(BaseModel):
    segments: list[TokenOut]
    translation: str


class KeyWord(BaseModel):
    slug: str
    jp: str
    reading: str
    meaning_fr: str  # in the language of the request


class StoryRef(BaseModel):
    slug: str
    title: str


class TaskOut(BaseModel):
    id: str
    prompt: str
    cue: CueOut | None
    answers: list[list[TokenOut]]  # the first one is the model
    distractors: list[TokenOut]
    words: list[KeyWord]
    note: str | None
    last: Rating | None  # the learner's last self-rating
    tries: int


class SceneSummary(BaseModel):
    slug: str
    icon: str
    jp: str
    title: str
    place: str
    tasks: int
    done: int  # tasks rated at least once
    stuck: int  # tasks whose last rating is "stuck"
    stories: list[StoryRef]


class Suggestion(BaseModel):
    scene: str
    title: str
    story_slug: str
    story_title: str


class ScenesOut(BaseModel):
    on: bool  # the Labo flag `speaking`
    scenes: list[SceneSummary]
    suggestion: Suggestion | None


class SceneOut(SceneSummary):
    on: bool
    role: str
    tip: str
    items: list[TaskOut]  # hard ones first


class RatingIn(BaseModel):
    task: str = Field(min_length=1, max_length=40)
    rating: Rating
    correct: bool | None = None
    mode: Mode = "tiles"


class RatingOut(BaseModel):
    task: str
    rating: Rating
    tries: int


class ClaudeOut(BaseModel):
    prompt: str
    web_url: str
    app_url: str
    level: str
    words: int
