"""DELETE /api/admin/users/{id}: an admin removes an account and every row it owns, in every table."""
from datetime import date, datetime, timezone

import pytest
from sqlalchemy import func, select

from app.database import Base
from app.models import (
    Achievement, AnswerLog, Card, ComponentProgress, ComponentRound, KanjiStory, DayLog, EarTrial, EarWord, EpisodeView, Event, ExpeditionLog, Idea, IdeaVote, Item, JlptAttempt,
    JlptResponse, KanaCard, LookupLog, Message, NightPlan, NightTrace, Profile, Reaction, ReviewLog, ScenePractice, Story,
    StoryAnswer, StoryRead, TimeSpent, TwinGroup, TwinRound, User, Vigil, WorldAction, WorldItem, WorldPlayer, WritingCard, WritingChar,
)

NOW = datetime(2026, 12, 3, 9, 0, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def admin_one(monkeypatch):
    from app.config import get_settings

    monkeypatch.setenv("ADMIN_USER_IDS", "1")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def sign_in(client, db, sub, name="X") -> User:
    from app.main import app
    from app.security import current_claims

    app.dependency_overrides[current_claims] = lambda: {"sub": sub, "given_name": name}
    client.get("/api/me")
    return db.query(User).filter_by(sub=sub).one()


def own_everything(db, uid: int, other: int, item: Item, story: Story) -> None:
    """One row of every kind for `uid`, and rows of `other` that point at them."""
    card = Card(user_id=uid, item_id=item.id, kind="meaning", state=2, due=NOW)
    attempt = JlptAttempt(user_id=uid, seed=1)
    idea = Idea(user_id=uid, body="idée")
    achievement = Achievement(user_id=uid, key="first")
    read = StoryRead(user_id=uid, story_id=story.id)
    day = DayLog(user_id=uid, day=date(2026, 12, 2))
    plan = NightPlan(user_id=uid, day=date(2026, 12, 3), message_fr="m", message_en="m")
    db.add_all([card, attempt, idea, achievement, read, day, plan])
    db.flush()
    db.add_all([
        ReviewLog(user_id=uid, card_id=card.id, rating=3, stability_after=3.0, due_after=NOW),
        AnswerLog(user_id=uid, card_id=card.id, item_id=item.id, kind="reading", typed="あ", normalized="あ",
                  verdict="wrong"),
        LookupLog(user_id=uid, kind="meaning", item_id=item.id, story_id=story.id),
        StoryAnswer(user_id=uid, story_id=story.id, phase="pre", ref=item.slug, choice=0, correct=True),
        Profile(user_id=uid, nickname="Doublon"),
        Event(user_id=uid, name="lab_open"),
        EarTrial(user_id=uid, pair_id="p", contrast="long", kind="pick", target="a", answer="a", correct=True),
        JlptResponse(user_id=uid, attempt_id=attempt.id, mode="test", item_id="n5-1", level="N5", section="vocab",
                     b=0.0, correct=True),
        Message(user_id=uid, body="salut"),
        Message(user_id=other, body="effacé", deleted_by=uid, deleted_at=NOW),
        Reaction(user_id=uid, target="achievement:999", reaction="bravo"),
        Reaction(user_id=other, target=f"achievement:{achievement.id}", reaction="bravo"),
        Reaction(user_id=other, target=f"story:{read.id}", reaction="bravo"),
        Reaction(user_id=other, target=f"session:{day.id}", reaction="bravo"),
        IdeaVote(idea_id=idea.id, user_id=other),
        Vigil(user_id=uid, day=date(2026, 12, 2), item_ids=[]),
        ExpeditionLog(user_id=uid, words=[], note="note"),
        NightTrace(user_id=uid, day=date(2026, 12, 3), digest={"day": "2026-12-03"}, plan_id=plan.id),
        WritingChar(user_id=uid, char="日"),
        WritingCard(user_id=uid, key=f"w:{item.slug}", state=2, stability=3.0, difficulty=5.0, due=NOW, reviews=1),
        WritingCard(user_id=uid, key=f"s:{story.slug}:0", state=1, step=0, due=NOW),
        KanaCard(user_id=uid, char="あ", mode="sound", state=2, stability=3.0, difficulty=5.0, due=NOW, reviews=2,
                 lapses=0, introduced_at=NOW),
        TwinGroup(user_id=uid, key="a+b", due=NOW),
        TwinRound(user_id=uid, key="a+b", source="practice", total=3, correct=3),
        ComponentProgress(user_id=uid, component="氵", step=1, due=NOW, learned_at=NOW, updated_at=NOW),
        ComponentRound(user_id=uid, component="氵", kind="lesson", source="session", total=4, correct=4, answers=[]),
        KanjiStory(user_id=uid, kanji="海", text="Mon histoire à moi."),
        ScenePractice(user_id=uid, scene="s", task="t", rating="easy", mode="tiles"),
        EarWord(user_id=uid, item_id=item.id),
        TimeSpent(user_id=uid, day=date(2026, 12, 2), activity="session", seconds=600),
        WorldPlayer(user_id=uid, zone="sanctuaire", x=7, y=28, facing="n", progress={"quests": {}}, seen_at=NOW,
                    updated_at=NOW, hidden=True, house_public=True, emote="wave", emote_at=NOW),
        WorldItem(user_id=uid, item_id="ringo-aka", source="quest:pilote-2-ringo", acquired_at=NOW),
        WorldItem(user_id=uid, item_id="tsukue", source="step:pilote-3-isu/cadeau", acquired_at=NOW, room="maison",
                  x=2, y=2, rot=0),
        WorldAction(user_id=uid, kind="step", created_at=NOW),
        WorldAction(user_id=uid, kind="emote", created_at=NOW),
        EpisodeView(user_id=uid, episode_id="hiver-1", started_at=NOW, finished_at=NOW, plays=2),
    ])
    db.commit()


def user_columns():
    for table in Base.metadata.sorted_tables:
        for column in table.columns:
            if any(fk.column.table.name == "users" for fk in column.foreign_keys):
                yield table, column


def test_every_table_owned_by_a_user_is_in_this_test():
    """A new table with a user column must get a row in own_everything (the delete is generic; this test is not)."""
    covered = {"cards", "review_logs", "answer_logs", "lookup_logs", "story_answers", "profiles", "events",
               "ear_trials", "jlpt_attempts", "jlpt_responses", "messages", "reactions", "ideas", "idea_votes",
               "vigils", "expedition_logs", "night_plans", "night_traces", "writing_chars", "writing_cards", "kana_cards",
               "twin_groups", "twin_rounds", "component_progress", "component_rounds", "kanji_stories", "scene_practice", "ear_words", "time_spent", "world_players", "world_items", "world_actions", "episode_views", "achievements", "story_reads",
               "day_logs"}
    assert {t.name for t, _ in user_columns()} == covered


def test_admin_deletes_an_account_and_everything_it_owns(client, db):
    admin = sign_in(client, db, "admin", "Brian")
    victim = sign_in(client, db, "dup", "Brian bis")
    keeper = sign_in(client, db, "keep", "Aiko")
    assert admin.id == 1
    item = Item(slug="ame", jp="雨", reading="あめ", meaning_fr="pluie", pos="nom", freq_rank=1)
    story = Story(slug="s", title_jp="雨", title_fr="Pluie", theme="t", level=1, segments=[], translation_fr="",
                  word_slugs=[], sort_order=1)
    db.add_all([item, story])
    db.commit()
    own_everything(db, victim.id, keeper.id, item, story)
    own_everything(db, keeper.id, admin.id, item, story)
    victim_id, keeper_id = victim.id, keeper.id

    sign_in(client, db, "admin")
    response = client.delete(f"/api/admin/users/{victim_id}")
    assert response.status_code == 204
    db.expire_all()

    assert db.get(User, victim_id) is None
    for table, column in user_columns():
        left = db.scalar(select(func.count()).select_from(table).where(column == victim_id))
        assert left == 0, f"{table.name}.{column.name} still holds the deleted user"
    # Others' rows that pointed at the deleted user's activity are gone; the rest of theirs stays.
    assert db.scalar(select(func.count(Reaction.id)).where(Reaction.user_id == keeper_id)) == 1  # its own row
    assert db.scalar(select(func.count(IdeaVote.id))) == 1  # the admin's vote on the keeper's idea
    assert db.query(Message).filter_by(user_id=keeper_id, body="effacé").one().deleted_by is None
    assert db.scalar(select(func.count(Card.id)).where(Card.user_id == keeper_id)) == 1
    assert db.scalar(select(func.count(WritingCard.id)).where(WritingCard.user_id == victim_id)) == 0
    assert db.scalar(select(func.count(WritingCard.id)).where(WritingCard.user_id == keeper_id)) == 2
    assert db.get(Item, item.id) is not None and db.get(Story, story.id) is not None


def test_delete_user_refusals(client, db):
    sign_in(client, db, "admin")
    other = sign_in(client, db, "other")
    response = client.delete(f"/api/admin/users/{other.id}")
    assert response.status_code == 403  # "other" is not an admin
    sign_in(client, db, "admin")
    assert client.delete("/api/admin/users/1").status_code == 409  # never oneself
    assert client.delete("/api/admin/users/999").status_code == 404
    assert db.get(User, other.id) is not None


def test_a_failed_delete_leaves_everything_in_place(client, db, monkeypatch):
    """One transaction: when a statement fails halfway, nothing is deleted."""
    from app.services import users as users_service

    sign_in(client, db, "admin")
    victim = sign_in(client, db, "dup")
    item = Item(slug="ame", jp="雨", reading="あめ", meaning_fr="pluie", pos="nom", freq_rank=1)
    story = Story(slug="s", title_jp="雨", title_fr="Pluie", theme="t", level=1, segments=[], translation_fr="",
                  word_slugs=[], sort_order=1)
    db.add_all([item, story])
    db.commit()
    own_everything(db, victim.id, 1, item, story)
    victim_id = victim.id
    before = {t.name: db.scalar(select(func.count()).select_from(t).where(c == victim_id)) for t, c in user_columns()}

    real_execute, calls = db.execute, []

    def failing(statement, *args, **kwargs):
        calls.append(statement)
        if len(calls) == 8:
            raise RuntimeError("the database went away")
        return real_execute(statement, *args, **kwargs)

    monkeypatch.setattr(db, "execute", failing)
    with pytest.raises(RuntimeError):
        users_service.delete_user(db, victim_id)
    monkeypatch.undo()
    db.expire_all()
    assert db.get(User, victim_id) is not None
    after = {t.name: db.scalar(select(func.count()).select_from(t).where(c == victim_id)) for t, c in user_columns()}
    assert after == before and sum(after.values()) > 20
