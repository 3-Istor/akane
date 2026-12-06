"""L'atelier des composants (app/services/atelier.py). Texts come in the language of the request."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

Kind = Literal["lesson", "review"]


class AtelierTrap(BaseModel):
    kind: Literal["sound", "drift", "lookalike"]
    with_: str | None = Field(default=None, alias="with", serialization_alias="with")
    text: str

    model_config = {"populate_by_name": True}


class AtelierComponent(BaseModel):
    char: str
    keyword: str
    from_: str | None = Field(default=None, alias="from", serialization_alias="from")  # its full form: 水 for 氵
    origin: str | None
    trick: str | None = None  # an original memory trick, shown as an "astuce", never as history
    traps: list[AtelierTrap]
    palier: int | None
    count: int  # kanji of Akane's words it is a part of

    model_config = {"populate_by_name": True}


class AtelierPart(BaseModel):
    char: str
    keyword: str
    phonetic: bool
    focus: bool  # the component of the lesson


class AtelierWord(BaseModel):
    slug: str
    jp: str
    reading: str
    meaning: str


class AtelierKanji(BaseModel):
    char: str
    meaning: str
    strokes: list[str]
    highlight: list[int] | None  # indices of the component's strokes (KanjiVG), else None: a plain highlight
    phonetic: bool  # the component is this kanji's sound element
    known: bool  # a word with it has its meaning card
    parts: list[AtelierPart]
    word: AtelierWord | None
    story: str | None = None  # Akane's memory story (component analysis), an "astuce"
    own_story: str | None = None  # the learner's own, shown instead; private


class AtelierChoice(BaseModel):
    id: str
    label: str


class AtelierQuestion(BaseModel):
    id: str
    kind: Literal["spot", "guess", "match"]
    prompt: str
    keyword: str | None = None
    parts: list[AtelierPart] | None = None
    choices: list[AtelierChoice]


class AtelierRound(BaseModel):
    component: AtelierComponent
    kind: Kind
    seed: str
    learned: bool
    kanji: list[AtelierKanji]
    questions: list[AtelierQuestion]


class AtelierTodayOut(BaseModel):
    round: AtelierRound | None


class AtelierRow(BaseModel):
    char: str
    keyword: str
    from_: str | None = Field(default=None, alias="from", serialization_alias="from")
    count: int
    learned: bool
    step: int | None
    due: datetime | None
    due_now: bool

    model_config = {"populate_by_name": True}


class AtelierPalier(BaseModel):
    n: int
    components: list[AtelierRow]
    learned: int
    total: int


class AtelierNext(BaseModel):
    component: str
    kind: Kind


class AtelierOut(BaseModel):
    paliers: list[AtelierPalier]
    next: str | None  # the next lesson of the path
    due: int
    learned: int
    total: int
    today: AtelierNext | None  # what the session would offer (a review due first)


Seed = Field(min_length=1, max_length=40, pattern=r"^[0-9A-Za-z:_-]+$")


class AtelierCheckIn(BaseModel):
    component: str = Field(min_length=1, max_length=4)
    seed: str = Seed
    kind: Kind
    id: str = Field(min_length=1, max_length=20)
    choice: str = Field(min_length=1, max_length=8)


class AtelierWhy(BaseModel):
    char: str
    meaning: str
    verdict: Literal["clear", "sound", "opaque", "plain", "spot", "match"]
    parts: list[AtelierPart]


class AtelierCheckOut(BaseModel):
    ok: bool
    answer: str
    why: AtelierWhy


class AtelierAnswer(BaseModel):
    id: str = Field(min_length=1, max_length=20)
    choice: str = Field(min_length=1, max_length=8)


class AtelierRoundIn(BaseModel):
    component: str = Field(min_length=1, max_length=4)
    seed: str = Seed
    kind: Kind
    source: Literal["session", "practice"]
    answers: list[AtelierAnswer] = Field(min_length=1, max_length=8)


class AtelierResultOut(BaseModel):
    correct: int
    total: int
    step: int
    interval_days: int
    due: datetime


class AtelierLaterIn(BaseModel):
    component: str = Field(min_length=1, max_length=4)


class AtelierStoryIn(BaseModel):
    text: str = Field(max_length=400)  # spaces folded by the server, then 200 characters at most


class AtelierStoryOut(BaseModel):
    kanji: str
    own_story: str | None
