from datetime import datetime, timedelta, timezone

import pytest

from app.models import DayLog, Event, Item, ReviewLog, User
from app.services import srs
from app.test_reading_cards import add, make_words, reviewed

NOW = datetime(2026, 12, 2, 10, 0, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def fixed_now(monkeypatch):
    from app.config import get_settings
    from app.main import app
    from app.services import events
    from app.services.clock import get_now

    app.dependency_overrides[get_now] = lambda: NOW
    monkeypatch.setenv("ADMIN_USER_IDS", "1")  # user u1 (id 1) is the admin
    get_settings.cache_clear()
    monkeypatch.setattr(events, "_last_purge", None)
    yield
    get_settings.cache_clear()


def sign_in(client, sub):
    from app.main import app
    from app.security import current_claims

    app.dependency_overrides[current_claims] = lambda: {"sub": sub, "given_name": sub}
    client.get("/api/me")


def post(client, *events):
    return client.post("/api/events", json={"events": list(events)})


def test_post_events_writes_a_batch(client, db):
    sign_in(client, "u1")

    r = post(
        client,
        {"name": "screen_view", "props": {"screen": "labo"}},
        {"name": "lab_vote", "feature": "golden", "props": {"vote": "like"}},
    )

    assert r.status_code == 204
    rows = db.query(Event).order_by(Event.id).all()
    assert [(e.name, e.feature, e.props) for e in rows] == [
        ("screen_view", None, {"screen": "labo"}),
        ("lab_vote", "golden", {"vote": "like"}),
    ]
    assert all(e.user_id == 1 for e in rows)


def test_unknown_name_is_rejected_and_nothing_is_written(client, db):
    sign_in(client, "u1")

    r = post(client, {"name": "screen_view"}, {"name": "nope"})

    assert r.status_code == 422
    assert db.query(Event).count() == 0


@pytest.mark.parametrize("feature", ["Golden", "a b", "x" * 41, "", "é"])
def test_bad_feature_is_rejected(client, db, feature):
    sign_in(client, "u1")

    assert post(client, {"name": "lab_open", "feature": feature}).status_code == 422
    assert db.query(Event).count() == 0


def test_props_over_one_kilobyte_are_rejected(client, db):
    sign_in(client, "u1")

    assert post(client, {"name": "lab_try", "props": {"x": "a" * 1100}}).status_code == 422
    assert post(client, {"name": "lab_try", "props": {"x": "a" * 900}}).status_code == 204
    assert db.query(Event).count() == 1


def test_batch_size_limits(client, db):
    sign_in(client, "u1")

    assert post(client, *[{"name": "audio_play"}] * 21).status_code == 422
    assert client.post("/api/events", json={"events": []}).status_code == 422
    assert post(client, *[{"name": "audio_play"}] * 20).status_code == 204
    assert db.query(Event).count() == 20


def test_events_need_a_user_override_free_request_is_unauthorized(client):
    assert post(client, {"name": "audio_play"}).status_code == 401


def test_writing_purges_events_older_than_180_days(client, db):
    sign_in(client, "u1")
    add(
        db,
        Event(user_id=1, name="audio_play", created_at=NOW - timedelta(days=181)),
        Event(user_id=1, name="audio_play", created_at=NOW - timedelta(days=179)),
    )

    post(client, {"name": "lab_open"})

    times = sorted(srs.as_utc(e.created_at) for e in db.query(Event))
    assert times == [NOW - timedelta(days=179), NOW]


def test_purge_runs_at_most_once_an_hour(client, db):
    sign_in(client, "u1")
    post(client, {"name": "lab_open"})
    add(db, Event(user_id=1, name="audio_play", created_at=NOW - timedelta(days=181)))

    post(client, {"name": "lab_open"})

    assert db.query(Event).count() == 3  # the old row is not purged again within the hour


NEW_FLAGS = {"jlpt": True, "furigana_fade": True, "story_quiz": True, "mystery": True, "ear_dojo": True}  # test_lire.py
NEW_FLAGS = {**NEW_FLAGS, "kon_learns": True, "vigil": True, "survival": True}  # test_kon.py, test_vigil.py, test_survival.py
NEW_FLAGS = {**NEW_FLAGS, "night_plan": True}  # test_night.py
NEW_FLAGS = {**NEW_FLAGS, "kanji": True}  # test_kanji.py
NEW_FLAGS = {**NEW_FLAGS, "writing": True}  # test_writing.py
NEW_FLAGS = {**NEW_FLAGS, "twins": True}  # test_twins.py
NEW_FLAGS = {**NEW_FLAGS, "speaking": True}  # test_scenes.py
NEW_FLAGS = {**NEW_FLAGS, "monde": True}  # test_monde.py
NEW_FLAGS = {**NEW_FLAGS, "kon_notebook": True, "kon_extra": True}  # test_carnet.py
NEW_FLAGS = {**NEW_FLAGS, "episodes": True}  # test_episodes.py
NEW_FLAGS = {**NEW_FLAGS, "atelier": True}  # test_atelier.py
NEW_FLAGS = {**NEW_FLAGS, "fete_decor": True}  # test_calendrier.py (Réglages, not a Labo test)


def test_me_has_default_flags_and_is_admin(client, db):
    sign_in(client, "u1")
    body = client.get("/api/me").json()
    assert body["flags"] == {"golden": True, "hint": True, **NEW_FLAGS}
    assert body["is_admin"] is True  # id 1

    sign_in(client, "u2")
    assert client.get("/api/me").json()["is_admin"] is False


def test_patch_flags_merges(client, db):
    sign_in(client, "u1")

    r = client.patch("/api/me/settings", json={"flags": {"golden": False}})
    assert r.json()["flags"] == {"golden": False, "hint": True, **NEW_FLAGS}
    r = client.patch("/api/me/settings", json={"flags": {"hint": False}})
    assert r.json()["flags"] == {"golden": False, "hint": False, **NEW_FLAGS}
    r = client.patch("/api/me/settings", json={"new_per_day": 4})
    assert r.json()["flags"] == {"golden": False, "hint": False, **NEW_FLAGS}
    assert client.get("/api/me").json()["flags"] == {"golden": False, "hint": False, **NEW_FLAGS}
    assert db.get(User, 1).flags == {"golden": False, "hint": False}


def test_unknown_flag_is_rejected(client):
    sign_in(client, "u1")

    assert client.patch("/api/me/settings", json={"flags": {"nope": True}}).status_code == 422
    assert client.patch("/api/me/settings", json={"flags": {"golden": "yes please"}}).status_code == 422
    assert client.patch("/api/me/settings", json={"flags": {"golden": "true"}}).status_code == 422
    assert client.patch("/api/me/settings", json={"flags": {"golden": 1}}).status_code == 422


def test_admin_usage_is_forbidden_for_others(client):
    sign_in(client, "u1")
    sign_in(client, "u2")

    assert client.get("/api/admin/usage").status_code == 403


def test_admin_ids_come_from_settings(client, monkeypatch):
    from app.config import get_settings

    sign_in(client, "u1")
    sign_in(client, "u2")
    monkeypatch.setenv("ADMIN_USER_IDS", "2, 7")
    get_settings.cache_clear()
    assert client.get("/api/admin/usage").status_code == 200
    sign_in(client, "u1")
    assert client.get("/api/admin/usage").status_code == 403


def test_nobody_is_admin_by_default(client, monkeypatch):
    from app.config import get_settings

    monkeypatch.setenv("ADMIN_USER_IDS", "")
    get_settings.cache_clear()
    sign_in(client, "u1")

    assert client.get("/api/me").json()["is_admin"] is False
    assert client.get("/api/admin/usage").status_code == 403


def test_admin_usage_days_bounds(client):
    sign_in(client, "u1")

    assert client.get("/api/admin/usage?days=0").status_code == 422
    assert client.get("/api/admin/usage?days=181").status_code == 422
    assert client.get("/api/admin/usage?days=180").status_code == 200


def log(card, rating, state_before, when):
    return ReviewLog(
        user_id=card.user_id, card_id=card.id, rating=rating, reviewed_at=when,
        state_before=state_before, stability_after=1.0, due_after=when + timedelta(days=1),
    )


def test_admin_usage_aggregates(client, db):
    w = make_words(db)
    sign_in(client, "u1")
    sign_in(client, "u2")
    u1, u2 = db.get(User, 1), db.get(User, 2)
    sign_in(client, "u1")  # the admin
    long_ago = NOW - timedelta(days=100)
    c1 = reviewed(u1, w["mizu"])
    c1.stability, c1.verified = 30.0, True
    c2 = reviewed(u2, w["hito"])
    add(db, c1, c2)
    add(
        db,
        log(c1, 3, 2, NOW - timedelta(days=1)),
        log(c1, 1, 2, NOW - timedelta(days=2)),
        log(c1, 2, 2, NOW - timedelta(days=2, hours=1)),
        log(c1, 1, 0, NOW - timedelta(days=3)),  # a new card: not in the retention
        log(c1, 1, 2, long_ago),  # outside the period
        log(c2, 3, 0, NOW - timedelta(days=1)),  # u2 has no review-state review
        DayLog(user_id=1, day=(NOW - timedelta(days=1)).date()),
        DayLog(user_id=1, day=(NOW - timedelta(days=2)).date()),
        DayLog(user_id=1, day=long_ago.date()),
        DayLog(user_id=2, day=NOW.date()),
        Event(user_id=1, name="screen_view", created_at=NOW - timedelta(days=1)),
        Event(user_id=1, name="screen_view", created_at=NOW - timedelta(days=2)),
        Event(user_id=1, name="lab_try", feature="hint", created_at=NOW - timedelta(days=2)),
        Event(user_id=1, name="screen_view", created_at=long_ago),  # outside the period
        Event(user_id=2, name="audio_play", created_at=NOW - timedelta(hours=1)),
        # votes: u1 likes golden then changes to bof; u1 likes hint; u2 likes golden
        Event(user_id=1, name="lab_vote", feature="golden", props={"vote": "like"},
              created_at=NOW - timedelta(days=5)),
        Event(user_id=1, name="lab_vote", feature="golden", props={"vote": "bof"},
              created_at=NOW - timedelta(days=4)),
        Event(user_id=1, name="lab_vote", feature="hint", props={"vote": "like"},
              created_at=NOW - timedelta(days=4)),
        Event(user_id=2, name="lab_vote", feature="golden", props={"vote": "like"},
              created_at=NOW - timedelta(days=4)),
    )

    r = client.get("/api/admin/usage?days=30")

    assert r.status_code == 200
    body = r.json()
    assert body["days"] == 30
    by_id = {u["id"]: u for u in body["users"]}
    assert by_id[1] == {
        "id": 1, "name": "u1", "active_days": 2, "reviews": 4, "retention": 2 / 3,
        "retained_words": 1, "retained_readings": 0,
        "events": {"screen_view": 2, "lab_try:hint": 1, "lab_vote:golden": 2, "lab_vote:hint": 1},
    }
    assert by_id[2]["active_days"] == 1
    assert by_id[2]["reviews"] == 1
    assert by_id[2]["retention"] is None
    assert by_id[2]["retained_words"] == 0
    assert by_id[2]["events"] == {"audio_play": 1, "lab_vote:golden": 1}
    assert body["votes"] == {"golden": {"like": 1, "bof": 1}, "hint": {"like": 1, "bof": 0}}


def test_admin_usage_never_shows_an_email_address(client, db):
    from app.models import Profile

    sign_in(client, "u1")  # the admin, display name "u1"
    sign_in(client, "brian.martin@corp.fr")
    sign_in(client, "kenji@corp.fr")
    db.add(Profile(user_id=3, nickname="Kenji"))
    db.commit()
    sign_in(client, "u1")

    names = {u["id"]: u["name"] for u in client.get("/api/admin/usage").json()["users"]}
    assert names == {1: "u1", 2: "brian.martin", 3: "Kenji"}
    assert not any("@" in n for n in names.values())


def test_admin_name_falls_back_to_the_id():
    from app.services.events import admin_name

    assert admin_name(User(id=9, display_name="@corp.fr"), None) == "#9"
    assert admin_name(User(id=9, display_name="a@b"), "  Bri‮  ") == "Bri"
