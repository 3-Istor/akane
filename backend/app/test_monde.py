"""Le monde (flag monde): the lock before the session, the switch, the position and the way between zones, every
step type judged by the server (right and wrong), rewards and inventory, the 90 % rule, the `monde` pack's words,
no FSRS row ever written, and the content checks of `make monde-check`."""
import copy
import json
import shutil
from datetime import datetime, timedelta, timezone

import pytest

from app.content import monde as content
from app.content.schema import ContentError
from app.models import Card, DayLog, Event, Item, ReviewLog, User, WorldItem, WorldPlayer
from app.services import days, srs

NOW = datetime(2026, 12, 5, 17, 30, tzinfo=timezone.utc)  # 18:30 in Paris: the evening
clock = {"now": NOW}


@pytest.fixture(autouse=True)
def fixed_now():
    from app.main import app
    from app.services.clock import get_now

    clock["now"] = NOW
    app.dependency_overrides[get_now] = lambda: clock["now"]
    yield


def me(client, db, sub="u1", name="Brian") -> User:
    from app.main import app
    from app.security import current_claims

    app.dependency_overrides[current_claims] = lambda: {"sub": sub, "given_name": name}
    client.get("/api/me")
    return db.query(User).filter_by(sub=sub).one()


def session_done(db, user):
    db.add(DayLog(user_id=user.id, day=days.today(clock["now"])))
    db.commit()


def later(seconds):
    clock["now"] = clock["now"] + timedelta(seconds=seconds)


def step(client, quest, step_id, answer=None):
    return client.post(f"/api/monde/quests/{quest}/steps/{step_id}", json={"answer": answer})


def walk_to(client, zone, x, y):
    later(2)
    response = client.put("/api/monde/position", json={"zone": zone, "x": x, "y": y})
    assert response.status_code == 200, response.text


RIGHT = {  # a right answer for every step of the pilot, in the evening
    "prologue": {"nom": "hajimemashite"},
    "pilote-1-aisatsu": {"tsuru": "konbanwa", "panneau": "ichiba", "obaachan": "konbanwa", "gensan": "konbanwa"},
    "pilote-2-ringo": {"choisir": {"ringo-aka": 3}, "donner": {"ringo-aka": 3}, "lecon": "aoi"},
}


def play(client, quest_id, until=None):
    """Plays a quest of the repository with the right answers (walking down to the village when a step asks)."""
    quest = content.content().quests[quest_id]
    for s in quest.steps:
        if s.id == until:
            return
        if s.type == "go":
            zone = content.content().zones[s.zone]
            if s.zone == "village":
                walk_to(client, "village", 19, 3)
            place = zone.place(s.place) if s.place else zone.spawn
            walk_to(client, s.zone, place.x, place.y)
        response = step(client, quest_id, s.id, RIGHT.get(quest_id, {}).get(s.id))
        assert response.status_code == 200, (s.id, response.text)
        assert response.json()["ok"], s.id


@pytest.fixture
def synced(db):
    from app.content.sync import DEFAULT_CONTENT_DIR, sync

    sync(db, DEFAULT_CONTENT_DIR)
    return db


# ---------------------------------------------------------------- lock and switch


def test_locked_until_the_session_is_done(client, db):
    user = me(client, db)
    assert client.get("/api/monde").json() == {"locked": True}
    assert client.get("/api/monde/content").status_code == 409
    assert client.put("/api/monde/position", json={"zone": "sanctuaire", "x": 7, "y": 27}).status_code == 409
    assert step(client, "prologue", "bonjour").status_code == 409
    assert client.post("/api/monde/words", json={"slugs": ["monde-noren"]}).status_code == 409
    assert db.get(WorldPlayer, user.id) is None  # nothing written before the session

    session_done(db, user)
    state = client.get("/api/monde").json()
    assert state["locked"] is False
    assert state["zone"] == "sanctuaire" and state["daypart"] == "soir"
    assert state["player"]["x"] == 7 and state["player"]["y"] == 28 and state["player"]["name"] == "Brian"
    assert state["player"]["avatar"] == {"character": "kon", "bandana": "vermillon", "hex": "#c63a22", "accessory": None}
    assert state["quests"]["prologue"] == {"step": "bonjour", "done": False, "steps_done": [], "status": "open"}
    assert state["quests"]["pilote-1-aisatsu"]["status"] == "hidden"
    assert state["inventory"] == [] and state["flags"] == [] and state["words"] == []
    assert client.get("/api/monde/content").status_code == 200
    assert db.query(Event).filter_by(user_id=user.id, name="monde_open").count() == 1


def test_switched_off_is_403_everywhere(client, db):
    user = me(client, db)
    session_done(db, user)
    assert client.patch("/api/me/settings", json={"flags": {"monde": False}}).status_code == 200
    assert client.get("/api/monde").status_code == 403
    assert client.get("/api/monde/content").status_code == 403
    assert client.put("/api/monde/position", json={"zone": "sanctuaire", "x": 7, "y": 27}).status_code == 403
    assert step(client, "prologue", "bonjour").status_code == 403
    assert client.post("/api/monde/words", json={"slugs": ["monde-noren"]}).status_code == 403
    assert client.get("/api/me").json()["flags"]["monde"] is False


# ---------------------------------------------------------------- content


def test_content_has_the_zones_and_never_the_right_answer(client, db):
    session_done(db, me(client, db))
    data = client.get("/api/monde/content").json()
    zone = data["zones"]["sanctuaire"]
    assert len(zone["ground"]) == 30 and all(len(r) == 16 for r in zone["ground"])
    village = data["zones"]["village"]
    assert (len(village["ground"][0]), len(village["ground"])) == (40, 64)
    assert {n["npc"] for n in village["npcs"]} == {"kon", "tsuru", "obaachan", "rai", "gensan", "yuki", "mike",
                                                   "shika", "kero", "kuma"}
    assert {"honden", "torii", "kon", "obaachan", "etal-ringo", "eki"} <= set(data["art"])
    assert data["items"]["ringo-aka"]["word"] == "ringo"
    assert [a["id"] for a in data["signs"]["carrefour"]["arrows"]] == ["eki", "jinja", "ichiba"]
    text = json.dumps(data["quests"], ensure_ascii=False)
    for key in ("ok", "ok_if", "reply", "reply_ko", "want", "answers", "build", "after", "wrong", "gives", "distractors"):
        assert f'"{key}":' not in text, key
    pick = next(s for s in data["quests"]["pilote-2-ringo"]["steps"] if s["id"] == "choisir")
    assert pick["board"] == [{"obj": "ringo-aka", "n": 5}, {"obj": "ringo-ao", "n": 4}] and pick["prop"] == "etal-ringo"
    build = next(s for s in data["quests"]["kon-oyatsu"]["steps"] if s["type"] == "build")
    assert sorted(build["tiles"]) == sorted(["さかな", "を", "ひとつ", "ください", "みっつ", "りんご"])
    line = data["quests"]["prologue"]["steps"][0]["lines"][0]
    assert line["audio"].startswith("kon/") and len(line["audio"]) == 16
    village_line = next(s for s in data["quests"]["prologue"]["steps"] if s["id"] == "village")["lines"][1]
    assert "{name}" in village_line["fr"] and "audio" not in village_line  # no voice knows a name


def test_content_speaks_english_when_asked(client, db):
    session_done(db, me(client, db))
    data = client.get("/api/monde/content", headers={"Accept-Language": "en"}).json()
    line = data["quests"]["prologue"]["steps"][0]["lines"][0]
    assert line["fr"] == "Kon! Nice to meet you!"
    glossed = [s for s in line["seg"] if s.get("g")]
    assert glossed[1]["g"].startswith("nice to meet you") and "ge" not in glossed[1]
    assert data["items"]["ringo-ao"]["fr"].startswith("a green apple")


# ---------------------------------------------------------------- position and zones


def test_position_is_saved_and_read_back(client, db):
    session_done(db, me(client, db))
    client.get("/api/monde")
    walk_to(client, "sanctuaire", 7, 20)
    player = client.get("/api/monde").json()["player"]
    assert (player["x"], player["y"]) == (7, 20)


def test_position_must_be_walkable_and_in_the_zone(client, db):
    session_done(db, me(client, db))
    client.get("/api/monde")
    later(5)
    put = lambda body: client.put("/api/monde/position", json=body).status_code
    assert put({"zone": "sanctuaire", "x": 0, "y": 0}) == 422  # the wood
    assert put({"zone": "sanctuaire", "x": 3, "y": 19}) == 422  # the stream
    assert put({"zone": "sanctuaire", "x": 8, "y": 7}) == 422  # Kon sits there
    assert put({"zone": "sanctuaire", "x": 6, "y": 12}) == 422  # a torii pillar
    assert put({"zone": "sanctuaire", "x": 99, "y": 99}) == 422
    assert put({"zone": "lune", "x": 7, "y": 20}) == 422
    assert put({"zone": "village", "x": 3, "y": 33}) == 422  # the rails
    assert put({"zone": "sanctuaire", "x": 7, "y": 20, "facing": "up"}) == 422
    assert put({"zone": "sanctuaire", "x": 7, "y": 19}) == 200  # the bridge


def test_one_goes_down_to_the_village_by_the_path_and_back(client, db):
    user = me(client, db)
    session_done(db, user)
    client.get("/api/monde")
    later(2)
    assert client.put("/api/monde/position", json={"zone": "village", "x": 19, "y": 16}).status_code == 422  # not a landing
    walk_to(client, "village", 19, 3)  # the shrine's exit lands there
    assert client.get("/api/monde").json()["zone"] == "village"
    walk_to(client, "village", 19, 16)
    walk_to(client, "sanctuaire", 7, 27)
    row = db.get(WorldPlayer, user.id)
    db.refresh(row)
    assert (row.zone, row.x, row.y) == ("sanctuaire", 7, 27)


def test_position_is_throttled(client, db):
    session_done(db, me(client, db))
    client.get("/api/monde")
    later(2)
    assert client.put("/api/monde/position", json={"zone": "sanctuaire", "x": 7, "y": 20}).status_code == 200
    later(0.3)
    assert client.put("/api/monde/position", json={"zone": "sanctuaire", "x": 7, "y": 21}).status_code == 429
    assert client.put("/api/monde/position", json={"zone": "sanctuaire", "x": 7, "y": 20}).status_code == 200  # still here
    later(1.5)
    assert client.put("/api/monde/position", json={"zone": "sanctuaire", "x": 7, "y": 21}).status_code == 200


# ---------------------------------------------------------------- steps, one type at a time


def test_talk_always_passes_and_choose_is_judged_with_the_answer_after_two_misses(client, db):
    user = me(client, db)
    session_done(db, user)
    assert step(client, "prologue", "nom", "hajimemashite").status_code == 409  # the talk comes first
    first = step(client, "prologue", "bonjour").json()
    assert first["ok"] is True and first["next"] == "nom" and first["reply"] == []

    wrong = step(client, "prologue", "nom", "itadakimasu").json()
    assert wrong["ok"] is False and wrong["next"] == "nom" and wrong["answer"] is None and wrong["miss"] == "option"
    assert wrong["reply"][0]["fr"] == "Hein ? À table ?"
    again = step(client, "prologue", "nom", "oyasuminasai").json()
    assert again["ok"] is False and again["answer"] == "hajimemashite"  # shown after the second miss
    right = step(client, "prologue", "nom", "hajimemashite").json()
    assert right["ok"] is True and right["answer"] == "hajimemashite" and right["next"] == "suite"
    assert step(client, "prologue", "nom", "hajimemashite").json()["ok"] is True  # replaying changes nothing
    steps = db.query(Event).filter_by(user_id=user.id, name="monde_step").all()
    assert [e.props["ok"] for e in steps] == [True, False, False, True, True]


def test_the_greeting_of_the_real_hour_is_the_right_one(client, db):
    session_done(db, me(client, db))
    play(client, "prologue")
    play(client, "pilote-1-aisatsu", until="tsuru")
    morning = step(client, "pilote-1-aisatsu", "tsuru", "ohayou").json()  # 18:30 in Paris: not the morning
    assert morning["ok"] is False and morning["reply"][0]["fr"].startswith("Hi hi. Ce n'est pas")
    bye = step(client, "pilote-1-aisatsu", "tsuru", "sayounara").json()
    assert bye["ok"] is False and bye["answer"] == "konbanwa"
    assert step(client, "pilote-1-aisatsu", "tsuru", "konbanwa").json()["ok"] is True


def test_the_morning_greeting_is_right_in_the_morning(client, db):
    clock["now"] = datetime(2026, 12, 6, 7, 30, tzinfo=timezone.utc)  # 8:30 in Paris
    session_done(db, me(client, db))
    play(client, "prologue")
    play(client, "pilote-1-aisatsu", until="tsuru")
    assert step(client, "pilote-1-aisatsu", "tsuru", "konbanwa").json()["ok"] is False
    assert step(client, "pilote-1-aisatsu", "tsuru", "ohayou").json()["ok"] is True


def test_go_is_right_once_the_player_is_in_the_zone(client, db):
    session_done(db, me(client, db))
    play(client, "prologue", until="descendre")
    away = step(client, "prologue", "descendre").json()
    assert away["ok"] is False and away["miss"] == "elsewhere"
    walk_to(client, "village", 19, 3)
    there = step(client, "prologue", "descendre").json()
    assert there["ok"] is True and there["next"] == "village"


def test_read_judges_the_arrow_of_the_sign(client, db):
    session_done(db, me(client, db))
    play(client, "prologue")
    play(client, "pilote-1-aisatsu", until="panneau")
    wrong = step(client, "pilote-1-aisatsu", "panneau", "eki").json()
    assert wrong["ok"] is False and wrong["reply"][0]["fr"] == "Par là, c'est la gare."
    assert step(client, "pilote-1-aisatsu", "panneau", "lune").status_code == 422
    right = step(client, "pilote-1-aisatsu", "panneau", "ichiba").json()
    assert right["ok"] is True and right["next"] == "obaachan"


def test_the_pilot_gives_its_rewards_and_offers_its_new_words(client, synced):
    db = synced
    user = me(client, db)
    session_done(db, user)
    play(client, "prologue")
    state = client.get("/api/monde").json()
    assert state["quests"]["prologue"]["status"] == "done" and state["quests"]["pilote-1-aisatsu"]["status"] == "open"
    play(client, "pilote-1-aisatsu", until="fin")
    end = step(client, "pilote-1-aisatsu", "fin").json()
    assert end["done"] is True
    assert end["rewards"] == [{"item": "noren", "n": 1}, {"flag": "nom-ecrit"}]
    assert end["inventory"] == [{"item": "noren", "n": 1}]
    assert [w["slug"] for w in end["offer"]] == ["monde-noren"]
    assert db.query(Event).filter_by(user_id=user.id, name="monde_quest_done").count() == 2
    again = step(client, "pilote-1-aisatsu", "fin").json()
    assert again["rewards"] == [] and again["inventory"] == [{"item": "noren", "n": 1}]  # never twice


def test_pick_then_give_the_red_apples(client, db):
    session_done(db, me(client, db))
    play(client, "prologue")
    play(client, "pilote-1-aisatsu")
    play(client, "pilote-2-ringo", until="choisir")
    green = step(client, "pilote-2-ringo", "choisir", {"ringo-ao": 3}).json()
    assert green["ok"] is False and green["miss"] == "obj" and green["reply"][0]["fr"] == "Hein ? Je voudrais des rouges."
    two = step(client, "pilote-2-ringo", "choisir", {"ringo-aka": 2}).json()
    assert two["ok"] is False and two["miss"] == "count" and two["answer"] == {"ringo-aka": 3}
    assert step(client, "pilote-2-ringo", "choisir", {"ringo-aka": 9}).status_code == 422  # not that many there
    assert step(client, "pilote-2-ringo", "choisir", {"banane": 1}).status_code == 422
    assert step(client, "pilote-2-ringo", "choisir", "ringo-aka").status_code == 422
    picked = step(client, "pilote-2-ringo", "choisir", {"ringo-aka": 3, "ringo-ao": 0}).json()
    assert picked["ok"] is True and picked["granted"] == [{"item": "ringo-aka", "n": 3}]
    assert {"item": "ringo-aka", "n": 3} in picked["inventory"]

    assert step(client, "pilote-2-ringo", "donner", {"kago-ringo": 1}).status_code == 422  # not in the bag
    noren = step(client, "pilote-2-ringo", "donner", {"noren": 1}).json()
    assert noren["ok"] is False and noren["miss"] == "obj"
    short = step(client, "pilote-2-ringo", "donner", {"ringo-aka": 2}).json()
    assert short["ok"] is False and short["miss"] == "count"
    given = step(client, "pilote-2-ringo", "donner", {"ringo-aka": 3}).json()
    assert given["ok"] is True and given["reply"][0]["fr"] == "Merci ! Bon appétit à moi !"
    assert {i["item"] for i in given["inventory"]} == {"noren"}

    assert step(client, "pilote-2-ringo", "lecon", "akai").json()["ok"] is False
    # Green is green: みどり is right too, and Obaachan then says its name is あおりんご.
    lesson = step(client, "pilote-2-ringo", "lecon", "midori").json()
    assert lesson["ok"] is True and "あおりんご" in "".join(s["t"] for s in lesson["reply"][0]["seg"])
    end = step(client, "pilote-2-ringo", "fin").json()
    assert end["done"] is True and {"item": "kago-ringo", "n": 1} in end["inventory"]


def side_quest_ready(client, db):
    """The side quest's words all known (a meaning card each), the pilot played."""
    user = db.query(User).one()
    quest = content.content().quests["kon-oyatsu"]
    for item in db.query(Item).filter(Item.slug.in_(quest.known_words())):
        db.add(srs.new_card(user.id, item.id, NOW - timedelta(days=3)))
    db.commit()
    play(client, "prologue")
    play(client, "pilote-1-aisatsu")
    play(client, "pilote-2-ringo")


def test_listen_build_and_give_in_the_side_quest(client, synced):
    db = synced
    session_done(db, me(client, db))
    side_quest_ready(client, db)
    assert step(client, "kon-oyatsu", "faim").json()["ok"] is True
    walk_to(client, "village", 8, 27)
    assert step(client, "kon-oyatsu", "marche").json()["ok"] is True
    wrong = step(client, "kon-oyatsu", "ecouter", "ringo-aka").json()
    assert wrong["ok"] is False and wrong["reply"][0]["fr"] == "Pas ça. Encore une fois !"
    assert step(client, "kon-oyatsu", "ecouter", "noren").status_code == 422  # not on the board
    assert step(client, "kon-oyatsu", "ecouter", "sakana").json()["ok"] is True

    bad = step(client, "kon-oyatsu", "commander", "りんごを みっつ ください").json()
    assert bad["ok"] is False and bad["answer"] is None
    bad2 = step(client, "kon-oyatsu", "commander", "さかなを みっつ ください").json()
    assert bad2["answer"] == "さかなをひとつください。"  # the model, after two misses
    built = step(client, "kon-oyatsu", "commander", "魚を一つください。").json()  # kanji count too
    assert built["ok"] is True and built["granted"] == [{"item": "sakana", "n": 1}]

    assert step(client, "kon-oyatsu", "donner", {"ringo-aka": 1}).status_code == 422
    end = step(client, "kon-oyatsu", "donner", {"sakana": 1}).json()
    assert end["ok"] is True and end["done"] is True and end["rewards"] == [{"flag": "kon-oyatsu"}]
    assert "kon-oyatsu" in end["flags"] and not any(i["item"] == "sakana" for i in end["inventory"])


def test_build_accepts_kana_kanji_and_polite_alternatives():
    from app.services.monde import build_matches

    answers = content.content().quests["kon-oyatsu"].step("commander").build
    assert build_matches("さかなをひとつください", answers)
    assert build_matches("サカナ を ひとつ ください！", answers)
    assert build_matches("魚を一つお願いします", answers)
    assert not build_matches("さかなをください", answers)
    assert not build_matches("", answers)


def test_steps_are_refused_out_of_order_and_unknown(client, db):
    session_done(db, me(client, db))
    step(client, "prologue", "bonjour")
    assert step(client, "nope", "bonjour").status_code == 404
    assert step(client, "prologue", "nope").status_code == 404
    assert step(client, "prologue", "nom", "x").status_code == 422
    assert step(client, "prologue", "nom").status_code == 422
    assert step(client, "prologue", "suite").status_code == 409
    assert step(client, "pilote-1-aisatsu", "kon").status_code == 409  # the quest is not open yet


def test_progress_is_kept_per_learner(client, db):
    a = me(client, db, "a", "Aiko")
    session_done(db, a)
    step(client, "prologue", "bonjour")
    b = me(client, db, "b", "Ben")
    session_done(db, b)
    assert client.get("/api/monde").json()["quests"]["prologue"]["step"] == "bonjour"


# ---------------------------------------------------------------- the 90 % rule and the rhythm


def test_a_quest_is_hidden_until_ninety_percent_of_its_words_are_known(client, synced):
    db = synced
    user = me(client, db)
    session_done(db, user)
    play(client, "prologue")
    play(client, "pilote-1-aisatsu")
    play(client, "pilote-2-ringo")
    quest = content.content().quests["kon-oyatsu"]
    words = quest.known_words()
    hidden = client.get("/api/monde").json()["quests"]["kon-oyatsu"]
    assert hidden["status"] == "hidden" and hidden["why"] == "words" and hidden["soon"] == words[0]
    assert step(client, "kon-oyatsu", "faim").status_code == 409
    items = {i.slug: i for i in db.query(Item).filter(Item.slug.in_(words))}
    need = -(-len(words) * 9 // 10)  # 90 %, rounded up
    for slug in words[:need - 1]:
        db.add(srs.new_card(user.id, items[slug].id, NOW - timedelta(days=1)))
    db.add(srs.new_card(user.id, items[words[need - 1]].id, NOW + timedelta(days=1)))  # not introduced yet
    db.commit()
    assert client.get("/api/monde").json()["quests"]["kon-oyatsu"]["status"] == "hidden"
    db.query(Card).filter_by(user_id=user.id, item_id=items[words[need - 1]].id).update({"introduced_at": NOW - timedelta(days=1)})
    db.commit()
    assert client.get("/api/monde").json()["quests"]["kon-oyatsu"]["status"] == "open"


def test_the_starters_need_no_known_word(client, db):
    session_done(db, me(client, db))
    play(client, "prologue")
    assert client.get("/api/monde").json()["quests"]["pilote-1-aisatsu"]["status"] == "open"


# ---------------------------------------------------------------- FSRS untouched, the pack's words


def test_playing_never_writes_a_review_nor_a_card(client, synced):
    db = synced
    user = me(client, db)
    session_done(db, user)
    side_quest_ready(client, db)
    cards = {c.id: (c.due, c.stability, c.state, c.last_review) for c in db.query(Card).filter_by(user_id=user.id)}
    reviews = db.query(ReviewLog).count()
    step(client, "kon-oyatsu", "faim")
    walk_to(client, "village", 8, 27)
    step(client, "kon-oyatsu", "marche")
    step(client, "kon-oyatsu", "ecouter", "yasai")
    step(client, "kon-oyatsu", "ecouter", "sakana")
    step(client, "kon-oyatsu", "commander", "さかなをひとつください")
    step(client, "kon-oyatsu", "donner", {"sakana": 1})
    db.expire_all()
    assert db.query(ReviewLog).count() == reviews == 0
    after = {c.id: (c.due, c.stability, c.state, c.last_review) for c in db.query(Card).filter_by(user_id=user.id)}
    assert after == cards


def test_the_new_words_met_go_to_the_reviews_three_a_day_from_tomorrow(client, synced):
    db = synced
    user = me(client, db)
    session_done(db, user)
    assert client.post("/api/monde/words", json={"slugs": ["monde-noren"]}).json()["added"] == 0  # not met yet
    play(client, "prologue")
    play(client, "pilote-1-aisatsu")
    play(client, "pilote-2-ringo")
    words = client.get("/api/monde").json()["words"]
    assert [w["slug"] for w in words] == ["monde-suzu", "monde-noren", "monde-kago", "monde-midori"]
    assert words[1]["jp"] == "のれん" and words[1]["in_reviews"] is False
    added = client.post("/api/monde/words", json={"slugs": ["monde-suzu", "monde-noren", "monde-kago", "monde-midori",
                                                           "ringo", "nope"]}).json()
    assert added["added"] == 4 and all(w["in_reviews"] for w in added["words"])
    cards = db.query(Card).join(Item).filter(Card.user_id == user.id, Item.kind == "pack").order_by(Card.due).all()
    assert len(cards) == 4 and all(c.kind == srs.MEANING for c in cards)
    tomorrow = days.today(NOW) + timedelta(days=1)
    assert [days.today(srs.as_utc(c.due)) for c in cards] == [tomorrow] * 3 + [tomorrow + timedelta(days=1)]
    assert client.post("/api/monde/words", json={"slugs": ["monde-noren"]}).json()["added"] == 0  # once
    assert db.query(ReviewLog).count() == 0


# ---------------------------------------------------------------- the dev server's debug


def test_debug_items_only_on_the_dev_server(client, db, monkeypatch):
    from app.config import Settings
    from app.services import monde as monde_service

    session_done(db, me(client, db))
    assert client.post("/api/monde/debug/items", json={"item": "sakana"}).status_code == 404
    # No environment variable can turn it on in a deployed pod: it is not a setting.
    monkeypatch.setenv("MONDE_DEBUG", "true")
    assert not hasattr(Settings(), "monde_debug")
    assert client.post("/api/monde/debug/items", json={"item": "sakana"}).status_code == 404
    monkeypatch.setattr(monde_service, "DEBUG", True)
    assert client.post("/api/monde/debug/items", json={"item": "sakana"}).json()["inventory"] == [{"item": "sakana", "n": 1}]
    assert client.post("/api/monde/debug/items", json={"item": "nope"}).status_code == 422
    assert client.get("/api/monde").json()["quests"]["kon-oyatsu"]["status"] == "open"  # every quest open
    assert db.query(WorldItem).count() == 1


# ---------------------------------------------------------------- content files


def test_the_repository_world_is_valid_with_every_word_checked():
    from app.content.monde_check import CONTENT, vocab
    from app.content.packs import load_packs
    from app.content.schema import load_words

    words = load_words(CONTENT / "words")
    known, pack = vocab(words, load_packs(CONTENT / "packs", {w.slug for w in words}, {w.freq_rank for w in words}))
    world = content.load(content.MONDE_DIR, known, pack)
    zone = world.zones["sanctuaire"]
    assert (zone.width, zone.height) == (16, 30)
    assert zone.walkable(7, 28) and not zone.walkable(8, 7)
    assert {"prologue", "pilote-1-aisatsu", "pilote-2-ringo", "pilote-3-isu", "kon-oyatsu"} < set(world.quests)
    assert sum(q.kind == "daily" for q in world.quests.values()) >= 10  # PR 5: ten requests of the day to start
    assert len(world.secrets) == 20  # the twenty secrets of the bible
    assert {s.type for q in world.quests.values() for s in q.steps} == set(content.STEP_TYPES)
    assert content.warnings(world, known) == []


@pytest.fixture
def world_copy(tmp_path):
    shutil.copytree(content.MONDE_DIR, tmp_path / "monde")
    return tmp_path / "monde"


@pytest.fixture
def vocab():
    from app.content.monde_check import CONTENT, vocab as make
    from app.content.packs import load_packs
    from app.content.schema import load_words

    words = load_words(CONTENT / "words")
    return make(words, load_packs(CONTENT / "packs", {w.slug for w in words}, {w.freq_rank for w in words}))


def rewrite(directory, name, change):
    path = directory / name
    data = json.loads(path.read_text(encoding="utf-8"))
    change(data)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def rewrite_zone(directory, change):
    rewrite(directory, "zones/sanctuaire.json", change)


def test_an_uneven_ground_is_refused(world_copy):
    rewrite_zone(world_copy, lambda z: z["ground"].__setitem__(3, z["ground"][3] + "."))
    with pytest.raises(ContentError, match="different lengths"):
        content.load(world_copy)


@pytest.mark.parametrize("change, message", [
    (lambda z: z["ground"].__setitem__(0, "?" + z["ground"][0][1:]), "not in the legend"),
    (lambda z: z["props"][0].__setitem__("art", "pagode"), "unknown art"),
    (lambda z: z["props"][1].__setitem__("x", 40), "out of the zone"),
    (lambda z: z.__setitem__("spawn", {"x": 0, "y": 0}), "spawn"),
    (lambda z: z["npcs"][0].__setitem__("npc", "tanuki"), "unknown inhabitant"),
    (lambda z: z["props"][0].__setitem__("x", 7.25), "half tile"),
    (lambda z: z["props"].append(copy.deepcopy(z["props"][2])), "duplicate prop"),
    (lambda z: z["exits"][0]["to"].__setitem__("zone", "lune"), "unknown zone"),
    (lambda z: z["exits"][0]["to"].update(x=3, y=33), "not walkable there"),
])
def test_zone_checks(world_copy, change, message):
    rewrite_zone(world_copy, change)
    with pytest.raises(ContentError, match=message):
        content.load(world_copy)


def _village_npc(name, x, y):
    def change(z):
        next(n for n in z["npcs"] if n["npc"] == name).update(x=x, y=y)
    return change


@pytest.mark.parametrize("change, message", [
    (_village_npc("kon", 22, 8), "'kon' at \\(22, 8\\) is hidden behind 'kusunoki'"),  # behind the camphor tree
    (_village_npc("gensan", 23, 22), "'gensan' stands on the footprint of 'lanterne-v2'"),
])
def test_an_inhabitant_is_never_hidden_by_a_prop(world_copy, change, message):
    rewrite(world_copy, "zones/village.json", change)
    with pytest.raises(ContentError, match=message):
        content.load(world_copy)


def quest_change(world_copy, quest, change):
    rewrite(world_copy, f"quetes/{quest}.json", change)


def find(q, step_id):
    return next(s for s in q["steps"] if s["id"] == step_id)


def test_a_choose_without_a_right_option_is_refused(world_copy):
    def change(q):
        for option in q["steps"][1]["options"]:
            option["ok"] = False
    quest_change(world_copy, "prologue", change)
    with pytest.raises(ContentError, match="no right option"):
        content.load(world_copy)


@pytest.mark.parametrize("quest, change, message", [
    # an unknown word, and a word of Akane used without being declared
    ("pilote-2-ringo", lambda q: find(q, "rai")["lines"][0]["seg"][0].__setitem__("s", "banane"), "unknown word 'banane'"),
    ("pilote-2-ringo", lambda q: q["words"].remove("mittsu"), "word 'mittsu' not declared in words"),
    # a word of the monde pack not declared as a new word
    ("pilote-2-ringo", lambda q: q["new_words"].remove("monde-kago"), "new word 'monde-kago' not declared"),
    # a Japanese segment that is neither a word nor glossed
    ("pilote-2-ringo", lambda q: find(q, "rai")["lines"][2]["seg"].append({"t": "ぶどう"}), "neither a word"),
    # more than 2 new words
    ("pilote-2-ringo", lambda q: q["new_words"].append("monde-noren"), "3 new_words, 2 at most"),
    # a missing object
    ("pilote-2-ringo", lambda q: find(q, "choisir")["board"].append({"obj": "banane", "n": 2}), "unknown object 'banane'"),
    ("pilote-2-ringo", lambda q: q["rewards"].append({"item": "banane"}), "rewards an unknown object"),
    # steps without exit
    ("pilote-2-ringo", lambda q: find(q, "choisir")["want"].__setitem__("count", 6), "a step without exit"),
    ("pilote-2-ringo", lambda q: find(q, "donner").__setitem__("count", 4), "nothing before brings as many"),
    ("pilote-1-aisatsu", lambda q: find(q, "tsuru")["options"][2]["ok_if"].__setitem__("daypart_in", ["soir"]),
     "no right option in the nuit"),
    ("pilote-1-aisatsu", lambda q: find(q, "panneau")["answers"][0].__setitem__("ok", False), "no right arrow"),
    ("kon-oyatsu", lambda q: find(q, "ecouter")["want"].__setitem__("obj", "noren"), "not on the board"),
    ("kon-oyatsu", lambda q: find(q, "marche").__setitem__("place", "lune"), "unknown place"),
    # impossible conditions
    ("kon-oyatsu", lambda q: q["requires"].__setitem__("flag", "jamais"), "never given by a reward"),
    ("kon-oyatsu", lambda q: q["requires"].__setitem__("daypart_in", []), "never true"),
    ("kon-oyatsu", lambda q: q["requires"].__setitem__("quests_done", ["kon-oyatsu"]), "requires itself"),
])
def test_the_validator_refuses(world_copy, vocab, quest, change, message):
    quest_change(world_copy, quest, change)
    with pytest.raises(ContentError, match=message):
        content.load(world_copy, *vocab)


def test_every_art_has_its_drawings():
    """Each art of art.json has its files in frontend/public/monde (one per season when seasonal), and each object
    its icon (or the furoshiki bundle exists for it)."""
    public = content.MONDE_DIR.parents[2] / "frontend" / "public" / "monde"
    if not public.exists():
        pytest.skip("frontend not here (backend image)")
    world = content.load()
    for art, meta in world.art.items():
        if ":" in art:  # obj:<name> and room:<zone>: frames of an atlas (test_house.py checks them)
            continue
        names = [f"{art}-{s}.svg" for s in content.SEASONS] if meta["seasonal"] else [f"{art}.svg"]
        names += [f"{p}.svg" for p in (meta.get("parts") or {}).values() if isinstance(p, str)]
        for name in names:
            assert (public / name).exists(), name
    assert (public / "objets" / "furoshiki.svg").exists()
    for obj in world.items.values():
        assert obj.art is None or (public / "objets" / f"{obj.art}.svg").exists(), obj.id
    for zone in world.zones.values():
        if zone.atlas:
            assert all((public / f"{zone.atlas}@{n}x.{ext}").exists() for n in (2, 3) for ext in ("webp", "json"))
        else:
            assert all((public / f"{zone.id}-sol-{s}.svg").exists() for s in content.SEASONS)


def test_a_model_quest_is_never_loaded(world_copy):
    assert "ma-quete" not in content.load(world_copy).quests
    assert (world_copy / "quetes" / "_modele.json").exists()


def test_audio_keys_change_with_the_text_and_the_voice():
    voice = content.Voice(speaker="zundamon", pitch=0.03)
    a = content.audio_key("kon", voice, "コン！")
    assert a == content.audio_key("kon", voice, "コン！") and len(a) == 12
    assert a != content.audio_key("kon", voice, "コン？")
    assert a != content.audio_key("kon", content.Voice(speaker="zundamon"), "コン！")
