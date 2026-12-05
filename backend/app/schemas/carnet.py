"""Le carnet de Kon and Le petit plus de Kon (app/services/carnet.py, kon_extra.py)."""
from datetime import date

from pydantic import BaseModel, Field

from app.schemas.night import OutcomeCount, OutcomeStory, PlanBlock


class FindingWord(BaseModel):
    id: int
    slug: str
    jp: str
    reading: str
    meaning: str | None = None
    # The numbers the server counted when the plan was saved, by code (never the agent's):
    lapses: int | None = None  # leech
    again: int | None = None  # leech
    wrong: int | None = None  # confused: wrong typed readings
    with_: list[dict] | None = Field(default=None, alias="with")  # confused: the look-alikes [{id, slug, jp, reading, meaning}]
    n: int | None = None  # looked_up: lookups in stories in 14 days; golden: wrong while sure
    traces: list[dict] | None = None  # sound_not_kanji: [{code, n?}]
    kind: str | None = None  # slow: meaning | reading
    ms: int | None = None  # slow: median time of right answers
    usual: int | None = None  # slow: the learner's own median for that kind

    model_config = {"populate_by_name": True, "serialize_by_alias": True}


class FindingOut(BaseModel):
    index: int
    code: str
    family: str | None = None
    claim: str  # the agent's sentence of tone, in the learner's language
    items: list[FindingWord]
    family_evidence: dict | None = None  # weak_family: {family, kind, words, solid, reviews, again, again_rate, lookups}
    disagreed: bool


class FocusWord(BaseModel):
    id: int
    slug: str
    jp: str
    reading: str
    state: str  # due (opens the session) | new (first among new words) | later (not due: never brought forward)


class CarnetToday(BaseModel):
    day: date
    message: str
    blocks: list[PlanBlock]
    focus: list[FocusWord]
    findings: list[FindingOut]


class CarnetYesterday(BaseModel):
    day: date
    followed: bool | None = None
    seen: bool | None = None
    session_done: bool | None = None
    focus: OutcomeCount
    others: OutcomeCount
    story: OutcomeStory | None = None
    complete: bool
    focus_count: int


class HistoryFinding(BaseModel):
    code: str | None = None
    family: str | None = None
    words: list[str]


class HistoryDay(BaseModel):
    day: date
    followed: bool
    session_done: bool
    findings: list[HistoryFinding]


class Recurring(BaseModel):
    code: str
    label: str  # the word (jp), or the family id for weak_family
    slug: str | None = None
    n: int  # nights it was noticed in the last 14 days
    last: date
    today: bool


class CarnetExtra(BaseModel):
    answered_today: int


class CarnetOut(BaseModel):
    selected: bool
    opted_out: bool
    today: CarnetToday | None = None
    yesterday: CarnetYesterday | None = None
    unknowns: list[str] = []  # outside | no_plan | no_findings | few_reviews | once_a_night
    history: list[HistoryDay] = []
    recurring: list[Recurring] = []
    extra: CarnetExtra | None = None  # with kon_extra on


class DisagreeIn(BaseModel):
    day: date
    index: int = Field(ge=0, le=9)


class DisagreeOut(BaseModel):
    day: date
    index: int
    disagreed: bool


class ExtraChoice(BaseModel):
    value: str
    label: str


class ExtraItem(BaseModel):
    key: str  # "<form>:<item id>"
    form: str  # reading | meaning | listen | sentence
    item_id: int
    prompt: dict
    choices: list[ExtraChoice]


class ExtraWord(BaseModel):
    id: int
    slug: str
    jp: str
    reading: str
    meaning: str | None = None
    due: date | None = None  # the Paris day its real review stays planned (meaning card), untouched here


class ExtraOut(BaseModel):
    available: bool
    reason: str | None = None  # no_plan | session | few
    items: list[ExtraItem]
    words: list[ExtraWord]
    answered_today: int


class ExtraAnswerIn(BaseModel):
    key: str = Field(min_length=3, max_length=40, pattern=r"^[a-z]+:\d+$")
    answer: str = Field(max_length=40)


class ExtraAnswerOut(BaseModel):
    key: str
    ok: bool
    verdict: str  # correct | close | wrong
    right: str
    right_label: str
    reading: str
