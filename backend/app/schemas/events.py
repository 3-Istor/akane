import json
from typing import Literal

from pydantic import BaseModel, Field, field_validator

EventName = Literal[
    "screen_view", "lab_open", "lab_try", "lab_vote", "lab_toggle", "audio_play", "hint_shown", "golden_error",
    "jlpt_test", "jlpt_drill",
    "furigana_peek", "pretest_done", "quiz_done", "mystery_seen", "mystery_found",
    "place_post", "village_react", "idea_post",
    "kon_lesson", "vigil_done", "vigil_wake", "survival_add", "expedition_log",
    "night_plan_seen", "night_plan_block", "night_plan_start",
    "carnet_open", "kon_extra_start", "kon_extra_done",
    "kanji_open", "kanji_trace", "kanji_guess",
    "writing_open", "writing_done", "writing_slot",
    "twins_open", "twins_round",
    "atelier_open", "atelier_round",
    "scene_rate", "scene_claude",
    "suggestion_shown", "suggestion_click", "suggestion_dismiss",
    "bilan_open", "bilan_export",
    "monde_open", "monde_step",
    "kana_open",
    # Field measures of the learner's device (lib/rum.js) and the steps after the session's cards.
    "perf", "session_step",
]
# Written by the server only (judged or checked there), never accepted from POST /api/events: Le carnet de Kon's
# "Ça ne me parle pas" on a finding, each answer of Le petit plus de Kon, and the session's writing slot closed for
# the day (Écrire, le parcours).
SERVER_EVENTS = ("night_finding_disagree", "kon_extra_answer", "writing_slot_close")
# The test switches and their defaults.
FLAGS = {
    "golden": True, "hint": True, "jlpt": True, "furigana_fade": True, "story_quiz": True, "mystery": True,
    "ear_dojo": True, "kon_learns": True, "vigil": True, "survival": True, "night_plan": True,
    "kanji": True, "writing": True, "twins": True, "speaking": True, "monde": True,
    "kon_notebook": True, "kon_extra": True, "episodes": True, "atelier": True,
    # Not a Labo test: Réglages "Décor des fêtes" (le calendrier d'Akane), the festivals' decor on Home.
    "fete_decor": True,
}
RETENTION_DAYS = 180
MAX_PROPS_BYTES = 1024
MAX_BATCH = 20


def props_size(props: dict) -> int:
    return len(json.dumps(props, ensure_ascii=False).encode("utf-8"))


class EventIn(BaseModel):
    name: EventName
    feature: str | None = Field(default=None, min_length=1, max_length=40, pattern=r"^[a-z0-9_]+$")
    props: dict | None = None

    @field_validator("props")
    @classmethod
    def _small(cls, value):
        if value is not None and props_size(value) > MAX_PROPS_BYTES:
            raise ValueError("props are limited to 1 KB")
        return value


class EventsIn(BaseModel):
    events: list[EventIn] = Field(min_length=1, max_length=MAX_BATCH)


class UserUsage(BaseModel):
    id: int
    name: str
    active_days: int
    reviews: int
    retention: float | None
    retained_words: int  # meaning cards solid (app/services/retained.py)
    retained_readings: int = 0  # reading cards solid, shown apart
    events: dict[str, int]


class VoteCount(BaseModel):
    like: int
    bof: int


class UsageOut(BaseModel):
    days: int
    users: list[UserUsage]
    votes: dict[str, VoteCount]
