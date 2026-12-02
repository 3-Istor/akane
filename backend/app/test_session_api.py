from datetime import datetime, timedelta, timezone

import pytest

from app.models import Card, DayLog, Item, ReviewLog, Story, StoryRead, User
from app.services import srs

NOW = datetime(2026, 12, 2, 10, 0, tzinfo=timezone.utc)  # Wednesday


def learned(r):
    """Response body without the achievements it unlocked (tested in test_profile.py)."""
    body = r.json() if hasattr(r, "json") else r
    return {k: v for k, v in body.items() if k != "unlocked"}


@pytest.fixture(autouse=True)
def fixed_now():
    from app.main import app
    from app.services.clock import get_now

    app.dependency_overrides[get_now] = lambda: NOW
    yield


def set_now(value):
    from app.main import app
    from app.services.clock import get_now

    app.dependency_overrides[get_now] = lambda: value


def make_items(db, n=12):
    items = [
        Item(slug=f"w{i}", jp=f"語{i}", reading=f"r{i}", meaning_fr=f"m{i}", pos="n", freq_rank=i)
        for i in range(1, n + 1)
    ]
    db.add_all(items)
    db.commit()
    return items


def me(db, sub="u1"):
    return db.query(User).filter_by(sub=sub).one()


def test_start_introduces_new_per_day(client, as_user, db):
    as_user()
    make_items(db)
    client.get("/api/me")
    u = me(db)
    u.new_per_day = 3
    db.commit()

    r = client.post("/api/session/start")

    assert r.status_code == 200
    body = r.json()
    assert [c["item"]["slug"] for c in body["new"]] == ["w1", "w2", "w3"]
    assert all(c["is_new"] for c in body["new"])
    assert all(c["kind"] == "meaning" for c in body["new"])
    assert set(body["new"][0]["intervals"]) == {"1", "2", "3", "4"}
    assert set(body["new"][0]["item"]) == {
        "slug", "jp", "reading", "meaning_fr", "pos", "example_jp", "example_fr"
    }
    assert body["story"] is None
    assert body["completed_today"] is False
    assert db.query(Card).filter_by(user_id=u.id).count() == 3


def test_start_twice_same_day_does_not_add_more(client, as_user, db):
    as_user()
    make_items(db)
    client.get("/api/me")
    me(db).new_per_day = 3
    db.commit()

    client.post("/api/session/start")
    second = client.post("/api/session/start").json()

    assert db.query(Card).count() == 3
    assert second["new"] == []
    assert len(second["due"]) == 3  # still due (never reviewed)
    assert all(c["is_new"] for c in second["due"])


def test_start_returns_story_brief_and_skips_finished(client, as_user, db):
    as_user()
    client.get("/api/me")
    u = me(db)
    s1 = Story(slug="s1", title_jp="a", title_fr="A", theme="t", level=1, segments=[],
               translation_fr="", sort_order=1)
    s2 = Story(slug="s2", title_jp="b", title_fr="B", theme="t2", level=1, segments=[],
               translation_fr="", sort_order=2)
    db.add_all([s1, s2])
    db.commit()
    db.add(StoryRead(user_id=u.id, story_id=s1.id))
    db.commit()

    body = client.post("/api/session/start").json()

    assert body["story"] == {"slug": "s2", "title_jp": "b", "title_fr": "B", "theme": "t2", "mystery": None}


def test_review_moves_due_and_logs(client, as_user, db):
    as_user()
    make_items(db, 1)
    client.get("/api/me")
    cid = client.post("/api/session/start").json()["new"][0]["card_id"]

    r = client.post("/api/reviews", json={"card_id": cid, "rating": 3, "duration_ms": 1200})

    assert r.status_code == 200
    body = r.json()
    assert body["card_id"] == cid
    assert body["became_solid"] is False
    assert body["solid_count"] == 0
    card = db.get(Card, cid)
    assert srs.as_utc(card.due) > NOW
    assert srs.as_utc(datetime.fromisoformat(body["due"].replace("Z", "+00:00"))) == srs.as_utc(card.due)
    log = db.query(ReviewLog).one()
    assert (log.card_id, log.rating, log.duration_ms) == (cid, 3, 1200)
    assert body["verdict"] is None
    assert srs.as_utc(log.reviewed_at) == NOW


def test_review_other_users_card_is_404(client, as_user, db):
    as_user("u1")
    make_items(db, 1)
    cid = client.post("/api/session/start").json()["new"][0]["card_id"]
    as_user("u2", "Autre")

    r = client.post("/api/reviews", json={"card_id": cid, "rating": 3})

    assert r.status_code == 404
    assert r.json() == {"detail": "Card not found"}
    assert db.query(ReviewLog).count() == 0


@pytest.mark.parametrize("rating", [0, 5])
def test_rating_out_of_range_is_422(client, as_user, db, rating):
    as_user()
    make_items(db, 1)
    cid = client.post("/api/session/start").json()["new"][0]["card_id"]

    r = client.post("/api/reviews", json={"card_id": cid, "rating": rating})

    assert r.status_code == 422


def test_became_solid_reported_once(client, as_user, db):
    as_user()
    items = make_items(db, 2)
    client.get("/api/me")
    u = me(db)
    c1 = srs.new_card(u.id, items[0].id, NOW)
    c2 = srs.new_card(u.id, items[1].id, NOW)
    for c in (c1, c2):
        c.verified = True
        c.state = 2
        c.step = None
        c.stability = 30.0
        c.difficulty = 5.0
        c.last_review = NOW - timedelta(days=30)
        c.due = NOW - timedelta(days=1)
    c1.stability = 20.9  # just below solid; a Good review pushes it over
    c1.last_review = NOW - timedelta(days=21)
    db.add_all([c1, c2])
    db.commit()

    first = client.post("/api/reviews", json={"card_id": c1.id, "rating": 3}).json()
    again = client.post("/api/reviews", json={"card_id": c1.id, "rating": 3}).json()

    assert first["became_solid"] is True
    assert first["solid_count"] == 2
    assert again["became_solid"] is False
    assert again["solid_count"] == 2


def test_complete_is_idempotent_and_counts_week(client, as_user, db):
    as_user()
    client.get("/api/me")
    u = me(db)
    # Monday 30 Nov 2026 already logged; Sunday 29 Nov belongs to the previous week.
    from datetime import date

    db.add_all([DayLog(user_id=u.id, day=date(2026, 11, 30)), DayLog(user_id=u.id, day=date(2026, 11, 29))])
    db.commit()

    first = client.post("/api/session/complete").json()
    second = client.post("/api/session/complete").json()

    assert learned(first) == {"days": [True, False, True, False, False, False, False], "done": 2, "goal": 5}
    assert learned(second) == learned(first)
    assert db.query(DayLog).filter_by(user_id=u.id).count() == 3
    start = client.post("/api/session/start").json()
    assert start["completed_today"] is True


def test_complete_uses_paris_day(client, as_user, db):
    as_user()
    set_now(datetime(2026, 12, 1, 23, 30, tzinfo=timezone.utc))  # Wed 2 Dec 00:30 in Paris

    body = client.post("/api/session/complete").json()

    assert body["days"] == [False, False, True, False, False, False, False]


def test_settings_bounds(client, as_user, db):
    as_user()
    assert client.get("/api/me").json() == {
        "display_name": "Brian", "new_per_day": 8, "reading_per_day": 5, "placement_done": False,
        "language": None, "is_admin": False, "flags": {"golden": True, "hint": True, "jlpt": True, "furigana_fade": True,
                                                         "story_quiz": True, "mystery": True, "ear_dojo": True, "kanji": True},
    }

    ok = client.patch("/api/me/settings", json={"new_per_day": 12})
    assert ok.status_code == 200
    assert ok.json()["new_per_day"] == 12
    assert client.patch("/api/me/settings", json={"new_per_day": 0}).status_code == 200
    assert client.patch("/api/me/settings", json={"new_per_day": 30}).status_code == 200
    assert client.patch("/api/me/settings", json={"new_per_day": 31}).status_code == 422
    assert client.patch("/api/me/settings", json={"new_per_day": -1}).status_code == 422

    both = client.patch("/api/me/settings", json={"reading_per_day": 0})
    assert both.status_code == 200
    assert (both.json()["new_per_day"], both.json()["reading_per_day"]) == (30, 0)
    assert client.patch("/api/me/settings", json={"reading_per_day": 20}).status_code == 200
    assert client.patch("/api/me/settings", json={"reading_per_day": 21}).status_code == 422
    assert client.patch("/api/me/settings", json={"reading_per_day": -1}).status_code == 422


def test_routes_require_sign_in(client):
    assert client.get("/api/me").status_code == 401
    assert client.post("/api/session/start").status_code == 401
    assert client.get("/health").status_code == 200
