"""Le monde, les voisins (PR 4): who sees whom (zone, 90 s, "Voyager discrètement", never a room), exactly which
fields of a traveller go out (never quests, bag, words, mistakes, nor an address), the six emotes and their limit,
the settings, and the read-only visit of a house its owner opened."""
from datetime import timedelta

from app.models import AnswerLog, Card, Item, Profile, WorldAction, WorldItem, WorldPlayer
from app.services import srs
from app.test_monde import NOW, clock, fixed_now, later, me, session_done  # noqa: F401  (fixed_now: autouse)

TRAVELLER = {"id", "name", "avatar", "x", "y", "facing", "emote", "emote_at", "house"}
AVATAR = {"character", "bandana", "hex", "accessory"}


def enter(client, db, sub, name, zone="village", x=20, y=10):
    """A learner whose session is done, in the world, standing at (x, y) of `zone` (written as the app would leave
    it after walking there)."""
    user = me(client, db, sub=sub, name=name)
    session_done(db, user)
    assert client.get("/api/monde").status_code == 200
    row = db.get(WorldPlayer, user.id)
    row.zone, row.x, row.y, row.seen_at = zone, x, y, clock["now"]
    db.commit()
    return user


def presence(client, zone="village"):
    response = client.get(f"/api/monde/presence?zone={zone}")
    assert response.status_code == 200, response.text
    return response.json()["travellers"]


def test_two_travellers_see_each_other_and_only_the_public_fields(client, db):
    aiko = enter(client, db, "u2", "aiko@corp.fr", x=21, y=12)
    db.add(Profile(user_id=aiko.id, nickname="Aiko", character="mike", bandana="indigo", accessory="mugiwara"))
    # Aiko's private life: a quest under way, objects in the bag and in the house, cards, a typed mistake.
    row = db.get(WorldPlayer, aiko.id)
    row.progress = {"quests": {"prologue": {"steps": ["bonjour"], "tries": {"nom": 3}}}, "flags": ["secret"]}
    item = Item(slug="ame", jp="雨", reading="あめ", meaning_fr="pluie", pos="nom", freq_rank=1)
    db.add(item)
    db.flush()
    card = srs.new_card(aiko.id, item.id, NOW)
    db.add(card)
    db.flush()
    db.add_all([WorldItem(user_id=aiko.id, item_id="ringo-aka", source="test", acquired_at=NOW),
                AnswerLog(user_id=aiko.id, card_id=card.id, item_id=item.id, kind="reading", typed="あま",
                          normalized="あま", verdict="wrong", created_at=NOW)])
    db.commit()
    brian = enter(client, db, "u1", "Brian")
    seen = presence(client)
    assert len(seen) == 1
    t = seen[0]
    assert set(t) == TRAVELLER and set(t["avatar"]) == AVATAR
    assert (t["id"], t["name"], t["x"], t["y"]) == (aiko.id, "Aiko", 21, 12)
    assert t["avatar"]["character"] == "mike" and t["house"] is False and t["emote"] is None
    text = str(seen)
    for private in ("prologue", "bonjour", "secret", "ringo", "'ame'", "雨", "あま", "wrong", "@", "progress", "tries"):
        assert private not in text, private
    # And Aiko sees Brian (never herself).
    me(client, db, sub="u2", name="aiko@corp.fr")
    assert [x["id"] for x in presence(client)] == [brian.id]


def test_a_name_with_an_address_is_never_given(client, db):
    enter(client, db, "u2", "aiko@corp.fr")
    enter(client, db, "u1", "Brian")
    assert presence(client)[0]["name"] is None


def test_only_the_same_zone_and_the_last_90_seconds(client, db):
    shrine = enter(client, db, "u2", "Aiko", zone="sanctuaire", x=8, y=27)
    gone = enter(client, db, "u3", "Rai")
    enter(client, db, "u1", "Brian")
    assert [t["id"] for t in presence(client)] == [gone.id]
    assert presence(client, "sanctuaire") == []  # a zone one is not in: nobody, never watched from afar
    me(client, db, sub="u2", name="Aiko")
    assert presence(client) == []
    assert presence(client, "sanctuaire") == []  # alone at the shrine
    brian = me(client, db, sub="u1", name="Brian")
    row = db.get(WorldPlayer, brian.id)
    row.zone = "sanctuaire"
    db.commit()
    assert [t["id"] for t in presence(client, "sanctuaire")] == [shrine.id]
    row.zone = "village"
    db.commit()
    row = db.get(WorldPlayer, gone.id)
    row.seen_at = clock["now"] - timedelta(seconds=91)
    db.commit()
    assert presence(client) == []
    row.seen_at = clock["now"] - timedelta(seconds=89)
    db.commit()
    assert [t["id"] for t in presence(client)] == [gone.id]


def test_nobody_is_shared_in_a_house(client, db):
    enter(client, db, "u2", "Aiko", zone="maison", x=1, y=6)
    enter(client, db, "u1", "Brian", zone="maison", x=1, y=6)
    assert presence(client, "maison") == []
    assert client.get("/api/monde/presence?zone=nowhere").status_code == 422


def test_a_discreet_traveller_is_never_seen_but_still_sees(client, db):
    enter(client, db, "u2", "Aiko")
    assert client.patch("/api/monde/settings", json={"hidden": True}).json() == {"hidden": True, "house_public": False}
    assert client.get("/api/monde/settings").json()["hidden"] is True
    brian = enter(client, db, "u1", "Brian")
    assert presence(client) == []
    me(client, db, sub="u2", name="Aiko")
    assert [t["id"] for t in presence(client)] == [brian.id]  # she still sees him
    client.patch("/api/monde/settings", json={"hidden": False})
    me(client, db, sub="u1", name="Brian")
    assert len(presence(client)) == 1


def test_settings_from_reglages_do_not_show_one_in_the_world(client, db):
    # Chosen before any visit (no world_players row yet): the row made for it is not "seen".
    aiko = me(client, db, sub="u2", name="Aiko")
    assert client.get("/api/monde/settings").json() == {"hidden": False, "house_public": False}
    assert client.patch("/api/monde/settings", json={"house_public": True}).status_code == 200
    assert db.get(WorldPlayer, aiko.id).house_public
    enter(client, db, "u1", "Brian", zone="sanctuaire", x=8, y=27)
    assert presence(client, "sanctuaire") == []


def test_presence_is_locked_and_switched_off_like_the_world(client, db):
    user = me(client, db)
    assert client.get("/api/monde/presence?zone=village").status_code == 409
    assert client.post("/api/monde/emote", json={"emote": "wave"}).status_code == 409
    session_done(db, user)
    user.flags = {"monde": False}
    db.commit()
    assert client.get("/api/monde/presence?zone=village").status_code == 403
    assert client.get("/api/monde/settings").status_code == 403
    assert client.patch("/api/monde/settings", json={"hidden": True}).status_code == 403


def test_emotes_are_six_shown_a_few_seconds_and_rate_limited(client, db):
    aiko = enter(client, db, "u2", "Aiko")
    assert client.post("/api/monde/emote", json={"emote": "shout"}).status_code == 422
    response = client.post("/api/monde/emote", json={"emote": "bow"})
    assert response.status_code == 200 and response.json()["emote"] == "bow"
    enter(client, db, "u1", "Brian")
    t = presence(client)[0]
    assert (t["id"], t["emote"]) == (aiko.id, "bow") and t["emote_at"]
    later(9)
    db.get(WorldPlayer, aiko.id).seen_at = clock["now"]
    db.commit()
    assert presence(client)[0]["emote"] is None  # past its few seconds
    for kind in ("wave", "bow", "heart", "laugh", "surprise", "sleepy", "wave", "bow", "heart", "laugh"):
        assert client.post("/api/monde/emote", json={"emote": kind}).status_code == 200
    assert client.post("/api/monde/emote", json={"emote": "wave"}).status_code == 429
    assert db.query(WorldAction).filter_by(kind="emote").count() == 11
    later(61)
    assert client.post("/api/monde/emote", json={"emote": "wave"}).status_code == 200


def test_a_house_is_visited_only_when_opened_and_shows_only_its_placed_pieces(client, db):
    aiko = enter(client, db, "u2", "Aiko")
    db.add_all([WorldItem(user_id=aiko.id, item_id="tsukue", source="test", acquired_at=NOW, room="maison", x=2, y=2,
                          rot=0),
                WorldItem(user_id=aiko.id, item_id="ringo-aka", source="secret-bag", acquired_at=NOW)])
    db.commit()
    enter(client, db, "u1", "Brian")
    assert client.get(f"/api/monde/houses/{aiko.id}").status_code == 404  # closed by default
    assert client.get("/api/monde/houses/999999").status_code == 404
    me(client, db, sub="u2", name="Aiko")
    client.patch("/api/monde/settings", json={"house_public": True})
    me(client, db, sub="u1", name="Brian")
    assert presence(client)[0]["house"] is True
    visit = client.get(f"/api/monde/houses/{aiko.id}").json()
    assert set(visit) == {"owner", "room", "pieces"}
    assert visit["owner"]["name"] == "Aiko" and set(visit["owner"]) == {"id", "name", "avatar"}
    assert visit["pieces"] == [{"id": 1, "item": "tsukue", "x": 2, "y": 2, "rot": 0}]
    assert "ringo" not in str(visit) and "secret-bag" not in str(visit)
    # Closed again, or the world switched off on her side: gone.
    me(client, db, sub="u2", name="Aiko")
    client.patch("/api/monde/settings", json={"house_public": False})
    me(client, db, sub="u1", name="Brian")
    assert client.get(f"/api/monde/houses/{aiko.id}").status_code == 404


def test_a_house_of_someone_who_switched_the_world_off_is_closed(client, db):
    aiko = enter(client, db, "u2", "Aiko")
    client.patch("/api/monde/settings", json={"house_public": True})
    aiko.flags = {"monde": False}
    db.commit()
    enter(client, db, "u1", "Brian")
    assert client.get(f"/api/monde/houses/{aiko.id}").status_code == 404


def test_presence_reads_no_card_and_writes_nothing(client, db):
    enter(client, db, "u2", "Aiko")
    enter(client, db, "u1", "Brian")
    before = {m.__tablename__: db.query(m).count() for m in (WorldAction, WorldItem, Card)}
    for _ in range(5):
        presence(client)
    assert {m.__tablename__: db.query(m).count() for m in (WorldAction, WorldItem, Card)} == before
