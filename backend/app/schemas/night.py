"""La boucle de nuit: the plan the night agent writes (strict), and what the app serves from it."""
import re
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.content.dojo import CONTRASTS
from app.content.jlpt import SECTIONS
from app.services.text import CONTROL

MAX_FOCUS = 8
MAX_BLOCKS = 4
MAX_MESSAGE = 280
MAX_RATIONALE = 200
MAX_FINDINGS = 3
MAX_FINDING_ITEMS = 4
MAX_CLAIM = 140

# Le carnet de Kon: what a finding may say, a closed list. The item codes are the tags of Mon bilan
# (app/services/bilan.py TAGS); `weak_family` is a family or theme Mon bilan marks weak.
ITEM_CODES = ("leech", "confused", "looked_up", "sound_not_kanji", "slow", "golden")
FAMILY_CODE = "weak_family"
FINDING_CODES = ITEM_CODES + (FAMILY_CODE,)
_DIGIT = re.compile(r"[0-9０-９]")

FIXED_BLOCKS = ("focus_reviews", "kon_learns")
BLOCK = re.compile(
    r"^(?:focus_reviews|kon_learns"
    rf"|dojo_contrast:(?:{'|'.join(CONTRASTS)})"
    rf"|jlpt_drill:(?:{'|'.join(SECTIONS)})"
    r"|story:[a-z0-9][a-z0-9-]{0,79})$"
)

# Markup and addresses never reach a learner's screen: tags, links in any common form, bare domains.
_BLOCK_TAG = re.compile(r"(?is)<(script|style)\b.*?(</\1\s*>|$)")
_TAG = re.compile(r"</?[a-zA-Z!?][^<>]*(?:>|$)")
_MD_LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
_URL = re.compile(
    r"(?i)(?:\b(?:https?|ftp|javascript|data|mailto|file):\S*"
    r"|\bwww\.\S+"
    r"|\b[\w-]+(?:\.[\w-]+)*\.(?:com|net|org|fr|io|jp|ai|dev|app|co|ly|me|info|xyz|ru|cn|gg|tv|site|link)\b\S*)"
)
_SPACE_BEFORE_PUNCT = re.compile(r"\s+([,.])")  # French keeps its space before ! ? ; :


def plain(text: str) -> str:
    """Plain text for a learner: no tags, links or addresses, no control characters, no em dash, one line."""
    text = _MD_LINK.sub(r"\1", text or "")
    text = _BLOCK_TAG.sub(" ", text)
    previous = None
    while previous != text:  # "<scr<b>ipt>" must not grow back into a tag
        previous, text = text, _TAG.sub(" ", text)
    text = _URL.sub(" ", text)
    # A lone < or > stays readable ("stabilité < 5 j") without ever reading as markup.
    text = text.replace("<", "‹").replace(">", "›").replace("—", ", ").replace("`", "")
    text = " ".join(CONTROL.sub("", text).split())
    text = _SPACE_BEFORE_PUNCT.sub(r"\1", text)
    return re.sub(r"(,\s*){2,}", ", ", text).strip(" ,")


class FindingIn(BaseModel):
    """One thing Kon noticed, as a code of Mon bilan on some of the learner's words (or a weak family). The server
    checks that every item carries that flag and computes the numbers shown itself: the claims are one short
    sentence of tone, with no number."""

    model_config = ConfigDict(extra="forbid", strict=True)

    code: str = Field(description="leech | confused | looked_up | sound_not_kanji | slow | golden | weak_family")
    item_ids: list[int] = Field(default_factory=list, max_length=MAX_FINDING_ITEMS,
                                description="1 to 4 item ids carrying that flag (weak_family: 0 to 4 of its words)")
    family: str | None = Field(default=None, max_length=40, pattern=r"^[a-z0-9][a-z0-9_-]*$",
                               description="weak_family only: the family id from bilan.weak (f)")
    claim_fr: str = Field(min_length=1, max_length=MAX_CLAIM,
                          description="One short sentence in French, tutoiement, no number, no word not in item_ids")
    claim_en: str = Field(min_length=1, max_length=MAX_CLAIM, description="The same sentence in English")

    @field_validator("code")
    @classmethod
    def _known_code(cls, value: str) -> str:
        if value not in FINDING_CODES:
            raise ValueError(f"unknown finding code {value[:40]!r}: one of {', '.join(FINDING_CODES)}")
        return value

    @field_validator("item_ids")
    @classmethod
    def _ids(cls, value: list[int]) -> list[int]:
        if len(set(value)) != len(value):
            raise ValueError("item_ids of a finding must not repeat")
        if any(i <= 0 for i in value):
            raise ValueError("item_ids are positive ids")
        return value

    @field_validator("claim_fr", "claim_en")
    @classmethod
    def _claim(cls, value: str) -> str:
        cleaned = plain(value)
        if not cleaned:
            raise ValueError("the claim is empty once markup and links are removed")
        if _DIGIT.search(cleaned):
            raise ValueError("a claim carries no number: the app shows the numbers it computes itself")
        return cleaned

    @model_validator(mode="after")
    def _shape(self) -> "FindingIn":
        if self.code == FAMILY_CODE:
            if not self.family:
                raise ValueError("a weak_family finding names its family (bilan.weak f)")
        else:
            if self.family is not None:
                raise ValueError("only a weak_family finding names a family")
            if not self.item_ids:
                raise ValueError(f"a {self.code} finding names 1 to {MAX_FINDING_ITEMS} item ids")
        return self


class PlanIn(BaseModel):
    """What save_plan accepts. Ids and slugs are checked against the content and the learner's cards by
    services/night.save_plan; the shapes are checked here."""

    model_config = ConfigDict(extra="forbid", strict=True)

    focus_item_ids: list[int] = Field(default_factory=list, max_length=MAX_FOCUS,
                                      description="Up to 8 item ids from the digest (cards or new candidates)")
    story_slug: str | None = Field(default=None, max_length=80, pattern=r"^[a-z0-9][a-z0-9-]*$",
                                   description="An unread story slug from the digest, optional")
    blocks: list[str] = Field(min_length=1, max_length=MAX_BLOCKS,
                              description="1 to 4 ordered blocks: focus_reviews, kon_learns, dojo_contrast:<contrast>, "
                                          "jlpt_drill:<vocab|grammar|reading>, story:<slug>")
    message_fr: str = Field(min_length=1, max_length=MAX_MESSAGE, description="Kon's message in French, plain text")
    message_en: str = Field(min_length=1, max_length=MAX_MESSAGE, description="Kon's message in English, plain text")
    rationale: str = Field(default="", max_length=MAX_RATIONALE, description="One line for the admin")
    findings: list[FindingIn] = Field(default_factory=list, max_length=MAX_FINDINGS,
                                      description="1 to 3 things you noticed, each a code of Mon bilan on the "
                                                  "learner's items; the learner sees them in Le carnet de Kon")

    @model_validator(mode="before")
    @classmethod
    def _known_fields(cls, data):
        # extra="forbid" alone says "Extra inputs are not permitted": an agent then guesses another name, or drops
        # the field (a night run sent focus, then focus_ids, then no focus at all).
        if isinstance(data, dict):
            unknown = sorted(set(data) - set(cls.model_fields))
            if unknown:
                raise ValueError(f"unknown plan fields {unknown}; the plan's fields are {list(cls.model_fields)}")
        return data

    @field_validator("focus_item_ids")
    @classmethod
    def _unique_ids(cls, value: list[int]) -> list[int]:
        if len(set(value)) != len(value):
            raise ValueError("focus_item_ids must not repeat")
        if any(i <= 0 for i in value):
            raise ValueError("focus_item_ids are positive ids")
        return value

    @field_validator("blocks")
    @classmethod
    def _known_blocks(cls, value: list[str]) -> list[str]:
        for block in value:
            if not BLOCK.match(block):
                raise ValueError(f"unknown block {block[:40]!r}")
        if len(set(value)) != len(value):
            raise ValueError("blocks must not repeat")
        return value

    @field_validator("findings")
    @classmethod
    def _distinct_findings(cls, value: list[FindingIn]) -> list[FindingIn]:
        keys = [(f.code, f.family, tuple(sorted(f.item_ids))) for f in value]
        if len(set(keys)) != len(keys):
            raise ValueError("findings must not repeat")
        return value

    @field_validator("message_fr", "message_en", "rationale")
    @classmethod
    def _plain(cls, value: str, info) -> str:
        cleaned = plain(value)
        if info.field_name != "rationale" and not cleaned:
            raise ValueError("the message is empty once markup and links are removed")
        return cleaned


class PlanBlock(BaseModel):
    id: str
    kind: str  # focus_reviews | kon_learns | dojo_contrast | jlpt_drill | story
    arg: str | None = None
    href: str
    title_jp: str | None = None  # the story's title, for a story block


class PlanFocus(BaseModel):
    id: int
    jp: str
    reading: str


class NightPlanOut(BaseModel):
    day: date
    message: str
    blocks: list[PlanBlock]
    focus: list[PlanFocus]
    findings: int = 0  # how many things Kon noticed (shown in Le carnet de Kon)


class NightPlanStatus(BaseModel):
    """GET /api/night-plan: whether a plan is prepared for this learner, and today's plan if there is one."""

    selected: bool  # chosen by an admin
    opted_out: bool  # the learner switched the Labo flag night_plan off
    plan: NightPlanOut | None = None
    # Le petit plus de Kon's answers today (None with kon_extra off): Home offers it once the session is done, until 1.
    extra_answers_today: int | None = None


class AdminNightUser(BaseModel):
    id: int
    name: str
    ai_plan: bool
    opted_out: bool
    plans: int  # plans stored over the last 30 days
    followed: int  # of those, followed
    avg_tokens: int | None  # estimated tokens per night, from the stored plans
    last_day: date | None = None
    last_rationale: str | None = None


class AdminNightOut(BaseModel):
    users: list[AdminNightUser]
    total_tokens_per_night: int


class AdminNightIn(BaseModel):
    ai_plan: bool


# ------------------------------------------------------------------ traces and evaluation (admins)

class OutcomeCount(BaseModel):
    n: int  # cards reviewed in the window (first review of each)
    ok: int  # of those, passed (rating 2 to 4)
    rate: float | None = None  # ok / n, None when n is 0


class OutcomeStory(BaseModel):
    slug: str
    read: bool


class PlanOutcome(BaseModel):
    complete: bool  # the window (the plan's day and the days after it) is over
    followed: bool | None = None  # None for a plan whose day is not over
    seen: bool | None = None
    session_done: bool | None = None
    focus: OutcomeCount
    others: OutcomeCount
    wrong_before: int  # wrong typed readings on the focus items, before the plan's day
    wrong_after: int  # and from it
    story: OutcomeStory | None = None


class NightEvalVersion(BaseModel):
    prompt_version: str  # "?" when unknown
    plans: int
    complete: int  # the totals below count only these
    followed: int
    followed_rate: float | None = None
    focus_n: int
    focus_ok: int
    focus_rate: float | None = None
    others_n: int
    others_ok: int
    others_rate: float | None = None
    story_planned: int
    story_read: int
    wrong_before: int
    wrong_after: int
    findings: int = 0  # findings shown in the complete plans (Le carnet de Kon)
    disagree: int = 0  # of those, "Ça ne me parle pas"


class NightEvalPlan(PlanOutcome):
    plan_id: int
    user_id: int
    name: str
    day: date
    prompt_version: str
    model: str | None = None
    est_tokens: int
    blocks: list[str]
    focus_count: int


class NightEvalOut(BaseModel):
    since: date
    outcome_days: int
    versions: list[NightEvalVersion]
    plans: list[NightEvalPlan]


class NightTraceOut(BaseModel):
    id: int
    user_id: int
    day: date
    digest_at: datetime
    saved_at: datetime | None = None
    prompt_version: str | None = None
    model: str | None = None
    est_tokens: int | None = None
    digest: dict | None = None
    plan: dict | None = None
    superseded: bool
    outcome: PlanOutcome | None = None
    feedback: dict | None = None  # {findings, disagree: [{index, code}], extra: {n, ok}} (Le carnet de Kon)


class NightTracesOut(BaseModel):
    since: date
    outcome_days: int
    retention_days: int
    truncated: bool
    traces: list[NightTraceOut]
