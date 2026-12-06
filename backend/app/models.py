from datetime import date, datetime, timezone

from sqlalchemy import false as sa_false
from sqlalchemy import true as sa_true
from sqlalchemy import JSON, Date, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    sub: Mapped[str] = mapped_column(String(255), unique=True)
    display_name: Mapped[str] = mapped_column(String(255))
    new_per_day: Mapped[int] = mapped_column(Integer, default=8)
    reading_per_day: Mapped[int] = mapped_column(Integer, default=5, server_default="5")
    placement_done: Mapped[bool] = mapped_column(default=False)
    # 'fr', 'en', or None: the language of the device (Accept-Language).
    language: Mapped[str | None] = mapped_column(String(2), default=None)
    # Per-user test switches (Labo), e.g. {"golden": false}; missing keys mean the default.
    flags: Mapped[dict | None] = mapped_column(JSON, default=None)
    # La boucle de nuit: an admin chose this learner for a plan prepared at night (the learner can
    # still opt out with the Labo flag night_plan).
    ai_plan: Mapped[bool] = mapped_column(default=False, server_default=sa_false())
    # The soft sound effects of the app (taps, right/wrong, ratings), on by default; a profile setting.
    sound_effects: Mapped[bool] = mapped_column(default=True, server_default=sa_true())
    # The day's due cards served at most (about 15 minutes); 0: no limit. The rest stays due for the next days.
    session_due_cap: Mapped[int] = mapped_column(Integer, default=60, server_default="60")
    # Écrire, le parcours: minutes of handwriting offered in the day's session (0: never; 5, 10, 15).
    writing_minutes: Mapped[int] = mapped_column(Integer, default=15, server_default="15")
    # Les quartiers: {"discover": {theme, tier, until}, "revive": {theme, day}} or null (app/services/map.py).
    map_focus: Mapped[dict | None] = mapped_column(JSON, default=None)
    # Les nouveautés: the ids of the entries of backend/content/news.json already seen (app/services/news.py).
    news_seen: Mapped[list | None] = mapped_column(JSON, default=None)
    # Débutants: where the learner said they stand ("zero", "hira", "kana", "kanji", "n5".."n1"); None until the
    # onboarding asks (existing accounts that finished the placement were backfilled "kana" by migration 0037).
    # level_set_at: when the learner chose it (None for the backfill). level_offer: the gentle offer to existing
    # accounts, None (undecided), "dismissed", "accepted" or "past" (100 reviews or more, never offered)
    # (docs/superpowers/specs/2026-12-06-debutants-design.md).
    kana_level: Mapped[str | None] = mapped_column(String(8), default=None)
    level_set_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    level_offer: Mapped[str | None] = mapped_column(String(10), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class Item(Base):
    __tablename__ = "items"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(255), unique=True)
    kind: Mapped[str] = mapped_column(String(32), default="word")
    jp: Mapped[str] = mapped_column(String(255))
    reading: Mapped[str] = mapped_column(String(255))
    meaning_fr: Mapped[str] = mapped_column(String(255))
    meaning_en: Mapped[str | None] = mapped_column(String(255), default=None)
    pos: Mapped[str] = mapped_column(String(64))
    example_jp: Mapped[str | None] = mapped_column(Text, default=None)
    example_fr: Mapped[str | None] = mapped_column(Text, default=None)
    example_en: Mapped[str | None] = mapped_column(Text, default=None)
    freq_rank: Mapped[int] = mapped_column(Integer)
    tags: Mapped[list] = mapped_column(JSON, default=list)


class Card(Base):
    __tablename__ = "cards"
    __table_args__ = (
        Index("uq_cards_user_id_item_id_kind", "user_id", "item_id", "kind", unique=True),
        Index("ix_cards_user_id_due", "user_id", "due"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    item_id: Mapped[int] = mapped_column(ForeignKey("items.id"))
    # "meaning" (recognise the word) or "reading" (say how a kanji word is read).
    kind: Mapped[str] = mapped_column(String(16), default="meaning", server_default="meaning")
    state: Mapped[int] = mapped_column(Integer)
    step: Mapped[int | None] = mapped_column(Integer, default=None)
    stability: Mapped[float | None] = mapped_column(default=None)
    difficulty: Mapped[float | None] = mapped_column(default=None)
    due: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_review: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    verified: Mapped[bool] = mapped_column(default=False)
    introduced_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class ReviewLog(Base):
    __tablename__ = "review_logs"
    # Every statistic reads a learner's log by time (Mon bilan, stats, the session cap) or one card's log.
    __table_args__ = (
        Index("ix_review_logs_user_id_reviewed_at", "user_id", "reviewed_at"),
        Index("ix_review_logs_card_id", "card_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    card_id: Mapped[int] = mapped_column(ForeignKey("cards.id"))
    rating: Mapped[int] = mapped_column(Integer)
    reviewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    duration_ms: Mapped[int | None] = mapped_column(Integer, default=None)
    state_before: Mapped[int | None] = mapped_column(Integer, default=None)
    stability_after: Mapped[float]
    due_after: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Story(Base):
    __tablename__ = "stories"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(255), unique=True)
    title_jp: Mapped[str] = mapped_column(String(255))
    title_fr: Mapped[str] = mapped_column(String(255))
    title_en: Mapped[str | None] = mapped_column(String(255), default=None)
    theme: Mapped[str] = mapped_column(String(64))
    level: Mapped[int] = mapped_column(Integer)
    segments: Mapped[list] = mapped_column(JSON)
    translation_fr: Mapped[str] = mapped_column(Text)
    translation_en: Mapped[str | None] = mapped_column(Text, default=None)
    word_slugs: Mapped[list] = mapped_column(JSON, default=list)
    sort_order: Mapped[int] = mapped_column(Integer)
    # Lire mieux: three questions after the story and the mystery of the day (content schema).
    quiz: Mapped[list | None] = mapped_column(JSON, default=None)
    mystery: Mapped[dict | None] = mapped_column(JSON, default=None)


class StoryRead(Base):
    __tablename__ = "story_reads"
    __table_args__ = (UniqueConstraint("user_id", "story_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    story_id: Mapped[int] = mapped_column(ForeignKey("stories.id"))
    finished_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class StoryAnswer(Base):
    """One answer to a story question: `pre` (a guess on a word before reading, `ref` is its slug)
    or `post` (the quiz after the story, `ref` is the question's number)."""

    __tablename__ = "story_answers"
    __table_args__ = (Index("ix_story_answers_user_id_created_at", "user_id", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    story_id: Mapped[int] = mapped_column(ForeignKey("stories.id"))
    phase: Mapped[str] = mapped_column(String(8))
    ref: Mapped[str] = mapped_column(String(60))
    choice: Mapped[int] = mapped_column(Integer)
    correct: Mapped[bool] = mapped_column()
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class DayLog(Base):
    __tablename__ = "day_logs"
    __table_args__ = (UniqueConstraint("user_id", "day"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    day: Mapped[date] = mapped_column(Date)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class LookupLog(Base):
    __tablename__ = "lookup_logs"
    __table_args__ = (Index("ix_lookup_logs_user_id_created_at", "user_id", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    kind: Mapped[str] = mapped_column(String(16))
    item_id: Mapped[int | None] = mapped_column(ForeignKey("items.id"), default=None)
    story_id: Mapped[int | None] = mapped_column(ForeignKey("stories.id"), default=None)
    segment_index: Mapped[int | None] = mapped_column(Integer, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class AnswerLog(Base):
    """One typed answer to a reading card, with the verdict the server computed."""

    __tablename__ = "answer_logs"
    __table_args__ = (Index("ix_answer_logs_user_id_created_at", "user_id", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    card_id: Mapped[int] = mapped_column(ForeignKey("cards.id"))
    item_id: Mapped[int] = mapped_column(ForeignKey("items.id"))
    kind: Mapped[str] = mapped_column(String(16))
    typed: Mapped[str] = mapped_column(String(40))
    normalized: Mapped[str] = mapped_column(String(40))
    verdict: Mapped[str] = mapped_column(String(8))
    confused_with_item_id: Mapped[int | None] = mapped_column(ForeignKey("items.id"), default=None)
    # Golden error test: the learner said they were sure. first_typed: the try before a hint.
    confident: Mapped[bool | None] = mapped_column(default=None)
    first_typed: Mapped[str | None] = mapped_column(String(40), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class Profile(Base):
    """Avatar and public name. No row means the defaults."""

    __tablename__ = "profiles"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    nickname: Mapped[str | None] = mapped_column(String(40), default=None)
    character: Mapped[str] = mapped_column(String(20), default="kon", server_default="kon")
    bandana: Mapped[str] = mapped_column(String(20), default="vermillon", server_default="vermillon")
    accessory: Mapped[str | None] = mapped_column(String(20), default=None)
    background: Mapped[str] = mapped_column(String(30), default="sanctuaire", server_default="sanctuaire")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class Achievement(Base):
    __tablename__ = "achievements"
    __table_args__ = (UniqueConstraint("user_id", "key", name="uq_achievements_user_id_key"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    key: Mapped[str] = mapped_column(String(40))
    unlocked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class Event(Base):
    """One usage event (see services/events.py for the allowed names)."""

    __tablename__ = "events"
    __table_args__ = (
        Index("ix_events_created_at", "created_at"),
        Index("ix_events_name_created_at", "name", "created_at"),
        Index("ix_events_user_id_created_at", "user_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    name: Mapped[str] = mapped_column(String(24))
    feature: Mapped[str | None] = mapped_column(String(40), default=None)
    props: Mapped[dict | None] = mapped_column(JSON, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class EarTrial(Base):
    """One trial of the ear dojo: which word was said, by which voice, and whether the learner heard it."""

    __tablename__ = "ear_trials"
    __table_args__ = (Index("ix_ear_trials_user_id_created_at", "user_id", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    pair_id: Mapped[str] = mapped_column(String(80))
    contrast: Mapped[str] = mapped_column(String(20))
    kind: Mapped[str] = mapped_column(String(8))  # "pick" (which word?) or "odd" (which one differs?)
    voice: Mapped[str | None] = mapped_column(String(24), default=None)
    target: Mapped[str] = mapped_column(String(40))
    answer: Mapped[str] = mapped_column(String(40))
    correct: Mapped[bool] = mapped_column()
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class JlptAttempt(Base):
    """One adaptive JLPT test. The items come from the bank files (app/content/jlpt.py)."""

    __tablename__ = "jlpt_attempts"
    __table_args__ = (Index("ix_jlpt_attempts_user_id_started_at", "user_id", "started_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    seed: Mapped[int] = mapped_column(Integer)
    # Items of the previous test, avoided while others remain.
    avoid: Mapped[list] = mapped_column(JSON, default=list)
    pending_item: Mapped[str | None] = mapped_column(String(40), default=None)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    theta: Mapped[float | None] = mapped_column(default=None)
    se: Mapped[float | None] = mapped_column(default=None)
    # The estimate as shown: overall and per section (services/jlpt_cat.summarize).
    result: Mapped[dict | None] = mapped_column(JSON, default=None)


class JlptResponse(Base):
    """One answer to a bank item, in a test (attempt_id) or a drill (attempt_id empty)."""

    __tablename__ = "jlpt_responses"
    __table_args__ = (
        Index("ix_jlpt_responses_user_id_created_at", "user_id", "created_at"),
        Index("ix_jlpt_responses_attempt_id", "attempt_id"),
        # One answer per question of a test (a double tap is answered with the first); drills have no attempt.
        Index("uq_jlpt_responses_attempt_id_item_id", "attempt_id", "item_id", unique=True),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    attempt_id: Mapped[int | None] = mapped_column(ForeignKey("jlpt_attempts.id"), default=None)
    mode: Mapped[str] = mapped_column(String(8))  # "test" or "drill"
    item_id: Mapped[str] = mapped_column(String(40))
    level: Mapped[str] = mapped_column(String(2))
    section: Mapped[str] = mapped_column(String(8))
    b: Mapped[float]
    choice: Mapped[int | None] = mapped_column(Integer, default=None)  # None: "I don't know"
    correct: Mapped[bool]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class Message(Base):
    """A message on la place (広場), the shared chat. Deleting one empties its text for good."""

    __tablename__ = "messages"
    __table_args__ = (Index("ix_messages_user_id_created_at", "user_id", "created_at"),
                      Index("ix_messages_deleted_at", "deleted_at"))

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    body: Mapped[str] = mapped_column(Text, default="")
    sticker: Mapped[str | None] = mapped_column(String(40), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    deleted_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), default=None)


class Reaction(Base):
    """A reaction to a village activity: target is 'achievement:<id>', 'story:<id>' or 'session:<id>'."""

    __tablename__ = "reactions"
    __table_args__ = (
        UniqueConstraint("user_id", "target", "reaction", name="uq_reactions_user_id_target_reaction"),
        Index("ix_reactions_target", "target"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    target: Mapped[str] = mapped_column(String(40))
    reaction: Mapped[str] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class Idea(Base):
    """An idea or some feedback in the idea box (意見箱)."""

    __tablename__ = "ideas"
    __table_args__ = (Index("ix_ideas_user_id_created_at", "user_id", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    body: Mapped[str] = mapped_column(Text)
    category: Mapped[str | None] = mapped_column(String(20), default=None)
    mood: Mapped[str | None] = mapped_column(String(20), default=None)
    screen: Mapped[str | None] = mapped_column(String(40), default=None)
    status: Mapped[str] = mapped_column(String(20), default="nouvelle", server_default="nouvelle")
    status_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class IdeaVote(Base):
    __tablename__ = "idea_votes"
    __table_args__ = (UniqueConstraint("idea_id", "user_id", name="uq_idea_votes_idea_id_user_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    idea_id: Mapped[int] = mapped_column(ForeignKey("ideas.id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class Vigil(Base):
    """La veillée de Kon: the evening recap of one Paris day (the words shown), and the morning wake-up after it."""

    __tablename__ = "vigils"
    __table_args__ = (UniqueConstraint("user_id", "day", name="uq_vigils_user_id_day"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    day: Mapped[date] = mapped_column(Date)
    item_ids: Mapped[list] = mapped_column(JSON, default=list)
    done_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    morning_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)


class ExpeditionLog(Base):
    """One entry of a learner's private expedition log: three words met in a game and a one-line note."""

    __tablename__ = "expedition_logs"
    __table_args__ = (Index("ix_expedition_logs_user_id_created_at", "user_id", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    words: Mapped[list] = mapped_column(JSON, default=list)
    note: Mapped[str] = mapped_column(String(200), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class NightPlan(Base):
    """La boucle de nuit: the session the night agent prepared for one learner and one Paris day.
    Written only through the MCP tool save_plan, validated (services/night.py); one per learner and day."""

    __tablename__ = "night_plans"
    __table_args__ = (UniqueConstraint("user_id", "day", name="uq_night_plans_user_id_day"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    day: Mapped[date] = mapped_column(Date)
    focus_item_ids: Mapped[list] = mapped_column(JSON, default=list)
    story_slug: Mapped[str | None] = mapped_column(String(255), default=None)
    blocks: Mapped[list] = mapped_column(JSON, default=list)
    message_fr: Mapped[str] = mapped_column(String(300))
    message_en: Mapped[str] = mapped_column(String(300))
    rationale: Mapped[str] = mapped_column(String(220), default="")
    # Estimated tokens of the run for this learner (digest + plan + a fixed share), for the admin.
    est_tokens: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    # When the learner first started a session on the plan's day (followed or not, for the next night).
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    # Le carnet de Kon: what the agent noticed, as checked and counted by the server when the plan was saved
    # ([{code, family, claim_fr, claim_en, items: [{id, slug, jp, reading, ...evidence}], family_evidence}]).
    # None for a plan saved without findings (instructions before 2026-12-05.1).
    findings: Mapped[list | None] = mapped_column(JSON, default=None)


class NightTrace(Base):
    """La boucle de nuit, its traces: the exact digest served to the agent for one learner and day (captured when
    get_learner_digest answers), then the plan saved next for that learner and day, with the version of the agent's
    instructions and its model. Numbers, item ids and the agent's own text only, never a name or text a user wrote.
    Kept 90 days (services/night_traces.py), to measure whether plans helped and review the instructions."""

    __tablename__ = "night_traces"
    __table_args__ = (Index("ix_night_traces_user_id_day", "user_id", "day"),
                      Index("ix_night_traces_created_at", "created_at"))

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    day: Mapped[date] = mapped_column(Date)
    # The digest as served; None when save_plan came without a digest served that day.
    digest: Mapped[dict | None] = mapped_column(JSON, default=None)
    # The plan saved after that digest (fields as stored), and the night_plans row it wrote.
    plan_id: Mapped[int | None] = mapped_column(ForeignKey("night_plans.id"), default=None)
    plan: Mapped[dict | None] = mapped_column(JSON, default=None)
    prompt_version: Mapped[str | None] = mapped_column(String(40), default=None)
    model: Mapped[str | None] = mapped_column(String(60), default=None)
    est_tokens: Mapped[int | None] = mapped_column(Integer, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    saved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)


class WritingChar(Base):
    """Écrire pour de vrai: one learner's handwriting record of one character (kana or kanji), as judged on
    the device by the recogniser. Private: only its learner reads it."""

    __tablename__ = "writing_chars"
    __table_args__ = (UniqueConstraint("user_id", "char", name="uq_writing_chars_user_id_char"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    char: Mapped[str] = mapped_column(String(4))
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    misses: Mapped[int] = mapped_column(Integer, default=0)
    # Written right this many times in a row since the last miss.
    streak: Mapped[int] = mapped_column(Integer, default=0)
    last_missed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class WritingCard(Base):
    """Écrire, pas à pas: one learner's handwriting schedule of one written item (FSRS, apart from the reading and
    meaning cards). key: "w:<item slug>" (a word of the dictation) or "s:<story slug>:<n>" (a sentence of a story).
    No row: the item is new (traced over its shadow first). Private: only its learner reads it."""

    __tablename__ = "writing_cards"
    __table_args__ = (UniqueConstraint("user_id", "key", name="uq_writing_cards_user_id_key"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    key: Mapped[str] = mapped_column(String(300))
    state: Mapped[int] = mapped_column(Integer)  # fsrs.State
    step: Mapped[int | None] = mapped_column(Integer, default=None)
    stability: Mapped[float | None] = mapped_column(default=None)
    difficulty: Mapped[float | None] = mapped_column(default=None)
    due: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_review: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    reviews: Mapped[int] = mapped_column(Integer, default=0)
    # Times the shadow was shown during a step from memory (the malus).
    shadows: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class TwinGroup(Base):
    """Les jumeaux: where one learner is with one group of look-alike words (key: its word slugs, sorted, joined by
    '+'). A small expanding calendar of its own (1, 3, 7, 14, 30 days), apart from FSRS: no card changes."""

    __tablename__ = "twin_groups"
    __table_args__ = (UniqueConstraint("user_id", "key", name="uq_twin_groups_user_id_key"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    key: Mapped[str] = mapped_column(String(200))
    step: Mapped[int] = mapped_column(Integer, default=0)
    due: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class TwinRound(Base):
    """One round of les jumeaux: a group, how many questions, how many right; in the session or on demand."""

    __tablename__ = "twin_rounds"
    __table_args__ = (Index("ix_twin_rounds_user_id_created_at", "user_id", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    key: Mapped[str] = mapped_column(String(200))
    source: Mapped[str] = mapped_column(String(8))  # "session" or "practice"
    total: Mapped[int] = mapped_column(Integer)
    correct: Mapped[int] = mapped_column(Integer)
    answers: Mapped[list] = mapped_column(JSON, default=list)  # [{kind, target, chosen}]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class ComponentProgress(Base):
    """L'atelier des composants: where one learner is with one kanji component (氵, 木...), learned in a lesson. A small
    expanding calendar of its own (1, 3, 7, 14, 30 days; a miss: 1 day), apart from FSRS: no card changes."""

    __tablename__ = "component_progress"
    __table_args__ = (UniqueConstraint("user_id", "component", name="uq_component_progress_user_id_component"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    component: Mapped[str] = mapped_column(String(8))
    step: Mapped[int] = mapped_column(Integer, default=0)
    due: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    learned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class ComponentRound(Base):
    """One lesson or review round of l'atelier des composants, in the session or on demand, judged by the server."""

    __tablename__ = "component_rounds"
    __table_args__ = (Index("ix_component_rounds_user_id_created_at", "user_id", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    component: Mapped[str] = mapped_column(String(8))
    kind: Mapped[str] = mapped_column(String(8))  # "lesson" or "review"
    source: Mapped[str] = mapped_column(String(8))  # "session" or "practice"
    total: Mapped[int] = mapped_column(Integer)
    correct: Mapped[int] = mapped_column(Integer)
    answers: Mapped[list] = mapped_column(JSON, default=list)  # [{id, kind, chosen, ok}]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class KanjiStory(Base):
    """L'atelier des composants: a learner's own memory story for one kanji, shown to them instead of Akane's. Private:
    never shown to anyone else, never sent to the night digest."""

    __tablename__ = "kanji_stories"
    __table_args__ = (UniqueConstraint("user_id", "kanji", name="uq_kanji_stories_user_id_kanji"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    kanji: Mapped[str] = mapped_column(String(4))
    text: Mapped[str] = mapped_column(String(200))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class ScenePractice(Base):
    """Parler pour de vrai: the learner's last self-rating of one task of a scene (no FSRS), and how many tries."""

    __tablename__ = "scene_practice"
    __table_args__ = (UniqueConstraint("user_id", "scene", "task", name="uq_scene_practice_user_id_scene_task"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    scene: Mapped[str] = mapped_column(String(80))
    task: Mapped[str] = mapped_column(String(40))
    rating: Mapped[str] = mapped_column(String(12))  # "easy", "hesitated" or "stuck"
    correct: Mapped[bool | None] = mapped_column(default=None)  # the built answer was accepted (None: not built)
    mode: Mapped[str] = mapped_column(String(8))  # "tiles" or "typing"
    tries: Mapped[int] = mapped_column(Integer, default=1)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class EarWord(Base):
    """A word the learner says they know by ear but not in writing (ticked "Je connais le mot, pas le kanji" at the
    end of a story): it gets only its reading card, never a meaning card as a daily new word, and Mon bilan tags it
    `sound_not_kanji` until that reading card is solid. Private to the learner."""

    __tablename__ = "ear_words"
    __table_args__ = (UniqueConstraint("user_id", "item_id", name="uq_ear_words_user_id_item_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    item_id: Mapped[int] = mapped_column(ForeignKey("items.id"))
    story_id: Mapped[int | None] = mapped_column(ForeignKey("stories.id"), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class TimeSpent(Base):
    """Active time on one activity on one Paris day, measured by the app (page visible, a touch in the last minute
    or audio playing) and sent in small batches (POST /api/time). Only the learner sees it (Mon bilan)."""

    __tablename__ = "time_spent"
    __table_args__ = (UniqueConstraint("user_id", "day", "activity", name="uq_time_spent_user_id_day_activity"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    day: Mapped[date] = mapped_column(Date)
    activity: Mapped[str] = mapped_column(String(20))
    seconds: Mapped[int] = mapped_column(Integer, default=0)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class WorldPlayer(Base):
    """Le monde (Labo flag `monde`): where the learner's avatar stands and how far the quests went. One row per
    learner, written on the first visit. `hidden`, `emote` and `seen_at` are for the presence of others (PR 4:
    `GET /api/monde/presence` reads zone and seen_at through their index); `progress` is private:
    {"quests": {quest_id: {"steps": [done step ids], "tries": {step_id: n}, "done_at": iso, "started_at": iso}},
    "flags": [flags given by rewards], "memories": [stories, letters, secrets given by rewards]}."""

    __tablename__ = "world_players"
    __table_args__ = (Index("ix_world_players_zone_seen_at", "zone", "seen_at"),)

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    zone: Mapped[str] = mapped_column(String(40))
    x: Mapped[int] = mapped_column(Integer)
    y: Mapped[int] = mapped_column(Integer)
    facing: Mapped[str] = mapped_column(String(1), default="s")
    hidden: Mapped[bool] = mapped_column(default=False, server_default=sa_false())
    house_public: Mapped[bool] = mapped_column(default=False, server_default=sa_false())
    progress: Mapped[dict | None] = mapped_column(JSON, default=None)
    emote: Mapped[str | None] = mapped_column(String(20), default=None)
    emote_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class WorldItem(Base):
    """Le monde (PR 2): one object of a learner's inventory, an object of backend/content/monde/objets.json (each a
    word). One row per object (three apples are three rows). `source` says where it came from (`quest:<id>`,
    `pick:<quest>/<step>`, `debug`); `room`, `x`, `y`, `rot` stay empty until the house (PR 3) places it. Private:
    never shown to anyone else."""

    __tablename__ = "world_items"
    __table_args__ = (Index("ix_world_items_user_item", "user_id", "item_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    item_id: Mapped[str] = mapped_column(String(40))
    source: Mapped[str] = mapped_column(String(80))
    acquired_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    room: Mapped[str | None] = mapped_column(String(40), default=None)
    x: Mapped[int | None] = mapped_column(Integer, default=None)
    y: Mapped[int | None] = mapped_column(Integer, default=None)
    rot: Mapped[int | None] = mapped_column(Integer, default=None)


class WorldAction(Base):
    """Le monde (PR 3): one write a learner made in the world (`step`: an answer to a quest's step, `house`: a layout
    of the house saved), kept a few minutes to cap how many come in a minute, whatever pod answers (the rate limit
    lives in the database). Rows older than ten minutes, anyone's, are deleted when one is written. Private."""

    __tablename__ = "world_actions"
    __table_args__ = (Index("ix_world_actions_user_id_created_at", "user_id", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    kind: Mapped[str] = mapped_column(String(12))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class EpisodeView(Base):
    """Les épisodes (Labo flag `episodes`): one row per learner and episode seen, written when it is first begun.
    `started_at` sets the weekly rhythm (a new episode at most every 7 Paris days), `finished_at` opens the next one,
    `plays` counts the plays (replays included), `played_at` is the last start (the choices of a play are counted from
    it, by the server). Private; nothing here touches the reviews."""

    __tablename__ = "episode_views"
    __table_args__ = (UniqueConstraint("user_id", "episode_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    episode_id: Mapped[str] = mapped_column(String(60))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    played_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    plays: Mapped[int] = mapped_column(Integer, default=1)


class KanaCard(Base):
    """Le chemin des kana: one FSRS card per learner, kana and mode ("sound": the kana read, its sound chosen among
    four; "write": its sound heard, the kana written by hand). Kept apart from the word cards: never in the retained
    words, Mon bilan or the review logs."""

    __tablename__ = "kana_cards"
    __table_args__ = (UniqueConstraint("user_id", "char", "mode", name="uq_kana_cards_user_id_char_mode"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    char: Mapped[str] = mapped_column(String(8))
    mode: Mapped[str] = mapped_column(String(8))
    state: Mapped[int] = mapped_column(Integer)  # fsrs.State
    step: Mapped[int | None] = mapped_column(Integer, default=None)
    stability: Mapped[float | None] = mapped_column(default=None)
    difficulty: Mapped[float | None] = mapped_column(default=None)
    due: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_review: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    reviews: Mapped[int] = mapped_column(Integer, default=0)
    lapses: Mapped[int] = mapped_column(Integer, default=0)
    introduced_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
