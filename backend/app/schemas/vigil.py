from typing import Literal

from pydantic import BaseModel


class VigilWord(BaseModel):
    slug: str
    jp: str
    reading: str
    meaning_fr: str  # in the language of the request
    example_jp: str | None
    example_fr: str | None
    why: Literal["new", "missed"]


class VigilOut(BaseModel):
    available: bool
    # Why there is no vigil now: switched off, before 18:00 in Paris, the day's session not done,
    # nothing new or missed today, or already done tonight.
    reason: Literal["off", "too_early", "not_done", "nothing", "done"] | None
    words: list[VigilWord]
    # Last night's words, for the wake-up before today's session (until it is done).
    morning: list[VigilWord]
