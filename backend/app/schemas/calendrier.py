"""Le calendrier d'Akane: GET /api/calendar, GET /api/calendar/{key}, and the `calendar` of GET /api/home."""
from pydantic import BaseModel


class SekkiOut(BaseModel):
    id: str
    jp: str
    reading: str
    name: str


class KoOut(BaseModel):
    n: int
    jp: str
    reading: str
    name: str
    start: str
    end: str


class Greeting(BaseModel):
    jp: str
    text: str  # may hold {name}, the learner's public name, filled in by the app


class EventOut(BaseModel):
    id: str
    kind: str  # festival | season
    jp: str
    reading: str
    name: str
    start: str
    end: str
    day: str
    greeting: Greeting | None  # on the event's own day only, with the decor on
    backdrop: str | None  # A | B | C-hanami | C-momiji, None: the rule of the hour and season
    button: str  # branch | sun | window | lantern | suzu | taiko | mask
    branch: str | None


class CalendarOut(BaseModel):
    day: str
    season: str  # by the sekki: printemps from 立春, ete from 立夏, automne from 立秋, hiver from 立冬
    branch: str  # the session button's branch of this sekki
    sekki: SekkiOut
    ko: KoOut
    event: EventOut | None
    decor: bool  # the learner's "Décor des fêtes"


class Span(BaseModel):
    start: str
    end: str
    day: str


class Source(BaseModel):
    label: str
    url: str


class SheetWord(BaseModel):
    jp: str
    reading: str
    meaning: str
    slug: str | None  # an Akane word: the app draws its 🔊 when it has audio


class SheetOut(BaseModel):
    kind: str  # festival | season | almanac
    id: str
    jp: str
    reading: str
    name: str
    sekki: SekkiOut | None
    ko: KoOut | None
    dates: Span | None
    what: str
    how: str
    facts: list[str]
    words: list[SheetWord]
    sources: list[Source]
