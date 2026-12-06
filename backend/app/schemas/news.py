"""GET /api/news, POST /api/news/seen (app/services/news.py)."""
from typing import Literal

from pydantic import BaseModel


class NewsEntryOut(BaseModel):
    id: str
    date: str  # YYYY-MM-DD
    version: str  # X.Y.Z
    kind: Literal["nouveau", "a_tester", "correction", "japon"]
    title_fr: str  # in the request's language, French as fallback (the _fr names stay)
    text_fr: str
    link: str | None  # an app route to try it
    labo: str | None  # a Labo switch to offer
    action: str | None  # an offer of the app's registry (lib/news.js)
    new: bool  # not seen yet by this learner


class NewsOut(BaseModel):
    entries: list[NewsEntryOut]
    unseen: int


class NewsSeenOut(BaseModel):
    unseen: int
