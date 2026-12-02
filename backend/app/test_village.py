"""The village (learners and their activity), la place (shared chat) and the idea box."""
from datetime import datetime, timedelta, timezone

import pytest

from app.models import Achievement, AnswerLog, Card, DayLog, Idea, Item, Message, Profile, Story, StoryRead, User
from app.services import srs, stickers

NOW = datetime(2026, 12, 2, 10, 0, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def fixed_now(monkeypatch):
    from app.config import get_settings
    from app.main import app
    from app.services.clock import get_now

    app.dependency_overrides[get_now] = lambda: NOW
    monkeypatch.setenv("ADMIN_USER_IDS", "1")  # the first user signed in (id 1) is the admin
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def set_now(value):
    from app.main import app
    from app.services.clock import get_now

    app.dependency_overrides[get_now] = lambda: value


def sign_in(client, db, sub, name=None):
    from app.main import app
    from app.security import current_claims

    app.dependency_overrides[current_claims] = lambda: {"sub": sub, "given_name": name or sub}
    client.get("/api/me")
    return db.query(User).filter_by(sub=sub).one()


@pytest.fixture
def three(client, db):
    """admin (id 1, Brian), ana (id 2), leo (id 3); the client ends signed in as ana."""
    admin = sign_in(client, db, "brian", "Brian")
    leo = sign_in(client, db, "leo", "Léo")
    ana = sign_in(client, db, "ana", "Ana")
    assert (admin.id, leo.id, ana.id) == (1, 2, 3)
    return {"admin": admin, "leo": leo, "ana": ana}


def as_(client, db, who):
    return sign_in(client, db, who.sub)


def story(db, slug="yuki-no-tokyo", theme="thé"):
    s = Story(slug=slug, title_jp="雪の東京", title_fr="Tokyo sous la neige", title_en="Snowy Tokyo", theme=theme,
              level=1, segments=[], translation_fr="x", word_slugs=[], sort_order=1)
    db.add(s)
    db.commit()
    return s


def solid_words(db, u, n):
    items = [Item(slug=f"{u.id}-w{i}", jp="語", reading="ご", meaning_fr="mot", pos="nom", freq_rank=i)
             for i in range(n)]
    db.add_all(items)
    db.commit()
    for it in items:
        c = srs.new_card(u.id, it.id, NOW - timedelta(days=30))
        c.state, c.stability, c.difficulty, c.verified = 2, 30.0, 5.0, True
        c.last_review, c.due = NOW - timedelta(days=1), NOW + timedelta(days=30)
        db.add(c)
    db.commit()
    return items


def leo_did_things(db, leo):
    s = story(db)
    db.add(StoryRead(user_id=leo.id, story_id=s.id, finished_at=NOW - timedelta(hours=3)))
    db.add(DayLog(user_id=leo.id, day=(NOW - timedelta(days=1)).date(), completed_at=NOW - timedelta(days=1)))
    db.add(Achievement(user_id=leo.id, key="premiere-seance", unlocked_at=NOW - timedelta(days=1)))
    db.add(Profile(user_id=leo.id, nickname="Léo le renard", character="shika", bandana="indigo",
                   accessory=None, background="sanctuaire", updated_at=NOW))
    db.commit()
    items = solid_words(db, leo, 3)
    # A mistake: never shown to others.
    card = db.query(Card).filter_by(user_id=leo.id).first()
    db.add(AnswerLog(user_id=leo.id, card_id=card.id, item_id=items[0].id, kind="reading", typed="x",
                     normalized="x", verdict="wrong", created_at=NOW - timedelta(hours=1)))
    db.commit()
    return s


# ---------------------------------------------------------------- village


def test_village_needs_a_signed_in_user(client):
    assert client.get("/api/village").status_code == 401


def test_village_lists_learners_with_public_names_and_recent_activity(client, db, three):
    leo_did_things(db, three["leo"])
    r = client.get("/api/village")
    assert r.status_code == 200
    body = r.json()
    assert body["me"] == three["ana"].id
    names = {x["id"]: x for x in body["learners"]}
    assert set(names) == {1, 2, 3}
    leo = names[three["leo"].id]
    assert leo["name"] == "Léo le renard"
    assert leo["avatar"] == {"character": "shika", "bandana": "indigo", "accessory": None, "background": "sanctuaire"}
    assert leo["seals"] == 1 and leo["recent_seals"][0]["kanji"] == "初"
    assert names[three["ana"].id]["me"] is True
    # The most recently active comes first; no counts used for the order.
    assert body["learners"][0]["id"] == three["leo"].id
    kinds = [(a["kind"], a["user_id"]) for a in body["activity"]]
    assert ("story", three["leo"].id) in kinds and ("achievement", three["leo"].id) in kinds
    assert ("session", three["leo"].id) in kinds
    read = next(a for a in body["activity"] if a["kind"] == "story")
    assert read["story"]["title_jp"] == "雪の東京"
    assert read["id"].startswith("story:")


def test_village_never_shows_an_email_as_a_name(client, db):
    sign_in(client, db, "x", "someone@example.com")
    body = client.get("/api/village").json()
    assert body["learners"][0]["name"] is None
    assert "example.com" not in str(body)


def test_villager_card_shows_activity_but_never_mistakes_or_detailed_stats(client, db, three):
    leo_did_things(db, three["leo"])
    r = client.get(f"/api/village/{three['leo'].id}")
    assert r.status_code == 200
    card = r.json()
    assert set(card) == {"id", "name", "me", "avatar", "since", "sessions", "stories_read", "words_retained",
                         "achievements", "companions", "activity"}
    assert (card["sessions"], card["stories_read"], card["words_retained"]) == (1, 1, 3)
    assert [a["key"] for a in card["achievements"]] == ["premiere-seance"]
    assert card["companions"] == ["kon", "yuki"]
    text = str(card)
    assert "wrong" not in text and "retention" not in text and "leo" not in text  # not even the account sub


def test_villager_card_of_an_unknown_user_is_404(client, db, three):
    assert client.get("/api/village/999").status_code == 404


def test_react_to_someone_elses_activity_toggles(client, db, three):
    leo_did_things(db, three["leo"])
    target = next(a["id"] for a in client.get("/api/village").json()["activity"] if a["kind"] == "story")

    r = client.post("/api/village/reactions", json={"target": target, "reaction": "sugoi"})
    assert r.status_code == 200
    assert r.json() == {"target": target, "reactions": [{"reaction": "sugoi", "count": 1, "mine": True}]}

    as_(client, db, three["admin"])
    client.post("/api/village/reactions", json={"target": target, "reaction": "sugoi"})
    act = next(a for a in client.get("/api/village").json()["activity"] if a["id"] == target)
    assert act["reactions"] == [{"reaction": "sugoi", "count": 2, "mine": True}]

    r = client.post("/api/village/reactions", json={"target": target, "reaction": "sugoi"})  # again: removed
    assert r.json()["reactions"] == [{"reaction": "sugoi", "count": 1, "mine": False}]


def test_reactions_are_checked(client, db, three):
    leo_did_things(db, three["leo"])
    target = client.get("/api/village").json()["activity"][0]["id"]
    assert client.post("/api/village/reactions", json={"target": target, "reaction": "lol"}).status_code == 422
    assert client.post("/api/village/reactions", json={"target": "story:999", "reaction": "sugoi"}).status_code == 404
    assert client.post("/api/village/reactions", json={"target": "nope:1", "reaction": "sugoi"}).status_code == 422
    as_(client, db, three["leo"])
    assert client.post("/api/village/reactions", json={"target": target, "reaction": "sugoi"}).status_code == 422


# ---------------------------------------------------------------- la place


def test_place_needs_a_signed_in_user(client):
    assert client.get("/api/place").status_code == 401
    assert client.post("/api/place", json={"body": "x"}).status_code == 401


def test_post_and_read_messages_as_plain_text(client, db, three):
    r = client.post("/api/place", json={"body": "  <b>こんにちは</b>\x07 !  "})
    assert r.status_code == 201
    msg = r.json()
    assert msg["body"] == "<b>こんにちは</b> !"  # kept as text, control characters dropped, trimmed
    assert msg["author"]["name"] == "Ana" and msg["mine"] is True and msg["can_delete"] is True

    as_(client, db, three["leo"])
    r = client.post("/api/place", json={"sticker": "kon-wave"})
    assert r.status_code == 201 and r.json()["body"] == "" and r.json()["sticker"] == "kon-wave"

    page = client.get("/api/place").json()
    assert [m["sticker"] for m in page["messages"]] == [None, "kon-wave"]
    assert page["messages"][0]["mine"] is False and page["messages"][0]["can_delete"] is False
    assert page["cursor"]


def test_polling_returns_only_new_messages_and_deletions(client, db, three):
    first = client.post("/api/place", json={"body": "un"}).json()
    page = client.get("/api/place").json()
    cursor = page["cursor"]

    set_now(NOW + timedelta(seconds=5))
    second = client.post("/api/place", json={"body": "deux"}).json()
    assert client.delete(f"/api/place/{first['id']}").status_code == 204

    page = client.get("/api/place", params={"after": first["id"], "since": cursor}).json()
    assert [m["id"] for m in page["messages"]] == [second["id"]]
    assert page["deleted"] == [first["id"]]
    # A deleted message is gone from the list, and its text is gone from the database.
    assert [m["id"] for m in client.get("/api/place").json()["messages"]] == [second["id"]]
    assert db.get(Message, first["id"]).body == ""


def test_message_limits(client, db, three):
    assert client.post("/api/place", json={"body": "x" * 501}).status_code == 422
    assert client.post("/api/place", json={"body": "   "}).status_code == 422
    assert client.post("/api/place", json={}).status_code == 422
    assert client.post("/api/place", json={"sticker": "giphy-cat"}).status_code == 422
    assert client.post("/api/place", json={"body": "x" * 500}).status_code == 201


def test_rate_limit_per_user(client, db, three):
    for i in range(6):
        assert client.post("/api/place", json={"body": f"m{i}"}).status_code == 201
    r = client.post("/api/place", json={"body": "trop"})
    assert r.status_code == 429
    # Someone else is not slowed down.
    as_(client, db, three["leo"])
    assert client.post("/api/place", json={"body": "moi"}).status_code == 201
    # A minute later it works again.
    as_(client, db, three["ana"])
    set_now(NOW + timedelta(seconds=61))
    assert client.post("/api/place", json={"body": "encore"}).status_code == 201


def test_cannot_delete_someone_elses_message_but_admin_can(client, db, three):
    mine = client.post("/api/place", json={"body": "à moi"}).json()
    as_(client, db, three["leo"])
    assert client.delete(f"/api/place/{mine['id']}").status_code == 403
    as_(client, db, three["admin"])
    page = client.get("/api/place").json()
    assert page["messages"][0]["can_delete"] is True
    assert client.delete(f"/api/place/{mine['id']}").status_code == 204
    assert client.delete(f"/api/place/{mine['id']}").status_code == 404
    assert client.delete("/api/place/999").status_code == 404
    assert db.get(Message, mine["id"]).deleted_by == three["admin"].id


# ---------------------------------------------------------------- idea box


def test_post_and_list_ideas(client, db, three):
    r = client.post("/api/ideas", json={"body": "Un mode sombre", "category": "idee", "mood": "joie",
                                        "screen": "home"})
    assert r.status_code == 201
    idea = r.json()
    assert idea["status"] == "nouvelle" and idea["votes"] == 0 and idea["mine"] is True
    assert idea["screen"] == "home"
    as_(client, db, three["leo"])
    listed = client.get("/api/ideas").json()["ideas"]
    assert listed[0]["body"] == "Un mode sombre" and listed[0]["mine"] is False
    assert listed[0]["screen"] is None  # where the author was is for the author and the admins
    assert listed[0]["author"]["name"] == "Ana"
    as_(client, db, three["admin"])
    assert client.get("/api/ideas").json()["ideas"][0]["screen"] == "home"


def test_idea_validation(client, db, three):
    assert client.post("/api/ideas", json={"body": ""}).status_code == 422
    assert client.post("/api/ideas", json={"body": "x" * 1001}).status_code == 422
    assert client.post("/api/ideas", json={"body": "ok", "category": "nope"}).status_code == 422
    assert client.post("/api/ideas", json={"body": "ok", "mood": "nope"}).status_code == 422
    assert client.post("/api/ideas", json={"body": "ok"}).status_code == 201


def test_ideas_are_rate_limited(client, db, three):
    for i in range(10):
        assert client.post("/api/ideas", json={"body": f"idée {i}"}).status_code == 201
    assert client.post("/api/ideas", json={"body": "une de trop"}).status_code == 429


def test_one_vote_per_user_and_never_on_your_own_idea(client, db, three):
    idea = client.post("/api/ideas", json={"body": "Plus d'histoires"}).json()
    assert client.put(f"/api/ideas/{idea['id']}/vote").status_code == 422
    as_(client, db, three["leo"])
    r = client.put(f"/api/ideas/{idea['id']}/vote")
    assert r.status_code == 200 and r.json()["votes"] == 1 and r.json()["voted"] is True
    assert client.put(f"/api/ideas/{idea['id']}/vote").json()["votes"] == 1  # still one
    r = client.delete(f"/api/ideas/{idea['id']}/vote")
    assert r.json()["votes"] == 0 and r.json()["voted"] is False
    assert client.put("/api/ideas/999/vote").status_code == 404


def test_only_an_admin_sets_the_status(client, db, three):
    idea = client.post("/api/ideas", json={"body": "Des kanji"}).json()
    assert client.patch(f"/api/ideas/{idea['id']}", json={"status": "faite"}).status_code == 403
    as_(client, db, three["admin"])
    assert client.patch(f"/api/ideas/{idea['id']}", json={"status": "peut-etre"}).status_code == 422
    r = client.patch(f"/api/ideas/{idea['id']}", json={"status": "prevue"})
    assert r.status_code == 200 and r.json()["status"] == "prevue"
    assert client.patch("/api/ideas/999", json={"status": "faite"}).status_code == 404
    assert db.get(Idea, idea["id"]).status == "prevue"


def test_delete_an_idea_own_or_admin(client, db, three):
    idea = client.post("/api/ideas", json={"body": "Effacez-moi"}).json()
    other = client.post("/api/ideas", json={"body": "Et moi"}).json()
    as_(client, db, three["leo"])
    assert client.delete(f"/api/ideas/{idea['id']}").status_code == 403
    as_(client, db, three["ana"])
    assert client.delete(f"/api/ideas/{idea['id']}").status_code == 204
    as_(client, db, three["admin"])
    assert client.delete(f"/api/ideas/{other['id']}").status_code == 204
    assert client.delete(f"/api/ideas/{other['id']}").status_code == 404
    assert client.get("/api/ideas").json()["ideas"] == []


# ---------------------------------------------------------------- catalogue


def test_sticker_catalogue():
    ids = stickers.STICKERS
    assert len(ids) == len(set(ids)) >= 20
    assert "kon-wave" in ids and "word-ganbatte" in ids
    assert set(stickers.REACTIONS) == {"ganbatte", "sugoi", "otsukare", "clap", "party", "sakura"}


def test_usage_events_of_the_village_are_accepted(client, db, three):
    r = client.post("/api/events", json={"events": [{"name": n} for n in ("place_post", "village_react", "idea_post")]})
    assert r.status_code == 204


# ---------------------------------------------------------------- review: access, input bounds, names


@pytest.mark.parametrize("method,url", [
    ("get", "/api/village/1"), ("post", "/api/village/reactions"), ("delete", "/api/place/1"),
    ("get", "/api/ideas"), ("post", "/api/ideas"), ("put", "/api/ideas/1/vote"), ("delete", "/api/ideas/1/vote"),
    ("patch", "/api/ideas/1"), ("delete", "/api/ideas/1"),
])
def test_every_village_route_needs_a_signed_in_user(client, method, url):
    kwargs = {"json": {}} if method in ("post", "patch") else {}
    assert getattr(client, method)(url, **kwargs).status_code == 401


def test_odd_ids_and_targets_are_refused_not_crashed(client, db, three):
    for target in ("story:²", "story:٣", "story:99999999999", "story:-1", "story:"):
        assert client.post("/api/village/reactions", json={"target": target, "reaction": "sugoi"}).status_code == 422
    assert client.get("/api/village/2147483648").status_code == 422
    assert client.get("/api/village/0").status_code == 422
    assert client.delete("/api/place/2147483648").status_code == 422
    assert client.put("/api/ideas/2147483648/vote").status_code == 422
    assert client.get("/api/place", params={"after": 2**31}).status_code == 422


def test_a_deletion_just_before_the_cursor_is_still_seen(client, db, three):
    first = client.post("/api/place", json={"body": "un"}).json()
    client.delete(f"/api/place/{first['id']}")  # deleted at NOW by a pod whose clock lags a little
    cursor = (NOW + timedelta(seconds=2)).isoformat()
    page = client.get("/api/place", params={"after": first["id"], "since": cursor}).json()
    assert page["deleted"] == [first["id"]]


def test_html_and_bidi_in_a_message_stay_inert_text(client, db, three):
    r = client.post("/api/place", json={"body": "<img src=x onerror=alert(1)>‮\x07ok"})
    assert r.status_code == 201
    assert r.json()["body"] == "<img src=x onerror=alert(1)>ok"  # stored as text, React shows it as text


def test_nickname_is_sanitized_and_never_an_address(client, db, three):
    base = {"character": "kon", "bandana": "vermillon", "accessory": None, "background": "sanctuaire"}
    assert client.put("/api/profile", json={**base, "nickname": "ana@corp.fr"}).status_code == 422
    r = client.put("/api/profile", json={**base, "nickname": " A‮na\n\tla\x00 fourmi "})
    assert r.status_code == 200
    assert r.json()["nickname"] == "Ana la fourmi"
    assert client.put("/api/profile", json={**base, "nickname": "‮⁦"}).status_code == 422


def test_a_stored_nickname_that_looks_like_an_address_is_not_shown(client, db, three):
    db.add(Profile(user_id=three["leo"].id, nickname="leo@corp.fr"))
    db.commit()
    body = client.get("/api/village").json()
    leo = next(x for x in body["learners"] if x["id"] == three["leo"].id)
    assert leo["name"] == "Léo"
    assert "corp.fr" not in str(body)
