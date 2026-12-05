"""Temps passé: active time per activity and Paris day (app/services/time_spent.py)."""
from datetime import date

from pydantic import BaseModel, Field

MAX_ENTRIES = 40


class TimeEntry(BaseModel):
    day: date
    # Any short name: an unknown one (a newer app than this server) counts as "other".
    activity: str = Field(min_length=1, max_length=20, pattern=r"^[a-z_]+$")
    seconds: int = Field(ge=0, le=86_400)


class TimeIn(BaseModel):
    entries: list[TimeEntry] = Field(min_length=1, max_length=MAX_ENTRIES)


class TimeDay(BaseModel):
    day: str
    total: int
    activities: dict[str, int]


class TimeRecorded(BaseModel):
    kept: int
    today: TimeDay
