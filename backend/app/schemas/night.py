"""La boucle de nuit: the plan the night agent writes (strict), and what the app serves from it."""
import re
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.content.dojo import CONTRASTS
from app.content.jlpt import SECTIONS
from app.services.text import CONTROL

MAX_FOCUS = 8
MAX_BLOCKS = 4
MAX_MESSAGE = 280
MAX_RATIONALE = 200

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


class NightPlanStatus(BaseModel):
    """GET /api/night-plan: whether a plan is prepared for this learner, and today's plan if there is one."""

    selected: bool  # chosen by an admin
    opted_out: bool  # the learner switched the Labo flag night_plan off
    plan: NightPlanOut | None = None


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


class NightTracesOut(BaseModel):
    since: date
    outcome_days: int
    retention_days: int
    truncated: bool
    traces: list[NightTraceOut]
