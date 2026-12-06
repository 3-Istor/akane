from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, StrictBool, field_validator

from app.schemas.profile import AchievementBrief
from app.schemas.events import FLAGS


class MeOut(BaseModel):
    display_name: str
    new_per_day: int
    reading_per_day: int
    placement_done: bool
    language: Literal["fr", "en"] | None = None  # the profile's choice; None: the device's
    is_admin: bool = False
    # La boucle de nuit: an admin chose this learner for a plan prepared at night (flag night_plan opts out).
    ai_plan: bool = False
    flags: dict[str, bool] = Field(default_factory=lambda: dict(FLAGS))
    # The soft sound effects (a profile setting, not a Labo test).
    sound_effects: bool = True
    # The day's due cards served at most (30, 60, 100; 0: no limit).
    session_due_cap: int = 60
    # Écrire, le parcours: minutes of handwriting offered in the day's session (0: never).
    writing_minutes: int = 15
    # Les nouveautés: entries of backend/content/news.json this learner has not seen yet (Home's line, Moi's entry).
    news_unseen: int = 0
    # Débutants (docs/superpowers/specs/2026-12-06-debutants-design.md): the level the learner gave ("zero", "hira",
    # "kana", "kanji", "n5".."n1"; an account from before reads "kana"), whether le chemin des kana is theirs,
    # whether "Où en es-tu ?" waits for an answer, whether the gentle offer to tell one's real level is shown, and
    # whether the hiragana are all read (always true off the path).
    kana_level: str | None = None
    kana_path: bool = False
    needs_onboarding: bool = False
    level_offer: bool = False
    hiragana_done: bool = True


class LevelIn(BaseModel):
    level: Literal["zero", "hira", "kana", "kanji", "n5", "n4", "n3", "n2", "n1"]


class LevelOfferIn(BaseModel):
    action: Literal["accept", "dismiss"]


class SettingsIn(BaseModel):
    """Each setting is optional: a missing one is left unchanged."""

    new_per_day: int | None = Field(default=None, ge=0, le=30)
    reading_per_day: int | None = Field(default=None, ge=0, le=20)
    # Test switches of the Labo; only the keys in schemas.events.FLAGS.
    flags: dict[str, StrictBool] | None = None
    sound_effects: StrictBool | None = None
    session_due_cap: Literal[30, 60, 100, 0] | None = None
    writing_minutes: Literal[0, 5, 10, 15] | None = None

    @field_validator("flags")
    @classmethod
    def _known_flags(cls, value):
        unknown = set(value or {}) - set(FLAGS)
        if unknown:
            raise ValueError(f"unknown flags: {sorted(unknown)}")
        return value


# Fields named *_fr carry the text in the language of the request (French when
# the English is missing), and `pos` is an English label in English.
class ItemOut(BaseModel):
    slug: str
    jp: str
    reading: str
    meaning_fr: str
    pos: str
    example_jp: str | None
    example_fr: str | None


CardKind = Literal["meaning", "reading"]
Verdict = Literal["correct", "close", "wrong"]


class CardOut(BaseModel):
    card_id: int
    kind: CardKind
    is_new: bool
    item: ItemOut
    intervals: dict[str, int]


class StoryBrief(BaseModel):
    slug: str
    title_jp: str
    title_fr: str
    theme: str
    # The mystery of the day's question, in the request's language; None when switched off or absent.
    mystery: str | None = None


class SessionOut(BaseModel):
    due: list[CardOut]
    new: list[CardOut]
    story: StoryBrief | None
    completed_today: bool
    # Cards answered today that the day's session does not serve again (the screen resumes after them).
    done_today: int = 0
    # The week as POST /api/session/complete gives it, once the day is recorded: the end screen on any device.
    week: "WeekOut | None" = None


class ReviewIn(BaseModel):
    card_id: int
    rating: int = Field(ge=1, le=4)
    duration_ms: int | None = Field(default=None, ge=0)
    # Typed reading (reading cards only); the server computes the verdict.
    typed: str | None = Field(default=None, min_length=1, max_length=40)
    # Golden error test: the learner said they were sure (reading cards only).
    confident: bool | None = None
    # Hint test: the first try, when a hint was shown and `typed` is the second.
    first_typed: str | None = Field(default=None, min_length=1, max_length=40)


class ReviewOut(BaseModel):
    card_id: int
    due: datetime
    became_solid: bool
    solid_count: int
    verdict: Verdict | None = None
    golden: bool = False
    unlocked: list[AchievementBrief] = []


class CheckIn(BaseModel):
    card_id: int
    typed: str = Field(min_length=1, max_length=40)


class CheckOut(BaseModel):
    verdict: Verdict
    hint: str | None = None  # a code (romaji, long_vowel, small_tsu, ...), never the reading


class WeekOut(BaseModel):
    days: list[bool]
    done: int
    goal: int
    unlocked: list[AchievementBrief] = []


SessionOut.model_rebuild()  # its `week` names WeekOut, defined above


class PlacementItemOut(BaseModel):
    slug: str
    jp: str
    reading: str


class PlacementOut(BaseModel):
    items: list[PlacementItemOut]


class PlacementIn(BaseModel):
    known: list[str] = Field(default_factory=list, max_length=100)
    unknown: list[str] = Field(default_factory=list, max_length=100)
    recognized: list[str] = Field(default_factory=list, max_length=100)


class PlacementResult(BaseModel):
    known_count: int
    recognized_count: int = 0
    unlocked: list[AchievementBrief] = []


class StoryListItem(BaseModel):
    slug: str
    title_jp: str
    title_fr: str
    theme: str
    level: int
    read: bool


class StoryWord(BaseModel):
    jp: str
    reading: str
    meaning_fr: str


class StoryFull(StoryListItem):
    segments: list
    translation_fr: str
    word_slugs: list[str]
    # Dictionary form of every word linked from a segment (`s`), keyed by slug.
    words: dict[str, StoryWord] = {}
    # The reader's sentences, cut as the audio files (sentence n is file n): segment range and translation.
    sentences: list["StorySentence"] = []
    # Lire mieux (each empty or None when its switch is off): words whose furigana fade, by slug;
    # guesses before reading; the quiz after it; the mystery of the day.
    fade: dict[str, Literal["pale", "gone"]] = {}
    pretest: list["PretestQuestion"] = []
    quiz: list["QuizOut"] | None = None
    mystery: "MysteryOut | None" = None


class StorySentence(BaseModel):
    start: int
    end: int
    tr: str | None = None  # in the request's language; None when the translation's lines do not match
    whole: bool = False  # tr translates the whole line, which holds other sentences too


class PretestQuestion(BaseModel):
    word: str
    jp: str
    reading: str
    choices: list[str]
    answer: int


class QuizOut(BaseModel):
    kind: Literal["story", "word"]
    q: str
    choices: list[str]
    answer: int
    seg: int


class MysteryOut(BaseModel):
    q: str
    a: str
    seg: int


class StoryAnswerIn(BaseModel):
    # The word's slug before reading, the question's number after it.
    ref: str = Field(pattern=r"^[a-z0-9-]{1,60}$")
    choice: int = Field(ge=0, le=2)


class StoryAnswersIn(BaseModel):
    # "skip": the pre-test was passed without an answer (no answers); like "pre", it is asked only once.
    phase: Literal["pre", "post", "skip"]
    answers: list[StoryAnswerIn] = Field(default=[], max_length=5)


class StoryAnswersOut(BaseModel):
    results: list[bool]
    right: int
    total: int


class FinishIn(BaseModel):
    add_words: bool = False
    word_slugs: list[str] | None = Field(default=None, max_length=50)
    # Words known by ear whose kanji are new: only their reading card ("Je connais le mot, pas le kanji").
    kanji_slugs: list[str] | None = Field(default=None, max_length=50)


class FinishOut(BaseModel):
    added: int
    added_kanji: int = 0  # of `added`, the words known by ear (a reading card only)
    unlocked: list[AchievementBrief] = []


class DayCount(BaseModel):
    day: str
    reviews: int


class LookupIn(BaseModel):
    kind: Literal["reading", "meaning"]
    item_slug: str | None = None
    story_slug: str | None = None
    segment_index: int | None = Field(default=None, ge=0)


class LookupCounts(BaseModel):
    reading: int
    meaning: int


class TopLookup(BaseModel):
    slug: str
    jp: str
    reading: str
    meaning_fr: str
    count: int


class StatsOut(BaseModel):
    solid: int  # solid_meaning + solid_reading
    solid_meaning: int
    solid_reading: int
    learning: int
    meaning_learning: int  # meaning cards reviewed at least once, not solid yet ("en route")
    reading_learning: int  # same for reading cards
    total_reviews: int
    retention_30d: float | None
    week: WeekOut
    per_day: list[DayCount]
    lookups_30d: LookupCounts
    top_lookups: list[TopLookup]


class PitfallItem(BaseModel):
    slug: str
    jp: str
    reading: str
    meaning_fr: str
    example_jp: str | None
    example_fr: str | None


class RepeatedError(BaseModel):
    item: PitfallItem
    typed: str  # the normalized wrong answer
    count: int
    last_at: datetime


class Confusion(BaseModel):
    item: PitfallItem
    confused_with: PitfallItem
    count: int
    last_at: datetime


class PitfallsOut(BaseModel):
    repeated: list[RepeatedError]
    confusions: list[Confusion]


class ReviewNowIn(BaseModel):
    item_slugs: list[str] = Field(max_length=20)
    # Mes erreurs: a word that resists comes back as its meaning card too, not only its reading card.
    meaning: StrictBool = False


class ReviewNowOut(BaseModel):
    updated: int


StoryFull.model_rebuild()
