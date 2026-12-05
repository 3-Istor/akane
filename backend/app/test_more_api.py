from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy.exc import IntegrityError

from app.models import Card, Item, ReviewLog, Story, StoryRead, User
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


def make_story(db, word_slugs=("w1", "w2")):
    s = Story(slug="s1", title_jp="話", title_fr="Histoire", theme="t", level=2,
              segments=[{"jp": "a"}], translation_fr="tr", word_slugs=list(word_slugs), sort_order=1)
    db.add(s)
    db.commit()
    return s


def test_placement_lists_evenly_spaced_items(client, as_user, db):
    as_user()
    make_items(db, 100)
    body = client.get("/api/placement").json()
    assert len(body["items"]) == 50
    assert set(body["items"][0]) == {"slug", "jp", "reading"}
    assert body["items"][0]["slug"] == "w1"
    assert body["items"][-1]["slug"] == "w99"


def test_placement_returns_all_items_when_few(client, as_user, db):
    as_user()
    make_items(db, 7)
    assert len(client.get("/api/placement").json()["items"]) == 7


def test_placement_known_words_are_not_solid(client, as_user, db):
    as_user()
    make_items(db, 3)

    r = client.post("/api/placement", json={"known": ["w1", "w2", "nope"], "unknown": ["w3"]})

    assert learned(r) == {"known_count": 2, "recognized_count": 0}
    cards = db.query(Card).all()
    assert len(cards) == 2
    for c in cards:
        assert c.kind == "meaning"
        assert c.verified is False
        assert c.stability is not None
        assert not srs.is_solid(c)
    assert db.query(ReviewLog).count() == 0
    stats = client.get("/api/stats").json()
    assert stats["solid"] == 0 and stats["learning"] == 2 and stats["total_reviews"] == 0


def test_placement_sets_done_and_is_idempotent(client, as_user, db):
    as_user()
    make_items(db, 3)
    client.get("/api/me")

    first = client.post("/api/placement", json={"known": ["w1"], "unknown": []})
    second = client.post("/api/placement", json={"known": ["w1"], "unknown": []})

    assert learned(first) == {"known_count": 1, "recognized_count": 0}
    assert learned(second) == {"known_count": 0, "recognized_count": 0}
    assert db.query(Card).count() == 1
    assert client.get("/api/me").json()["placement_done"] is True


def test_placement_skip_sets_done(client, as_user, db):
    as_user()
    assert learned(client.post("/api/placement", json={"known": [], "unknown": []})) == {"known_count": 0, "recognized_count": 0}
    assert client.get("/api/me").json()["placement_done"] is True
    assert db.query(Card).count() == 0


def test_stories_list_and_detail(client, as_user, db):
    as_user()
    make_story(db)
    client.get("/api/me")
    assert client.get("/api/stories").json() == [
        {"slug": "s1", "title_jp": "話", "title_fr": "Histoire", "theme": "t", "level": 2, "read": False}
    ]
    db.add(StoryRead(user_id=me(db).id, story_id=db.query(Story).one().id))
    db.commit()
    assert client.get("/api/stories").json()[0]["read"] is True
    assert client.get("/api/stories/s1").json() == {
        "slug": "s1", "title_jp": "話", "title_fr": "Histoire", "theme": "t", "level": 2,
        "segments": [{"jp": "a"}], "translation_fr": "tr", "word_slugs": ["w1", "w2"], "read": True, "words": {},
        "fade": {}, "pretest": [], "quiz": None, "mystery": None, "sentences": [],
    }


def test_story_finish_adds_missing_words_once(client, as_user, db):
    as_user()
    make_items(db, 3)
    make_story(db, ("w1", "w2", "ghost"))
    client.get("/api/me")
    u = me(db)
    db.add(srs.new_card(u.id, db.query(Item).filter_by(slug="w1").one().id, NOW))
    db.commit()

    first = client.post("/api/stories/s1/finish", json={"add_words": True})
    second = client.post("/api/stories/s1/finish", json={"add_words": True})

    assert learned(first) == {"added": 1}
    assert learned(second) == {"added": 0}
    assert db.query(Card).count() == 2
    assert {c.kind for c in db.query(Card)} == {"meaning"}
    assert db.query(StoryRead).count() == 1


def test_story_finish_without_add_words(client, as_user, db):
    as_user()
    make_items(db, 3)
    make_story(db)
    assert learned(client.post("/api/stories/s1/finish", json={"add_words": False})) == {"added": 0}
    assert db.query(Card).count() == 0
    assert db.query(StoryRead).count() == 1


def test_unknown_story_is_404(client, as_user, db):
    as_user()
    assert client.get("/api/stories/nope").status_code == 404
    assert client.post("/api/stories/nope/finish", json={"add_words": False}).status_code == 404


def test_stats_per_day_has_14_entries(client, as_user, db):
    as_user()
    make_items(db, 1)
    client.get("/api/me")
    u = me(db)
    c = srs.new_card(u.id, 1, NOW)
    db.add(c)
    db.commit()
    for at in (NOW, NOW - timedelta(days=1), NOW - timedelta(days=13), NOW - timedelta(days=14)):
        db.add(ReviewLog(user_id=u.id, card_id=c.id, rating=3, reviewed_at=at,
                         stability_after=1.0, due_after=NOW))
    db.commit()

    body = client.get("/api/stats").json()

    pd = body["per_day"]
    assert len(pd) == 14
    assert pd[-1] == {"day": "2026-12-02", "reviews": 1}
    assert pd[-2] == {"day": "2026-12-01", "reviews": 1}
    assert pd[0] == {"day": "2026-11-19", "reviews": 1}
    assert sum(p["reviews"] for p in pd) == 3
    assert body["total_reviews"] == 4
    assert set(body["week"]) == {"days", "done", "goal", "unlocked"}


def test_stats_retention_uses_review_state_before(client, as_user, db):
    as_user()
    make_items(db, 1)
    client.get("/api/me")
    u = me(db)
    c = srs.new_card(u.id, 1, NOW)
    db.add(c)
    db.commit()

    def log(rating, state_before, at):
        db.add(ReviewLog(user_id=u.id, card_id=c.id, rating=rating, state_before=state_before,
                         reviewed_at=at, stability_after=1.0, due_after=NOW))

    log(1, 2, NOW - timedelta(days=1))
    log(3, 2, NOW - timedelta(days=2))
    log(2, 2, NOW - timedelta(days=3))
    log(3, 2, NOW - timedelta(days=3))
    log(1, 1, NOW - timedelta(days=1))   # not in Review state: ignored
    log(1, None, NOW - timedelta(days=1))  # legacy row: ignored
    log(1, 2, NOW - timedelta(days=40))  # too old
    db.commit()

    assert client.get("/api/stats").json()["retention_30d"] == 0.75


def test_stats_retention_null_without_reviews(client, as_user, db):
    as_user()
    assert client.get("/api/stats").json()["retention_30d"] is None


def test_review_records_state_before(client, as_user, db):
    as_user()
    make_items(db, 1)
    cid = client.post("/api/session/start").json()["new"][0]["card_id"]
    client.post("/api/reviews", json={"card_id": cid, "rating": 3})
    assert db.query(ReviewLog).one().state_before == 1  # Learning


def test_stats_counts_only_own_rows(client, as_user, db):
    as_user("u1")
    make_items(db, 2)
    client.get("/api/me")
    u1 = me(db)
    as_user("u2", "Autre")
    client.get("/api/me")
    u2 = me(db, "u2")
    solid = srs.new_card(u2.id, 1, NOW)
    solid.verified, solid.stability, solid.state = True, 30.0, 2
    other = srs.new_card(u2.id, 2, NOW)
    db.add_all([solid, other])
    db.commit()
    db.add(ReviewLog(user_id=u2.id, card_id=solid.id, rating=3, state_before=2, reviewed_at=NOW,
                     stability_after=30.0, due_after=NOW))
    db.commit()

    as_user("u1")
    body = client.get("/api/stats").json()
    assert (body["solid"], body["learning"], body["total_reviews"], body["retention_30d"]) == (0, 0, 0, None)
    assert sum(p["reviews"] for p in body["per_day"]) == 0

    as_user("u2", "Autre")
    body = client.get("/api/stats").json()
    assert (body["solid"], body["learning"], body["total_reviews"], body["retention_30d"]) == (1, 1, 1, 1.0)
    assert (body["solid_meaning"], body["solid_reading"]) == (1, 0)
    assert u1.id != u2.id


def test_due_cards_tiebreak_by_id(client, as_user, db):
    as_user()
    make_items(db, 3)
    client.get("/api/me")
    u = me(db)
    db.add_all([srs.new_card(u.id, i, NOW - timedelta(hours=1)) for i in (3, 1, 2)])
    db.commit()
    ids = [c["card_id"] for c in client.post("/api/session/start").json()["due"]]
    assert ids == sorted(ids)


def test_start_survives_concurrent_introduction(client, as_user, db, monkeypatch):
    as_user()
    make_items(db, 3)
    client.get("/api/me")
    u = me(db)
    u.new_per_day = 2
    db.commit()
    real_commit = db.commit
    calls = {"n": 0}

    def racing_commit():
        calls["n"] += 1
        if calls["n"] == 1:
            # a concurrent request introduced the same items first
            db.rollback()
            other = [srs.new_card(u.id, i, NOW) for i in (1, 2)]
            db.add_all(other)
            real_commit()
            raise IntegrityError("x", {}, Exception("unique"))
        real_commit()

    monkeypatch.setattr(db, "commit", racing_commit)
    r = client.post("/api/session/start")
    monkeypatch.undo()

    assert r.status_code == 200
    assert db.query(Card).count() == 2
    assert len(r.json()["due"]) == 2


def test_placement_does_not_use_up_new_word_quota(client, as_user, db):
    as_user()
    make_items(db, 30)
    client.get("/api/me")
    me(db).new_per_day = 5
    db.commit()
    known = [f"w{i}" for i in range(1, 11)]
    client.post("/api/placement", json={"known": known, "unknown": []})

    new = client.post("/api/session/start").json()["new"]

    assert [c["item"]["slug"] for c in new] == [f"w{i}" for i in range(11, 16)]


def _set_now(when):
    from app.main import app
    from app.services.clock import get_now

    app.dependency_overrides[get_now] = lambda: when


def test_story_words_start_tomorrow_three_per_day(client, as_user, db):
    as_user()
    make_items(db, 30)
    story_words = [f"w{i}" for i in range(1, 8)]
    make_story(db, story_words)
    client.get("/api/me")
    me(db).new_per_day = 4
    db.commit()
    assert learned(client.post("/api/stories/s1/finish", json={"add_words": True})) == {"added": 7}

    # Today: story words neither due nor eating the quota.
    today = client.post("/api/session/start").json()
    assert [c["item"]["slug"] for c in today["new"]] == ["w8", "w9", "w10", "w11"]
    assert not {c["item"]["slug"] for c in today["due"]} & set(story_words)

    # Due at local midnight (Paris, UTC+1 in December), 3 per day.
    due = {c.item_id: srs.as_utc(c.due) for c in db.query(Card).all()}
    intro = {c.item_id: srs.as_utc(c.introduced_at) for c in db.query(Card).all()}
    by_slug = {i.slug: i.id for i in db.query(Item).all()}
    midnight = datetime(2026, 12, 2, 23, 0, tzinfo=timezone.utc)
    for n, slug in enumerate(story_words):
        expected = midnight + timedelta(days=n // 3)
        assert due[by_slug[slug]] == expected
        assert intro[by_slug[slug]] == expected

    # Tomorrow: the first 3 story words show up and count toward that day's quota.
    _set_now(NOW + timedelta(days=1))
    tomorrow = client.post("/api/session/start").json()
    assert {c["item"]["slug"] for c in tomorrow["due"]} & set(story_words) == {"w1", "w2", "w3"}
    assert [c["item"]["slug"] for c in tomorrow["new"]] == ["w12"]


def test_placement_request_is_capped_at_100(client, as_user, db):
    as_user()
    ok = [f"w{i}" for i in range(100)]
    assert client.post("/api/placement", json={"known": ok, "unknown": []}).status_code == 200
    too_many = ok + ["x"]
    assert client.post("/api/placement", json={"known": too_many, "unknown": []}).status_code == 422
    assert client.post("/api/placement", json={"known": [], "unknown": too_many}).status_code == 422


def _race(db, monkeypatch, competing):
    real_commit = db.commit
    state = {"n": 0}

    def racing_commit():
        state["n"] += 1
        if state["n"] == 1:
            db.rollback()
            competing()
            real_commit()
            raise IntegrityError("x", {}, Exception("unique"))
        real_commit()

    monkeypatch.setattr(db, "commit", racing_commit)


def test_finish_story_survives_concurrent_finish(client, as_user, db, monkeypatch):
    as_user()
    make_items(db, 2)
    s = make_story(db, ("w1", "w2"))
    client.get("/api/me")
    u = me(db)
    _race(db, monkeypatch, lambda: db.add(StoryRead(user_id=u.id, story_id=s.id)))

    r = client.post("/api/stories/s1/finish", json={"add_words": True})

    assert r.status_code == 200
    assert db.query(StoryRead).count() == 1
    assert db.query(Card).count() == 2


def test_placement_survives_concurrent_placement(client, as_user, db, monkeypatch):
    as_user()
    items = make_items(db, 2)
    client.get("/api/me")
    u = me(db)
    _race(db, monkeypatch, lambda: db.add(srs.new_card(u.id, items[0].id, NOW)))

    r = client.post("/api/placement", json={"known": ["w1", "w2"], "unknown": []})

    assert r.status_code == 200
    assert db.query(Card).count() == 2
