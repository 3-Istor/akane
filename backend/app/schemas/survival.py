from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.services.text import one_line


class SurvivalWord(BaseModel):
    slug: str
    jp: str
    reading: str
    meaning_fr: str  # in the language of the request
    example_jp: str | None
    example_fr: str | None
    in_game: bool  # shown as such in the game's Japanese interface
    first_night: bool  # in the first kit (the first night)
    in_reviews: bool  # the learner has a meaning card for it


class SurvivalGroup(BaseModel):
    id: str
    name: str
    jp: str
    words: list[SurvivalWord]


class SurvivalOut(BaseModel):
    on: bool  # the Labo flag `survival`: when off, the screen says so and nothing can be added
    slug: str
    title: str
    groups: list[SurvivalGroup]
    total: int
    added: int


class AddWordsIn(BaseModel):
    slugs: list[str] = Field(min_length=1, max_length=100)


class AddWordsOut(BaseModel):
    added: int


class LogIn(BaseModel):
    words: list[str] = Field(min_length=1, max_length=3)
    note: str = Field(default="", max_length=200)

    @field_validator("words")
    @classmethod
    def _words(cls, value):
        out = [one_line(w) for w in value]
        if any(not w or len(w) > 20 for w in out):
            raise ValueError("each word is 1 to 20 characters")
        return out

    @field_validator("note")
    @classmethod
    def _note(cls, value):
        return one_line(value)


class LogMatch(BaseModel):
    slug: str
    jp: str
    reading: str
    meaning_fr: str


class LogWord(BaseModel):
    text: str
    match: LogMatch | None


class LogEntry(BaseModel):
    id: int
    words: list[LogWord]
    note: str
    created_at: datetime


class LogOut(BaseModel):
    entries: list[LogEntry]
