from datetime import timedelta

from sqlalchemy import select
from app.models import Card, Item, LookupLog, ReviewLog, Story
from app.services import srs
from app.test_more_api import NOW, fixed_now, make_items, make_story, me  # noqa: F401


def learned(r):
    """Response body without the achievements it unlocked (tested in test_profile.py), nor a zero `added_kanji`."""
    body = r.json() if hasattr(r, "json") else r
    return {k: v for k, v in body.items() if k != "unlocked" and not (k == "added_kanji" and v == 0)}


def story_with_s(db):
    s = Story(slug="s1", title_jp="話", title_fr="H", theme="t", level=1, translation_fr="tr",
              segments=[{"t": "a"}, {"t": "水", "r": "みず", "s": "w1"}], word_slugs=["w1"], sort_order=1)
    db.add(s)
    db.commit()
    return s


def test_lookup_creates_row(client, as_user, db):
    as_user()
    make_items(db, 3)
    story_with_s(db)
    r = client.post("/api/lookups", json={"kind": "reading", "item_slug": "w2", "story_slug": "s1", "segment_index": 0})
    assert r.status_code == 204
    row = db.query(LookupLog).one()
    assert (row.kind, row.user_id, row.segment_index) == ("reading", me(db).id, 0)
    assert row.item_id == db.query(Item).filter_by(slug="w2").one().id
    assert row.story_id == db.query(Story).one().id


def test_lookup_links_item_from_segment(client, as_user, db):
    as_user()
    make_items(db, 3)
    story_with_s(db)
    assert client.post("/api/lookups", json={"kind": "meaning", "story_slug": "s1", "segment_index": 1}).status_code == 204
    client.post("/api/lookups", json={"kind": "meaning", "story_slug": "s1", "segment_index": 0})
    client.post("/api/lookups", json={"kind": "meaning", "story_slug": "s1", "segment_index": 99})
    rows = db.query(LookupLog).order_by(LookupLog.id).all()
    assert rows[0].item_id == db.query(Item).filter_by(slug="w1").one().id
    assert rows[1].item_id is None and rows[2].item_id is None


def test_lookup_errors(client, as_user, db):
    as_user()
    make_items(db, 1)
    assert client.post("/api/lookups", json={"kind": "reading", "item_slug": "nope"}).status_code == 422
    assert client.post("/api/lookups", json={"kind": "reading", "story_slug": "nope"}).status_code == 404
    assert client.post("/api/lookups", json={"kind": "other", "item_slug": "w1"}).status_code == 422
    assert client.post("/api/lookups", json={"kind": "reading", "segment_index": -1}).status_code == 422
    assert db.query(LookupLog).count() == 0


def test_stats_lookups_are_per_user_and_ranked(client, as_user, db):
    as_user()
    make_items(db, 8)
    for slug, kind in [("w2", "reading"), ("w2", "meaning"), ("w1", "reading"), ("w3", "reading")]:
        client.post("/api/lookups", json={"kind": kind, "item_slug": slug})
    client.post("/api/lookups", json={"kind": "reading"})  # no item: counted, not ranked
    u = me(db)
    db.add(LookupLog(user_id=u.id, kind="reading", item_id=db.query(Item).filter_by(slug="w4").one().id,
                     created_at=NOW - timedelta(days=31)))
    as_user("u2")
    client.get("/api/me")
    client.post("/api/lookups", json={"kind": "meaning", "item_slug": "w5"})
    db.commit()

    as_user()
    body = client.get("/api/stats").json()
    assert body["lookups_30d"] == {"reading": 4, "meaning": 1}
    assert [t["slug"] for t in body["top_lookups"]] == ["w2", "w1", "w3"]
    assert body["top_lookups"][0] == {"slug": "w2", "jp": "語2", "reading": "r2", "meaning_fr": "m2", "count": 2}

    as_user("u2")
    other = client.get("/api/stats").json()
    assert other["lookups_30d"] == {"reading": 0, "meaning": 1}


def test_stats_top_lookups_max_five(client, as_user, db):
    as_user()
    make_items(db, 8)
    for i in range(1, 8):
        client.post("/api/lookups", json={"kind": "reading", "item_slug": f"w{i}"})
    assert len(client.get("/api/stats").json()["top_lookups"]) == 5


def test_placement_recognized(client, as_user, db):
    as_user()
    make_items(db, 6)
    r = client.post("/api/placement", json={"known": ["w1"], "recognized": ["w2", "w3", "w1", "ghost"]})
    assert learned(r) == {"known_count": 1, "recognized_count": 2}
    cards = {c.item_id: c for c in db.query(Card)}
    assert len(cards) == 3
    w2 = cards[db.query(Item).filter_by(slug="w2").one().id]
    assert w2.verified is False and w2.stability is not None
    assert srs.as_utc(w2.introduced_at).year == 1970
    assert db.query(ReviewLog).count() == 0
    assert client.get("/api/stats").json()["solid"] == 0


def test_placement_recognized_cap(client, as_user, db):
    as_user()
    assert client.post("/api/placement", json={"recognized": [f"x{i}" for i in range(101)]}).status_code == 422
    assert client.post("/api/placement", json={"known": ["w1"]}).json()["recognized_count"] == 0


def test_finish_with_word_slugs_subset(client, as_user, db):
    as_user()
    make_items(db, 4)
    make_story(db, ("w1", "w2", "w3"))
    client.get("/api/me")
    u = me(db)
    db.add(srs.new_card(u.id, db.query(Item).filter_by(slug="w2").one().id, NOW))
    db.commit()
    r = client.post("/api/stories/s1/finish", json={"add_words": True, "word_slugs": ["w3", "w2", "ghost", "w4"]})
    assert learned(r) == {"added": 2}
    got = {db.get(Item, c.item_id).slug for c in db.query(Card)}
    assert got == {"w2", "w3", "w4"}
    assert client.post("/api/stories/s1/finish", json={"add_words": True, "word_slugs": [f"w{i}" for i in range(51)]}).status_code == 422


def test_finish_with_empty_word_slugs_adds_nothing(client, as_user, db):
    as_user()
    make_items(db, 3)
    make_story(db)
    assert learned(client.post("/api/stories/s1/finish", json={"add_words": True, "word_slugs": []})) == {"added": 0}
    assert db.query(Card).count() == 0


def test_story_get_returns_s(client, as_user, db):
    as_user()
    make_items(db, 1)
    story_with_s(db)
    assert client.get("/api/stories/s1").json()["segments"][1]["s"] == "w1"


def test_story_get_returns_dictionary_forms_of_linked_words(client, as_user, db):
    as_user()
    make_items(db, 1)
    story_with_s(db)
    words = client.get("/api/stories/s1").json()["words"]
    item = db.scalar(select(Item).where(Item.slug == "w1"))
    assert words == {"w1": {"jp": item.jp, "reading": item.reading, "meaning_fr": item.meaning_fr}}
