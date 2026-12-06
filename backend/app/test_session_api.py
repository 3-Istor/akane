from datetime import datetime, timedelta, timezone

import pytest

from app.models import Card, DayLog, Item, ReviewLog, Story, StoryRead, User
from app.schemas.events import FLAGS
from app.services import srs

NOW = datetime(2026, 12, 2, 10, 0, tzinfo=timezone.utc)  # Wednesday


def learned(r):
    """Response body without the achievements it unlocked (tested in test_profile.py), nor a zero `added_kanji`."""
    body = r.json() if hasattr(r, "json") else r
    return {k: v for k, v in body.items() if k != "unlocked" and not (k == "added_kanji" and v == 0)}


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
        "language": None, "is_admin": False, "ai_plan": False, "flags": {k: True for k in FLAGS},
        "sound_effects": True,
        "session_due_cap": 60,
        "writing_minutes": 15,
        "news_unseen": 0,  # a fresh account: the history of Les nouveautés is not new to it
        # Débutants: a new account is asked "Où en es-tu ?"; nothing else changes until it answers.
        "kana_level": None, "kana_path": False, "needs_onboarding": True, "level_offer": False, "hiragana_done": True,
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


def _story(db):
    story = Story(slug="the", title_jp="お茶", title_fr="Thé", theme="t", level=1, segments=[], translation_fr="",
                  word_slugs=[], sort_order=1)
    db.add(story)
    db.commit()
    return story


def _looked_up(db, user, item, story, n, days_ago=1):
    from app.models import LookupLog

    for k in range(n):
        db.add(LookupLog(user_id=user.id, kind="meaning", item_id=item.id, story_id=story.id,
                         created_at=NOW - timedelta(days=days_ago, minutes=k)))
    db.commit()


def test_words_looked_up_three_times_in_stories_come_first_among_due_cards(client, as_user, db):
    """Mon bilan: looked up 3 times or more in stories in 14 days and not retained: first among due cards,
    never a card that is not due; a retained word, an old lookup or a session peek do not count."""
    from app.models import LookupLog

    as_user()
    items = make_items(db, 6)
    client.get("/api/me")
    u = me(db)
    u.new_per_day = 0
    story = _story(db)
    for n, item in enumerate(items):
        card = srs.new_card(u.id, item.id, NOW - timedelta(days=10))
        card.state, card.stability, card.difficulty = 2, 5.0, 5.0
        card.last_review, card.due = NOW - timedelta(days=5), NOW - timedelta(hours=6 - n)
        if item.slug == "w5":
            card.due = NOW + timedelta(days=3)  # not due: never brought forward
        if item.slug == "w6":
            card.stability, card.verified = 30.0, True  # retained: no push
        db.add(card)
    db.commit()
    _looked_up(db, u, items[3], story, 4)  # w4, most looked up
    _looked_up(db, u, items[2], story, 3)  # w3
    _looked_up(db, u, items[4], story, 5)  # w5, not due
    _looked_up(db, u, items[5], story, 5)  # w6, retained (and not due yet anyway: due 1 h ago, see below)
    _looked_up(db, u, items[1], story, 5, days_ago=20)  # w2, too long ago
    for k in range(4):  # w1: peeks during the session, not story lookups
        db.add(LookupLog(user_id=u.id, kind="reading", item_id=items[0].id, created_at=NOW - timedelta(hours=k)))
    db.commit()

    due = [c["item"]["slug"] for c in client.post("/api/session/start").json()["due"]]
    assert due == ["w4", "w3", "w1", "w2", "w6"]


def test_words_looked_up_often_come_first_among_new_words(client, as_user, db):
    as_user()
    items = make_items(db, 8)
    client.get("/api/me")
    u = me(db)
    u.new_per_day = 3
    story = _story(db)
    _looked_up(db, u, items[6], story, 3)  # w7
    _looked_up(db, u, items[7], story, 2)  # w8: twice is not enough
    db.commit()
    new = [c["item"]["slug"] for c in client.post("/api/session/start").json()["new"]]
    assert new == ["w7", "w1", "w2"]


# ---------------------------------------------------------------- resuming the day's session


def test_start_again_resumes_without_the_cards_answered_today(client, as_user, db):
    as_user()
    make_items(db, 6)
    client.get("/api/me")
    me(db).new_per_day = 6
    db.commit()
    first = client.post("/api/session/start").json()
    ids = [c["card_id"] for c in first["new"]]
    assert first["done_today"] == 0 and first["week"] is None
    # Good, Hard and Easy on three new words, "again" on a fourth: the learning steps of Good and Hard are minutes.
    for cid, rating in zip(ids, (3, 2, 4, 1)):
        assert client.post("/api/reviews", json={"card_id": cid, "rating": rating}).status_code == 200

    # Back, a reload or another device half an hour later: every learning step is due again.
    set_now(NOW + timedelta(minutes=30))
    again = client.post("/api/session/start").json()

    served = [c["card_id"] for c in again["due"] + again["new"]]
    assert again["new"] == []  # today's new words are not introduced twice
    # Not the three answered Good, Hard or Easy; the "again" one comes back as before, then the two not yet answered.
    assert set(served) == {ids[3], ids[4], ids[5]}
    assert again["done_today"] == 3
    assert again["completed_today"] is False


def test_a_card_answered_again_then_good_today_is_done(client, as_user, db):
    as_user()
    make_items(db, 1)
    client.get("/api/me")
    cid = client.post("/api/session/start").json()["new"][0]["card_id"]
    client.post("/api/reviews", json={"card_id": cid, "rating": 1})
    set_now(NOW + timedelta(minutes=5))
    assert [c["card_id"] for c in client.post("/api/session/start").json()["due"]] == [cid]
    client.post("/api/reviews", json={"card_id": cid, "rating": 3})

    set_now(NOW + timedelta(minutes=40))
    body = client.post("/api/session/start").json()

    assert body["due"] == [] and body["new"] == []
    assert body["done_today"] == 1


def test_cards_answered_today_come_back_the_next_day_when_due(client, as_user, db):
    as_user()
    make_items(db, 1)
    client.get("/api/me")
    me(db).new_per_day = 1
    db.commit()
    cid = client.post("/api/session/start").json()["new"][0]["card_id"]
    client.post("/api/reviews", json={"card_id": cid, "rating": 3})  # a learning step of minutes

    set_now(NOW + timedelta(days=1))
    body = client.post("/api/session/start").json()

    assert cid in [c["card_id"] for c in body["due"]]
    assert body["done_today"] == 0


def test_review_now_brings_back_a_card_answered_today(client, as_user, db):
    as_user()
    make_items(db, 1)
    client.get("/api/me")
    cid = client.post("/api/session/start").json()["new"][0]["card_id"]
    client.post("/api/reviews", json={"card_id": cid, "rating": 3})
    set_now(NOW + timedelta(minutes=30))
    assert client.post("/api/session/start").json()["due"] == []

    # Mes erreurs: "Réviser mes erreurs" makes it due now on purpose.
    assert client.post("/api/pitfalls/review-now", json={"item_slugs": ["w1"], "meaning": True}).status_code == 200
    body = client.post("/api/session/start").json()

    assert [c["card_id"] for c in body["due"]] == [cid]


def test_start_after_the_day_is_recorded_gives_the_week(client, as_user, db):
    as_user()
    make_items(db, 2)
    client.get("/api/me")
    me(db).new_per_day = 2
    db.commit()
    for c in client.post("/api/session/start").json()["new"]:
        client.post("/api/reviews", json={"card_id": c["card_id"], "rating": 3})
    week = client.post("/api/session/complete").json()

    set_now(NOW + timedelta(minutes=20))
    body = client.post("/api/session/start").json()

    assert body["due"] == [] and body["new"] == []
    assert body["completed_today"] is True and body["done_today"] == 2
    assert body["week"] == {k: week[k] for k in ("days", "done", "goal")} | {"unlocked": []}


def test_home_counts_only_what_is_left_of_the_session(client, as_user, db):
    as_user()
    make_items(db, 3)
    client.get("/api/me")
    u = me(db)
    u.new_per_day, u.placement_done = 3, True
    db.commit()
    ids = [c["card_id"] for c in client.post("/api/session/start").json()["new"]]
    client.post("/api/reviews", json={"card_id": ids[0], "rating": 3})

    set_now(NOW + timedelta(minutes=30))
    session = client.get("/api/home").json()["session"]

    assert (session["fresh"], session["reviews"]) == (2, 0)  # the word answered Good is not counted again


def test_a_lapse_comes_back_today_until_it_is_answered_without_again(client, as_user, db):
    as_user()
    make_items(db, 1)
    client.get("/api/me")
    cid = client.post("/api/session/start").json()["new"][0]["card_id"]
    client.post("/api/reviews", json={"card_id": cid, "rating": 4})  # straight to review, due in days
    set_now(NOW + timedelta(days=30))
    assert [c["card_id"] for c in client.post("/api/session/start").json()["due"]] == [cid]
    client.post("/api/reviews", json={"card_id": cid, "rating": 1})  # a lapse: relearning, minutes
    me(db).session_due_cap = 30
    db.commit()

    set_now(NOW + timedelta(days=30, minutes=20))
    body = client.post("/api/session/start").json()
    assert [c["card_id"] for c in body["due"]] == [cid] and body["done_today"] == 0
    client.post("/api/reviews", json={"card_id": cid, "rating": 3})

    set_now(NOW + timedelta(days=30, minutes=40))
    body = client.post("/api/session/start").json()
    assert body["due"] == [] and body["done_today"] == 1


def test_the_day_resumed_ends_at_paris_midnight(client, as_user, db):
    as_user()
    make_items(db, 1)
    client.get("/api/me")
    me(db).new_per_day = 1
    db.commit()
    late = datetime(2026, 12, 2, 22, 50, tzinfo=timezone.utc)  # 23:50 in Paris
    set_now(late)
    cid = client.post("/api/session/start").json()["new"][0]["card_id"]
    client.post("/api/reviews", json={"card_id": cid, "rating": 3})  # a step of minutes, due before midnight
    set_now(late + timedelta(minutes=5))
    assert client.post("/api/session/start").json()["due"] == []

    set_now(late + timedelta(minutes=20))  # 00:10 in Paris, the next day
    body = client.post("/api/session/start").json()
    assert cid in [c["card_id"] for c in body["due"]] and body["done_today"] == 0
