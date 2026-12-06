"""GET /api/home (app/services/home.py): what Home shows on its first load, in one answer."""
from pydantic import BaseModel

from app.schemas.calendrier import CalendarOut
from app.schemas.learning import MeOut, StoryBrief, WeekOut
from app.schemas.night import NightPlanStatus
from app.schemas.profile import AchievementBrief
from app.schemas.scenes import Suggestion as SceneSuggestion
from app.schemas.suggestions import SuggestionOut
from app.schemas.vigil import VigilOut


class HomeProfile(BaseModel):
    nickname: str | None
    display_name: str
    character: str
    bandana: str
    bandana_hex: str | None
    accessory: str | None
    background: str


class HomeRetained(BaseModel):
    words: int  # mots retenus: meaning cards solid (app/services/retained.py)
    readings: int  # lectures retenues
    words_on_way: int  # en route


class HomeSession(BaseModel):
    reviews: int
    readings: int
    fresh: int
    story: StoryBrief | None
    completed_today: bool


class HomeOut(BaseModel):
    v: int
    user: int  # the learner's own id: the device keeps one answer per learner
    day: str  # the Paris day the answer is for (YYYY-MM-DD)
    me: MeOut
    profile: HomeProfile
    unlocked: list[AchievementBrief] = []
    retained: HomeRetained
    week: WeekOut
    session: HomeSession | None  # None while the placement test waits
    night: NightPlanStatus | None  # only for a learner an admin chose
    scene: SceneSuggestion | None  # only with `speaking` on
    vigil: VigilOut | None  # once the day's session is done
    next: list[SuggestionOut] | None  # "Et maintenant ?", once the day's session is done
    kana: dict | None = None  # le chemin des kana, only for a learner on it (kana_path.home_part)
    calendar: CalendarOut | None = None  # le calendrier d'Akane; None outside the years calendrier.json holds
