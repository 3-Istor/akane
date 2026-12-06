"""Et maintenant ? (GET /api/suggestions): after the day's session, at most three calm suggestions on Home,
one "useful now" rule first, then one feature never tried, then another useful one."""
from datetime import date, datetime, timedelta, timezone

import fsrs
import pytest

from app.content.sync import DEFAULT_CONTENT_DIR, sync
from app.models import Card, DayLog, EarTrial, Event, Item, JlptAttempt, Story, StoryRead, TwinRound, User, WritingChar
from app.services import srs
from app.services import suggestions as service

NOW = datetime(2026, 12, 3, 10, 0, tzinfo=timezone.utc)  # 11:00 in Paris, Thursday
EVENING = datetime(2026, 12, 3, 19, 0, tzinfo=timezone.utc)  # 20:00 in Paris
DAY = date(2026, 12, 3)


@pytest.fixture(autouse=True)
def fixed_now():
    set_now(NOW)
    yield


def set_now(value):
    from app.main import app
    from app.services.clock import get_now

    app.dependency_overrides[get_now] = lambda: value


def me(client, db, sub="u1", name="Brian", flags=None):
    from app.main import app
    from app.security import current_claims

    app.dependency_overrides[current_claims] = lambda: {"sub": sub, "given_name": name}
    client.get("/api/me")
    user = db.query(User).filter_by(sub=sub).one()
    # The episodes' rule has its own tests (test_episodes.py): off here, so these keep to the other rules.
    user.flags = {"episodes": False, **(flags or {})}
    db.commit()
    return user


def done(db, user, day=DAY):
    db.add(DayLog(user_id=user.id, day=day, completed_at=NOW - timedelta(hours=1)))
    db.commit()


def event(db, user, name, at=NOW, feature=None, props=None):
    db.add(Event(user_id=user.id, name=name, feature=feature, props=props, created_at=at))
    db.commit()


def tried_everything_but(db, user, *keep):
    """Events that mark every discoverable feature as tried, except `keep`."""
    for feature in service.DISCOVER:
        if feature not in keep:
            event(db, user, "lab_try", feature=feature)


def ids(body):
    return [s["id"] for s in body["items"]]


def get(client, **params):
    r = client.get("/api/suggestions", params=params)
    assert r.status_code == 200, r.text
    return r.json()


_rank = iter(range(1, 10_000))


def word(db, slug, jp, reading, meaning):
    item = Item(slug=slug, jp=jp, reading=reading, meaning_fr=meaning, meaning_en=f"{meaning} (en)", pos="nom",
                freq_rank=next(_rank))
    db.add(item)
    db.commit()
    return item


def know(db, user, *items):
    for item in items:
        card = srs.new_card(user.id, item.id, NOW - timedelta(days=20))
        card.state = int(fsrs.State.Review)
        card.stability = 10.0
        card.last_review = NOW - timedelta(days=5)
        card.due = NOW + timedelta(days=5)
        db.add(card)
    db.commit()


@pytest.fixture
def synced(db):
    sync(db, DEFAULT_CONTENT_DIR)
    db.commit()
    return db


# The frame ------------------------------------------------------------------------------------------------------


def test_nothing_before_the_days_session_is_done(client, db):
    me(client, db)
    body = get(client)
    assert body == {"done": False, "items": []}


def test_needs_login(client):
    assert client.get("/api/suggestions").status_code in (401, 403)


def test_after_the_session_useful_first_then_a_feature_never_tried(client, db):
    u = me(client, db)
    done(db, u)
    body = get(client)
    assert body["done"] is True
    kinds = [s["kind"] for s in body["items"]]
    assert kinds[0] == "useful" and kinds[1] == "discover"
    assert len(body["items"]) <= 3
    first = body["items"][0]
    assert first["id"] == "jlpt_first" and first["href"] == "#/jlpt"
    discover = body["items"][1]
    assert discover["id"] == "try_kanji" and discover["feature"] == "kanji" and discover["href"] == "#/kanji"


def test_at_most_one_discover_and_never_the_feature_of_a_useful_one(client, db):
    u = me(client, db)
    done(db, u)
    body = get(client)
    assert [s["kind"] for s in body["items"]].count("discover") == 1
    # jlpt_first is there: "try_jlpt" would say the same thing twice.
    assert "try_jlpt" not in ids(body)


def test_the_answer_says_nothing_but_ids_links_and_content(client, db):
    u = me(client, db)
    done(db, u)
    for s in get(client)["items"]:
        assert set(s) == {"id", "kind", "feature", "href", "vars"}
        assert s["href"].startswith("#/")


# Discover -------------------------------------------------------------------------------------------------------


def test_a_feature_used_is_no_longer_discovered(client, db):
    u = me(client, db)
    done(db, u)
    event(db, u, "kanji_open", feature="kanji", props={"from": "list"})
    assert "try_kanji" not in ids(get(client))


def test_a_screen_seen_or_a_lab_try_counts_as_tried(client, db):
    u = me(client, db)
    done(db, u)
    event(db, u, "screen_view", props={"screen": "kanjiList"})
    event(db, u, "lab_try", feature="twins")
    found = [s["feature"] for s in get(client)["items"] if s["kind"] == "discover"]
    assert found and found[0] not in ("kanji", "twins")


def test_tried_reads_distinct_names_not_every_event(client, db):
    """One aggregate query (SELECT DISTINCT, filtered on user_id) however many events the learner sent."""
    from sqlalchemy import event as sa_event

    u = me(client, db)
    other = me(client, db, sub="u2", name="Aiko")
    for i in range(300):
        db.add(Event(user_id=u.id, name="screen_view", props={"screen": "home"}, created_at=NOW - timedelta(minutes=i)))
        db.add(Event(user_id=u.id, name="review", feature=None, props={"n": i}, created_at=NOW - timedelta(minutes=i)))
    db.add(Event(user_id=u.id, name="screen_view", props={"screen": "scenes"}, created_at=NOW))
    db.add(Event(user_id=u.id, name="jlpt_drill", feature=None, created_at=NOW))
    db.add(Event(user_id=u.id, name="lab_open", feature="kanji", created_at=NOW))
    db.add(Event(user_id=other.id, name="lab_try", feature="survival", created_at=NOW))
    db.commit()

    statements = []
    engine = db.get_bind()

    def before(conn, cursor, statement, parameters, context, executemany):
        statements.append(statement)

    sa_event.listen(engine, "before_cursor_execute", before)
    try:
        found = service.tried(db, u)
    finally:
        sa_event.remove(engine, "before_cursor_execute", before)
    on_events = [s for s in statements if "FROM events" in s]
    assert len(on_events) == 1
    sql = on_events[0]
    assert "DISTINCT" in sql and "events.user_id = " in sql
    distinct = db.execute(service.select(Event.name).distinct().where(Event.user_id == u.id)).all()
    assert len(distinct) == 4  # the query's answer stays small: a handful of names, not 600 rows
    assert found == {"speaking", "jlpt"}  # lab_open is not trying; another learner's events do not count


def test_opening_or_voting_in_the_labo_is_not_trying(client, db):
    u = me(client, db)
    done(db, u)
    event(db, u, "lab_open", feature="kanji")
    event(db, u, "lab_vote", feature="kanji", props={"vote": "bof"})
    assert "try_kanji" in ids(get(client))


def test_a_twins_round_in_the_session_counts_as_tried(client, db):
    u = me(client, db)
    done(db, u)
    tried_everything_but(db, u, "twins", "writing")
    db.add(TwinRound(user_id=u.id, key="a+b", source="session", total=3, correct=3, created_at=NOW))
    db.commit()
    assert [s["feature"] for s in get(client)["items"] if s["kind"] == "discover"] == ["writing"]


def test_the_dojo_is_discovered_only_when_its_voices_exist(client, db):
    u = me(client, db)
    done(db, u)
    tried_everything_but(db, u, "ear_dojo")
    assert all(s["feature"] != "ear_dojo" for s in get(client)["items"])
    assert "try_ear_dojo" in ids(get(client, dojo_audio="true"))


def test_flags_off_are_never_suggested(client, db):
    off = {f: False for f in ("kanji", "jlpt", "twins", "writing", "speaking", "survival", "ear_dojo", "vigil")}
    u = me(client, db, flags=off)
    done(db, u)
    assert get(client, dojo_audio="true")["items"] == []


def test_the_first_discover_off_gives_the_next_one(client, db):
    u = me(client, db, flags={"kanji": False})
    done(db, u)
    assert [s["id"] for s in get(client)["items"] if s["kind"] == "discover"] == ["try_twins"]


# Useful now ------------------------------------------------------------------------------------------------------


def test_jlpt_retest_after_fourteen_days(client, db):
    u = me(client, db)
    done(db, u)
    db.add(JlptAttempt(user_id=u.id, seed=1, started_at=NOW - timedelta(days=15),
                       finished_at=NOW - timedelta(days=15), result={"overall": {}}))
    db.commit()
    body = get(client)
    retest = next(s for s in body["items"] if s["id"] == "jlpt_retest")
    assert retest["vars"] == {"n": 15}
    assert "jlpt_first" not in ids(body)


def test_no_jlpt_retest_before_fourteen_days(client, db):
    u = me(client, db)
    done(db, u)
    db.add(JlptAttempt(user_id=u.id, seed=1, started_at=NOW - timedelta(days=5),
                       finished_at=NOW - timedelta(days=5), result={"overall": {}}))
    db.commit()
    assert not {"jlpt_first", "jlpt_retest"} & set(ids(get(client)))


def test_a_twin_group_due(client, db):
    u = me(client, db)
    done(db, u)
    a = word(db, "asagohan", "朝ご飯", "あさごはん", "petit-déjeuner")
    b = word(db, "hirugohan", "昼ご飯", "ひるごはん", "déjeuner")
    know(db, u, a, b)
    twins = next(s for s in get(client)["items"] if s["id"] == "twins")
    assert twins["href"] == "#/jumeaux/asagohan+hirugohan"
    assert twins["vars"] == {"words": "朝ご飯・昼ご飯"}


def test_kanji_i_keep_missing(client, db):
    u = me(client, db)
    done(db, u)
    db.add(WritingChar(user_id=u.id, char="聞", attempts=3, misses=2, streak=0, updated_at=NOW))
    db.add(WritingChar(user_id=u.id, char="あ", attempts=3, misses=2, streak=0, updated_at=NOW))
    db.commit()
    missed = next(s for s in get(client)["items"] if s["id"] == "kanji_missed")
    assert missed["href"] == "#/ecrire/dictee?kanji=聞"
    assert missed["vars"] == {"kanji": "聞"}


def test_the_dojo_when_its_voices_exist_and_not_yet_today(client, db):
    u = me(client, db)
    done(db, u)
    tried_everything_but(db, u)
    assert "dojo" not in ids(get(client))
    assert "dojo" in ids(get(client, dojo_audio="true"))
    db.add(EarTrial(user_id=u.id, pair_id="p", contrast="long", kind="pick", target="a", answer="a", correct=True,
                    created_at=NOW - timedelta(hours=1)))
    db.commit()
    assert "dojo" not in ids(get(client, dojo_audio="true"))


def test_the_vigil_in_the_evening_only(client, db):
    u = me(client, db)
    done(db, u)
    item = word(db, "w1", "語", "ご", "langue")
    card = srs.new_card(u.id, item.id, NOW - timedelta(hours=2))
    db.add(card)
    db.flush()
    log = srs.apply_review(card, 3, NOW - timedelta(hours=1))
    log.state_before = 1
    db.add(log)
    db.commit()
    assert "vigil" not in ids(get(client))
    set_now(EVENING)
    body = get(client)
    assert body["items"][0]["id"] == "vigil"
    assert body["items"][0]["vars"] == {"n": 1}


def test_a_scene_for_a_story_read_today_or_yesterday(client, synced):
    db = synced
    u = me(client, db)
    done(db, u)
    from app.content import scenes as scenes_content

    scene = next(s for s in scenes_content.content().scenes if s.stories)
    story = db.query(Story).filter_by(slug=scene.stories[0]).one()
    db.add(StoryRead(user_id=u.id, story_id=story.id, finished_at=NOW - timedelta(days=1)))
    db.commit()
    found = next(s for s in get(client)["items"] if s["id"] == "scene")
    assert found["href"] == f"#/scenes/{scene.slug}"
    assert found["vars"]["story"] == story.title_fr


def test_no_scene_for_a_story_read_three_days_ago(client, synced):
    db = synced
    u = me(client, db)
    done(db, u)
    from app.content import scenes as scenes_content

    scene = next(s for s in scenes_content.content().scenes if s.stories)
    story = db.query(Story).filter_by(slug=scene.stories[0]).one()
    db.add(StoryRead(user_id=u.id, story_id=story.id, finished_at=NOW - timedelta(days=3)))
    db.commit()
    assert "scene" not in ids(get(client))


def test_a_sentence_of_todays_story_to_write(client, synced):
    db = synced
    u = me(client, db)
    done(db, u)
    story = db.query(Story).order_by(Story.sort_order).first()
    db.add(StoryRead(user_id=u.id, story_id=story.id, finished_at=NOW - timedelta(hours=1)))
    db.commit()
    write = next(s for s in get(client)["items"] if s["id"] == "write")
    assert write["href"] == f"#/ecrire/phrase?story={story.slug}&mode=copy"
    assert 0 < len(write["vars"]["sentence"]) <= 20


def test_no_sentence_to_write_from_a_story_read_yesterday(client, synced):
    db = synced
    u = me(client, db)
    done(db, u)
    story = db.query(Story).order_by(Story.sort_order).first()
    db.add(StoryRead(user_id=u.id, story_id=story.id, finished_at=NOW - timedelta(days=1)))
    db.commit()
    assert "write" not in ids(get(client))


def test_titles_follow_the_language(client, synced):
    db = synced
    u = me(client, db)
    u.language = "en"
    db.commit()
    done(db, u)
    from app.content import scenes as scenes_content

    scene = next(s for s in scenes_content.content().scenes if s.stories)
    story = db.query(Story).filter_by(slug=scene.stories[0]).one()
    db.add(StoryRead(user_id=u.id, story_id=story.id, finished_at=NOW - timedelta(hours=2)))
    db.commit()
    found = next(s for s in get(client)["items"] if s["id"] == "scene")
    assert found["vars"]["story"] == (story.title_en or story.title_fr)
    assert found["vars"]["scene"] == (scene.title_en or scene.title_fr)


def test_ranking_two_useful_around_one_discover(client, db):
    u = me(client, db)
    done(db, u)
    db.add(WritingChar(user_id=u.id, char="聞", attempts=3, misses=2, streak=0, updated_at=NOW))
    db.commit()
    body = get(client, dojo_audio="true")
    assert [s["kind"] for s in body["items"]] == ["useful", "discover", "useful"]
    # Rules come in a fixed order: the kanji I miss, then the dojo (only once tried), then the JLPT.
    assert [s["id"] for s in body["items"] if s["kind"] == "useful"] == ["kanji_missed", "jlpt_first"]
    event(db, u, "lab_try", feature="ear_dojo")
    assert [s["id"] for s in get(client, dojo_audio="true")["items"]] == ["kanji_missed", "try_kanji", "dojo"]


def test_with_nothing_to_discover_only_useful_ones(client, db):
    u = me(client, db)
    done(db, u)
    tried_everything_but(db, u)
    body = get(client)
    assert [s["kind"] for s in body["items"]] == ["useful"]


# Dismissed, ignored, clicked --------------------------------------------------------------------------------------


def test_pas_aujourdhui_hides_it_today_and_tomorrow(client, db):
    u = me(client, db)
    done(db, u)
    r = client.post("/api/suggestions/jlpt_first/dismiss")
    assert r.status_code == 204
    stored = db.query(Event).filter_by(user_id=u.id, name="suggestion_dismiss").one()
    assert stored.props == {"id": "jlpt_first"}
    assert "jlpt_first" not in ids(get(client))
    set_now(NOW + timedelta(days=1))
    done(db, u, DAY + timedelta(days=1))
    assert "jlpt_first" not in ids(get(client))
    set_now(NOW + timedelta(days=2))
    done(db, u, DAY + timedelta(days=2))
    assert "jlpt_first" in ids(get(client))


def test_dismissing_an_unknown_suggestion(client, db):
    me(client, db)
    assert client.post("/api/suggestions/nope/dismiss").status_code == 404


def test_ignored_yesterday_not_again_today(client, db):
    u = me(client, db)
    done(db, u)
    event(db, u, "suggestion_shown", at=NOW - timedelta(days=1), feature="suggestions", props={"id": "try_kanji"})
    body = get(client)
    assert "try_kanji" not in ids(body)
    assert [s["id"] for s in body["items"] if s["kind"] == "discover"] == ["try_twins"]


def test_shown_and_clicked_yesterday_may_come_again(client, db):
    u = me(client, db)
    done(db, u)
    yesterday = NOW - timedelta(days=1)
    event(db, u, "suggestion_shown", at=yesterday, feature="suggestions", props={"id": "jlpt_first"})
    event(db, u, "suggestion_click", at=yesterday, feature="suggestions", props={"id": "jlpt_first"})
    assert "jlpt_first" in ids(get(client))


def test_shown_earlier_today_stays_today(client, db):
    u = me(client, db)
    done(db, u)
    event(db, u, "suggestion_shown", at=NOW - timedelta(hours=1), feature="suggestions", props={"id": "jlpt_first"})
    assert "jlpt_first" in ids(get(client))


def test_clicked_today_is_done_for_today(client, db):
    u = me(client, db)
    done(db, u)
    event(db, u, "suggestion_click", at=NOW - timedelta(minutes=5), feature="suggestions", props={"id": "jlpt_first"})
    assert "jlpt_first" not in ids(get(client))


def test_suggestion_events_are_whitelisted(client, db):
    me(client, db)
    r = client.post("/api/events", json={"events": [
        {"name": "suggestion_shown", "feature": "suggestions", "props": {"id": "try_kanji"}},
        {"name": "suggestion_click", "feature": "suggestions", "props": {"id": "try_kanji"}},
    ]})
    assert r.status_code == 204


def test_privacy_another_learners_events_change_nothing(client, db):
    other = me(client, db, sub="u2", name="Alice")
    done(db, other)
    event(db, other, "kanji_open", feature="kanji")
    event(db, other, "suggestion_dismiss", feature="suggestions", props={"id": "jlpt_first"})
    event(db, other, "suggestion_shown", at=NOW - timedelta(days=1), feature="suggestions", props={"id": "try_kanji"})
    db.add(WritingChar(user_id=other.id, char="聞", attempts=3, misses=2, streak=0, updated_at=NOW))
    db.commit()
    u = me(client, db)
    done(db, u)
    body = get(client)
    assert ids(body)[:2] == ["jlpt_first", "try_kanji"]
    assert "kanji_missed" not in ids(body)
    # Nor does my dismissal reach the other learner.
    client.post("/api/suggestions/try_twins/dismiss")
    me(client, db, sub="u2", name="Alice")
    assert "jlpt_first" not in ids(get(client))  # her own dismissal
    assert db.query(Event).filter_by(user_id=other.id, name="suggestion_dismiss").count() == 1


def test_the_ids_are_all_known_to_the_dismiss_route():
    assert {"twins", "scene", "write", "dojo", "vigil", "jlpt_first", "jlpt_retest", "kanji_missed"} <= service.IDS
    assert {f"try_{f}" for f in service.DISCOVER} <= service.IDS
