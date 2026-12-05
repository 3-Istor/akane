"""Le monde, premiers pas (flag monde): the lock before the session, the switch, the position, the judged steps,
the zone files' checks."""
import copy
import json
import shutil
from datetime import datetime, timedelta, timezone

import pytest

from app.content import monde as content
from app.content.schema import ContentError
from app.models import DayLog, Event, User, WorldPlayer
from app.services import days

NOW = datetime(2026, 12, 5, 17, 30, tzinfo=timezone.utc)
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
    db.add(DayLog(user_id=user.id, day=days.today(NOW)))
    db.commit()


def later(seconds):
    clock["now"] = clock["now"] + timedelta(seconds=seconds)


# ---------------------------------------------------------------- lock and switch


def test_locked_until_the_session_is_done(client, db):
    user = me(client, db)
    assert client.get("/api/monde").json() == {"locked": True}
    assert client.get("/api/monde/content").status_code == 409
    assert client.put("/api/monde/position", json={"zone": "sanctuaire", "x": 7, "y": 27}).status_code == 409
    assert client.post("/api/monde/quests/prologue/steps/bonjour", json={}).status_code == 409
    assert db.get(WorldPlayer, user.id) is None  # nothing written before the session

    session_done(db, user)
    state = client.get("/api/monde").json()
    assert state["locked"] is False
    assert state["zone"] == "sanctuaire"
    assert state["player"]["x"] == 7 and state["player"]["y"] == 28 and state["player"]["name"] == "Brian"
    assert state["player"]["avatar"] == {"character": "kon", "bandana": "vermillon", "hex": "#c63a22", "accessory": None}
    assert state["quests"]["prologue"] == {"step": "bonjour", "done": False, "steps_done": []}
    assert client.get("/api/monde/content").status_code == 200
    assert db.query(Event).filter_by(user_id=user.id, name="monde_open").count() == 1


def test_switched_off_is_403_everywhere(client, db):
    user = me(client, db)
    session_done(db, user)
    assert client.patch("/api/me/settings", json={"flags": {"monde": False}}).status_code == 200
    assert client.get("/api/monde").status_code == 403
    assert client.get("/api/monde/content").status_code == 403
    assert client.put("/api/monde/position", json={"zone": "sanctuaire", "x": 7, "y": 27}).status_code == 403
    assert client.post("/api/monde/quests/prologue/steps/bonjour", json={}).status_code == 403
    assert client.get("/api/me").json()["flags"]["monde"] is False


# ---------------------------------------------------------------- content


def test_content_has_the_zone_and_never_the_right_answer(client, db):
    session_done(db, me(client, db))
    data = client.get("/api/monde/content").json()
    zone = data["zones"]["sanctuaire"]
    assert len(zone["ground"]) == 30 and all(len(r) == 16 for r in zone["ground"])
    assert {"honden", "torii", "kon"} <= set(data["art"])
    assert zone["npcs"][0]["npc"] == "kon"
    choose = data["quests"]["prologue"]["steps"][1]
    assert choose["type"] == "choose"
    assert all(set(o) == {"id", "seg", "fr"} for o in choose["options"])
    assert "ok" not in json.dumps(choose["options"]) and "reply" not in choose
    names = [p.get("name_fr") for p in zone["props"] if p.get("name_fr")]
    assert "Le grand torii" in names


def test_content_speaks_english_when_asked(client, db):
    session_done(db, me(client, db))
    data = client.get("/api/monde/content", headers={"Accept-Language": "en"}).json()
    line = data["quests"]["prologue"]["steps"][0]["lines"][0]
    assert line["fr"] == "Kon! Nice to meet you!"
    glossed = [s for s in line["seg"] if s.get("g")]
    assert glossed[1]["g"].startswith("nice to meet you") and "ge" not in glossed[1]


# ---------------------------------------------------------------- position


def test_position_is_saved_and_read_back(client, db):
    session_done(db, me(client, db))
    client.get("/api/monde")
    later(5)
    response = client.put("/api/monde/position", json={"zone": "sanctuaire", "x": 7, "y": 20, "facing": "e"})
    assert response.status_code == 200
    player = client.get("/api/monde").json()["player"]
    assert (player["x"], player["y"], player["facing"]) == (7, 20, "e")


def test_position_must_be_walkable_and_in_the_zone(client, db):
    session_done(db, me(client, db))
    client.get("/api/monde")
    later(5)
    put = lambda body: client.put("/api/monde/position", json=body).status_code
    assert put({"zone": "sanctuaire", "x": 0, "y": 0}) == 422  # the wood
    assert put({"zone": "sanctuaire", "x": 3, "y": 19}) == 422  # the stream
    assert put({"zone": "sanctuaire", "x": 8, "y": 7}) == 422  # Kon sits there
    assert put({"zone": "sanctuaire", "x": 6, "y": 12}) == 422  # a torii pillar
    assert put({"zone": "sanctuaire", "x": 15, "y": 4}) == 422  # out of the grid's walkable tiles
    assert put({"zone": "sanctuaire", "x": 99, "y": 99}) == 422
    assert put({"zone": "village", "x": 7, "y": 20}) == 422
    assert put({"zone": "sanctuaire", "x": 7, "y": 20, "facing": "up"}) == 422
    assert put({"zone": "sanctuaire", "x": 7, "y": 19}) == 200  # the bridge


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


# ---------------------------------------------------------------- steps


def test_the_prologue_talk_then_choose_judged_by_the_server(client, db):
    user = me(client, db)
    session_done(db, user)
    post = lambda step, answer=None: client.post(f"/api/monde/quests/prologue/steps/{step}", json={"answer": answer})

    assert post("nom", "hajimemashite").status_code == 409  # the talk comes first
    first = post("bonjour").json()
    assert first == {"ok": True, "reply": [], "answer": None, "next": "nom", "done": False}

    wrong = post("nom", "itadakimasu").json()
    assert wrong["ok"] is False and wrong["next"] == "nom" and wrong["answer"] is None
    assert wrong["reply"][0]["fr"] == "Hein ? À table ?"
    again = post("nom", "oyasuminasai").json()
    assert again["ok"] is False and again["answer"] == "hajimemashite"  # shown after the second miss

    right = post("nom", "hajimemashite").json()
    assert right["ok"] is True and right["answer"] == "hajimemashite" and right["next"] == "suite"
    assert post("nom", "hajimemashite").json()["ok"] is True  # replaying a done step changes nothing
    end = post("suite").json()
    assert end["done"] is True and end["next"] is None

    state = client.get("/api/monde").json()["quests"]["prologue"]
    assert state == {"step": None, "done": True, "steps_done": ["bonjour", "nom", "suite"]}
    steps = db.query(Event).filter_by(user_id=user.id, name="monde_step").all()
    assert [e.props["ok"] for e in steps] == [True, False, False, True, True, True]


def test_step_errors(client, db):
    session_done(db, me(client, db))
    client.post("/api/monde/quests/prologue/steps/bonjour", json={})
    assert client.post("/api/monde/quests/nope/steps/bonjour", json={}).status_code == 404
    assert client.post("/api/monde/quests/prologue/steps/nope", json={}).status_code == 404
    assert client.post("/api/monde/quests/prologue/steps/nom", json={"answer": "x"}).status_code == 422
    assert client.post("/api/monde/quests/prologue/steps/nom", json={}).status_code == 422


def test_progress_is_kept_per_learner(client, db):
    a = me(client, db, "a", "Aiko")
    session_done(db, a)
    client.post("/api/monde/quests/prologue/steps/bonjour", json={})
    b = me(client, db, "b", "Ben")
    session_done(db, b)
    assert client.get("/api/monde").json()["quests"]["prologue"]["step"] == "bonjour"


# ---------------------------------------------------------------- zone files


def test_the_repository_world_is_valid():
    world = content.load()
    zone = world.zones["sanctuaire"]
    assert (zone.width, zone.height) == (16, 30)
    assert zone.walkable(7, 28) and not zone.walkable(8, 7)


@pytest.fixture
def world_copy(tmp_path):
    shutil.copytree(content.MONDE_DIR, tmp_path / "monde")
    return tmp_path / "monde"


def rewrite_zone(directory, change):
    path = directory / "zones" / "sanctuaire.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    change(data)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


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
])
def test_zone_checks(world_copy, change, message):
    rewrite_zone(world_copy, change)
    with pytest.raises(ContentError, match=message):
        content.load(world_copy)


def test_a_choose_without_a_right_option_is_refused(world_copy):
    path = world_copy / "quetes" / "prologue.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    for option in data["steps"][1]["options"]:
        option["ok"] = False
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(ContentError, match="no right option"):
        content.load(world_copy)


def test_every_art_has_its_drawings():
    """Each art of art.json has its files in frontend/public/monde (one per season when seasonal)."""
    public = content.MONDE_DIR.parents[2] / "frontend" / "public" / "monde"
    if not public.exists():
        pytest.skip("frontend not here (backend image)")
    for art, meta in content.load().art.items():
        names = [f"{art}-{s}.svg" for s in content.SEASONS] if meta["seasonal"] else [f"{art}.svg"]
        for name in names:
            assert (public / name).exists(), name


def test_segment_words_must_exist(world_copy):
    from app.content.schema import load_words
    from app.content.sync import DEFAULT_CONTENT_DIR

    words = {w.slug for w in load_words(DEFAULT_CONTENT_DIR / "words")}
    assert content.load(world_copy, words).quests["prologue"]
    path = world_copy / "pnj" / "kon.json"
    path.write_text(path.read_text(encoding="utf-8").replace('"s": "mata"', '"s": "matta"'), encoding="utf-8")
    with pytest.raises(ContentError, match="unknown word 'matta'"):
        content.load(world_copy, words)
