"""L'expédition survie (flag survival): the survival word pack and the private expedition log."""
import json
from datetime import datetime, timedelta, timezone

import pytest

from app.content.packs import load_packs, pack_by_slug
from app.content.schema import ContentError, load_words
from app.content.sync import DEFAULT_CONTENT_DIR, sync
from app.models import Card, Event, ExpeditionLog, Item, User
from app.services import srs

NOW = datetime(2026, 12, 2, 10, 0, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def fixed_now():
    from app.main import app
    from app.services.clock import get_now

    app.dependency_overrides[get_now] = lambda: NOW
    yield


def me(client, db, sub="u1", name="Brian"):
    from app.main import app
    from app.security import current_claims

    app.dependency_overrides[current_claims] = lambda: {"sub": sub, "given_name": name}
    client.get("/api/me")
    return db.query(User).filter_by(sub=sub).one()


@pytest.fixture
def synced(db):
    sync(db, DEFAULT_CONTENT_DIR)
    db.commit()
    return db


# ---------------------------------------------------------------- content


def test_the_repository_pack_is_valid_and_about_eighty_words():
    words = load_words(DEFAULT_CONTENT_DIR / "words")
    packs = load_packs(DEFAULT_CONTENT_DIR / "packs", {w.slug for w in words}, {w.freq_rank for w in words})
    survie = next(p for p in packs if p.slug == "survie")
    assert 75 <= len(survie.words) <= 90
    assert sum(w.first_night for w in survie.words) == 15
    for w in survie.new_words():
        assert w.meaning_en and w.example_jp and w.example_fr and w.example_en, w.slug
    assert {g.id for g in survie.groups} == {w.group for w in survie.words}


def write_pack(tmp_path, words, groups=None):
    d = tmp_path / "packs"
    d.mkdir()
    pack = {"slug": "p", "title_fr": "P", "title_en": "P",
            "groups": groups or [{"id": "g", "name_fr": "G", "name_en": "G", "jp": "群"}], "words": words}
    (d / "p.json").write_text(json.dumps(pack, ensure_ascii=False), encoding="utf-8")
    return d


NEW = {"slug": "p-a", "jp": "斧", "reading": "おの", "meaning_fr": "hache", "pos": "nom", "freq_rank": 9001,
       "tags": [], "group": "g"}


@pytest.mark.parametrize("words, message", [
    ([{"ref": "nope", "group": "g"}], "no such word"),
    ([{**NEW, "group": "x"}], "unknown group"),
    ([{**NEW, "slug": "ki"}], "slug already used"),
    ([{**NEW, "freq_rank": 1}], "freq_rank 1 already used"),
    ([NEW, NEW], "twice in the pack"),
    ([{**NEW, "meaning_fr": "a — b"}], "em dash"),
    ([{**NEW, "reading": "ono"}], "reading"),
])
def test_broken_packs_stop_the_sync(tmp_path, words, message):
    d = write_pack(tmp_path, words)
    with pytest.raises(ContentError, match=message):
        load_packs(d, {"ki"}, {1})


def test_sync_loads_new_pack_words_as_kind_pack(synced):
    axe = synced.query(Item).filter_by(slug="survie-ono").one()
    assert axe.kind == "pack"
    assert "pack-survie" in axe.tags and "survie-outils" in axe.tags and "in-game-ui" in axe.tags
    # Referenced words stay ordinary words.
    assert synced.query(Item).filter_by(slug="ki").one().kind == "word"


def test_pack_words_never_come_as_daily_new_words_or_in_the_placement(client, synced):
    me(client, synced).new_per_day = 30
    synced.commit()
    new = client.post("/api/session/start").json()["new"]
    assert new and not any(c["item"]["slug"].startswith("survie-") for c in new)
    placement = client.get("/api/placement").json()["items"]
    assert not any(i["slug"].startswith("survie-") for i in placement)


# ---------------------------------------------------------------- the pack


def test_survival_lists_the_pack_by_group(client, synced):
    me(client, synced)
    body = client.get("/api/survival").json()
    assert body["slug"] == "survie" and body["title"] == "Le kit de survie"
    assert [g["id"] for g in body["groups"]][0] == "blocs"
    words = [w for g in body["groups"] for w in g["words"]]
    assert body["total"] == len(words) and body["added"] == 0
    ki = next(w for w in words if w["slug"] == "ki")
    assert ki["in_game"] is True and ki["in_reviews"] is False
    assert set(ki) == {"slug", "jp", "reading", "meaning_fr", "example_jp", "example_fr", "in_game", "first_night",
                       "in_reviews"}
    assert sum(w["first_night"] for w in words) == 15


def test_survival_in_english(client, synced):
    me(client, synced)
    body = client.get("/api/survival", headers={"Accept-Language": "en"}).json()
    assert body["title"] == "The survival kit" and body["groups"][0]["name"] == "Blocks and materials"
    words = {w["slug"]: w for g in body["groups"] for w in g["words"]}
    assert words["survie-ono"]["meaning_fr"] == "axe"


def test_adding_words_spreads_them_three_a_day_from_tomorrow(client, synced):
    u = me(client, synced)
    slugs = ["survie-ono", "survie-ken", "survie-bou", "survie-yumi", "ki"]

    r = client.post("/api/survival/words", json={"slugs": slugs + ["unknown", "eki"]})

    assert r.status_code == 200 and r.json() == {"added": 5}
    cards = synced.query(Card).filter_by(user_id=u.id).order_by(Card.due).all()
    assert len(cards) == 5 and all(c.kind == "meaning" for c in cards)
    dues = sorted({srs.as_utc(c.due) for c in cards})
    assert len(dues) == 2 and dues[0] > NOW and dues[1] - dues[0] == timedelta(days=1)
    assert synced.query(Event).filter_by(user_id=u.id, name="survival_add").one().props == {"n": 5}
    # Again: nothing more, and later adds go after the ones waiting.
    assert client.post("/api/survival/words", json={"slugs": slugs}).json() == {"added": 0}
    client.post("/api/survival/words", json={"slugs": ["survie-ya"]})
    last = synced.query(Card).join(Item).filter(Item.slug == "survie-ya").one()
    assert last.due >= max(c.due for c in cards)
    body = client.get("/api/survival").json()
    assert body["added"] == 6


def test_added_pack_words_come_back_in_the_session(client, synced):
    u = me(client, synced)
    client.post("/api/survival/words", json={"slugs": ["survie-ono"]})
    from app.main import app
    from app.services.clock import get_now

    app.dependency_overrides[get_now] = lambda: NOW + timedelta(days=1, hours=1)
    u.new_per_day = 0
    synced.commit()
    due = client.post("/api/session/start").json()["due"]
    assert [c["item"]["slug"] for c in due] == ["survie-ono"]


def test_add_words_bounds(client, synced):
    me(client, synced)
    assert client.post("/api/survival/words", json={"slugs": []}).status_code == 422
    assert client.post("/api/survival/words", json={"slugs": ["a"] * 101}).status_code == 422


# ---------------------------------------------------------------- the log


def test_log_entry_with_matched_words(client, synced):
    u = me(client, synced)

    r = client.post("/api/survival/log", json={"words": [" たいまつ ", "松明", "ぞんび?"], "note": "Première nuit\nsurvécue."})

    assert r.status_code == 201
    body = r.json()
    assert body["note"] == "Première nuit survécue."
    assert [w["text"] for w in body["words"]] == ["たいまつ", "松明", "ぞんび?"]
    assert body["words"][0]["match"]["slug"] == "survie-taimatsu"
    assert body["words"][1]["match"]["meaning_fr"] == "torche"
    assert body["words"][2]["match"] is None
    zombie = client.post("/api/survival/log", json={"words": ["ぞんび"]}).json()
    assert zombie["words"][0]["match"]["slug"] == "survie-zonbi"  # katakana word typed in hiragana
    assert synced.query(Event).filter_by(user_id=u.id, name="expedition_log").first().props == {"words": 3, "note": True}
    assert client.get("/api/survival/log").json()["entries"][-1]["id"] == body["id"]


def test_log_bounds(client, synced):
    me(client, synced)
    post = lambda body: client.post("/api/survival/log", json=body).status_code
    assert post({"words": [], "note": ""}) == 422
    assert post({"words": ["a", "b", "c", "d"], "note": ""}) == 422
    assert post({"words": ["あ" * 21], "note": ""}) == 422
    assert post({"words": ["   "], "note": ""}) == 422
    assert post({"words": ["あ"], "note": "x" * 201}) == 422
    assert post({"words": ["あ"]}) == 201


def test_log_newest_first_and_deletion(client, synced):
    me(client, synced)
    a = client.post("/api/survival/log", json={"words": ["木"], "note": "a"}).json()["id"]
    from app.main import app
    from app.services.clock import get_now

    app.dependency_overrides[get_now] = lambda: NOW + timedelta(hours=1)
    b = client.post("/api/survival/log", json={"words": ["石"], "note": "b"}).json()["id"]
    assert [e["id"] for e in client.get("/api/survival/log").json()["entries"]] == [b, a]
    assert client.delete(f"/api/survival/log/{a}").status_code == 204
    assert [e["id"] for e in client.get("/api/survival/log").json()["entries"]] == [b]
    assert client.delete(f"/api/survival/log/{a}").status_code == 404


def test_privacy_the_log_is_private(client, synced):
    me(client, synced, "u2", "Ami")
    theirs = client.post("/api/survival/log", json={"words": ["木"], "note": "secret"}).json()["id"]

    me(client, synced, "u1", "Brian")
    assert client.get("/api/survival/log").json() == {"entries": []}
    assert client.delete(f"/api/survival/log/{theirs}").status_code == 404
    assert synced.query(ExpeditionLog).filter_by(id=theirs).one().note == "secret"
    # Nor do they show in the village card of the other learner.
    other = synced.query(User).filter_by(sub="u2").one()
    assert "secret" not in client.get(f"/api/village/{other.id}").text


def test_switched_off_the_kit_says_so_and_nothing_is_added(client, synced):
    me(client, synced)
    entry = client.post("/api/survival/log", json={"words": ["木"], "note": ""}).json()["id"]
    assert client.get("/api/survival").json()["on"] is True
    client.patch("/api/me/settings", json={"flags": {"survival": False}})

    assert client.get("/api/survival").json()["on"] is False
    assert client.post("/api/survival/words", json={"slugs": ["survie-genboku"]}).status_code == 409
    assert client.post("/api/survival/log", json={"words": ["石"], "note": ""}).status_code == 409
    assert synced.query(Card).count() == 0
    # The learner's own entries stay theirs to read and delete.
    assert [e["id"] for e in client.get("/api/survival/log").json()["entries"]] == [entry]
    assert client.delete(f"/api/survival/log/{entry}").status_code == 204


def test_survival_needs_login(client):
    assert client.get("/api/survival").status_code == 401
    assert client.get("/api/survival/log").status_code == 401


def test_pack_file_is_read_by_the_app():
    assert pack_by_slug("survie").slug == "survie"
    assert pack_by_slug("nope") is None
