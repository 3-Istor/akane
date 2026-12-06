"""Le monde, ma maison (PR 3): the layout's rules (bounds, surfaces, overlaps, objects owned), the spatial relations
of a `place` step (まえ, うしろ, よこ, うえ, した, なか) judged right and wrong, chapter 3 of the pilot, the seals that
give objects, the rate limit of the world's writes, the `go` step judged at its place, the `listen` step that never
names its answer, and the weight of the house's textures."""
import json
from pathlib import Path

import pytest

from app.content import monde as content
from app.models import Achievement, Event, WorldAction, WorldItem
from app.services import house
from app.test_monde import NOW, clock, fixed_now, synced, later, me, play, session_done, step, walk_to  # noqa: F401  (fixed_now: autouse; synced: a fixture)

ZONE = lambda: content.content().zones["maison"]  # noqa: E731
ITEMS = lambda: content.content().items  # noqa: E731


def piece(id_, item, x, y, rot=0):
    return house.Piece(id=id_, item=ITEMS()[item], x=x, y=y, rot=rot)


def refused(pieces, code):
    with pytest.raises(house.LayoutError) as e:
        house.check(ZONE(), pieces)
    assert e.value.code == code, e.value.code


# ---------------------------------------------------------------- the layout's rules (pure)


def test_a_cosy_layout_is_accepted():
    layout = house.check(ZONE(), [
        piece(1, "tsukue", 2, 2), piece(2, "isu-aka", 2, 3), piece(3, "yunomi", 3, 2), piece(4, "chouchin", 1, 0),
        piece(5, "teeburu", 6, 5), piece(6, "kago-ringo", 9, 2), piece(7, "ringo-aka", 9, 2), piece(8, "kaban", 3, 2),
        piece(9, "noren", 2, 1), piece(10, "tana", 7, 2), piece(11, "hana", 8, 2),
    ])
    assert layout.support == {3: 1, 7: 6, 11: 10}
    assert layout.tucked == {8: 1}


@pytest.mark.parametrize("pieces, code", [
    ([piece(1, "tsukue", 9, 3)], "out"),  # two tiles wide from the last column
    ([piece(1, "isu-aka", 3, -1)], "out"),
    ([piece(1, "isu-aka", 3, 1)], "surface"),  # a chair on the wall
    ([piece(1, "chouchin", 3, 4)], "surface"),  # a lantern on the floor
    ([piece(1, "chouchin", 6, 0)], "window"),
    ([piece(1, "yunomi", 5, 5)], "support"),  # a cup on the tatami, no table under it
    ([piece(1, "tsukue", 2, 2), piece(2, "isu-aka", 3, 2)], "overlap"),
    ([piece(1, "tsukue", 2, 2), piece(2, "yunomi", 2, 2), piece(3, "hana", 2, 2)], "overlap"),
    ([piece(1, "isu-aka", 1, 6)], "doorway"),  # the spawn
    ([piece(1, "isu-aka", 2, 7)], "doorway"),  # the genkan
    ([piece(1, "isu-aka", 1, 7)], "doorway"),  # the exit
    ([piece(1, "tana", 4, 4, rot=1)], "turn"),  # a shelf does not turn
    ([piece(1, "isu-aka", 4, 4), piece(1, "isu-kuro", 6, 4)], "twice"),
])
def test_a_layout_is_refused(pieces, code):
    refused(pieces, code)


def test_a_turned_piece_takes_its_turned_footprint():
    assert piece(1, "tsukue", 4, 3, rot=1).tiles() == {(4, 3), (4, 4)}
    house.check(ZONE(), [piece(1, "tsukue", 9, 3, rot=1)])  # one tile wide once turned
    refused([piece(1, "tsukue", 9, 7, rot=3)], "out")


# ---------------------------------------------------------------- relations (pure)


def judge(rel, pieces, target, ref):
    layout = house.check(ZONE(), pieces)
    return house.relation(rel, layout.pieces[target], layout.pieces[ref], layout)


@pytest.mark.parametrize("rel, chair, ok", [
    ("mae", (2, 3), True), ("mae", (3, 3), True), ("mae", (4, 3), False), ("mae", (2, 4), False),
    ("yoko", (4, 2), True), ("yoko", (1, 2), True), ("yoko", (2, 3), False),
    ("ushiro", (2, 3), False),
])
def test_mae_yoko_ushiro_from_a_desk_facing_south(rel, chair, ok):
    assert judge(rel, [piece(1, "tsukue", 2, 2), piece(2, "isu-aka", *chair)], 2, 1) is ok


def test_the_front_turns_with_the_reference():
    # A desk turned to face west (rot 1) on two tiles (4, 4) and (4, 5): its front is the column x = 3.
    assert judge("mae", [piece(1, "tsukue", 4, 4, rot=1), piece(2, "isu-aka", 3, 5)], 2, 1)
    assert not judge("mae", [piece(1, "tsukue", 4, 4, rot=1), piece(2, "isu-aka", 5, 5)], 2, 1)
    assert judge("ushiro", [piece(1, "tsukue", 4, 4, rot=1), piece(2, "isu-aka", 5, 5)], 2, 1)
    assert judge("mae", [piece(1, "tsukue", 4, 4, rot=2), piece(2, "isu-aka", 5, 3)], 2, 1)  # facing north


def test_ue_naka_shita():
    pieces = [piece(1, "tsukue", 2, 2), piece(2, "yunomi", 3, 2), piece(3, "kago-ringo", 5, 5),
              piece(4, "ringo-aka", 5, 5), piece(5, "isu-chiisai", 2, 2), piece(6, "teeburu", 6, 6)]
    assert judge("ue", pieces, 2, 1) and not judge("ue", pieces, 2, 6)
    assert judge("naka", pieces, 4, 3) and not judge("naka", pieces, 2, 1)  # a desk holds nothing in it
    assert judge("shita", pieces, 5, 1) and not judge("shita", pieces, 5, 6)
    assert not judge("mae", pieces, 5, 1)  # tucked under the desk is not in front of it
    assert house.hint("mae", house.check(ZONE(), pieces).pieces[1])["tiles"] == [[2, 3], [3, 3]]


# ---------------------------------------------------------------- the house through the API


def ready(client, db):
    user = me(client, db)
    session_done(db, user)
    assert client.get("/api/monde").status_code == 200
    return user


def give(db, user, item, n=1):
    rows = [WorldItem(user_id=user.id, item_id=item, source="test", acquired_at=NOW) for _ in range(n)]
    db.add_all(rows)
    db.commit()
    return [r.id for r in rows]


def test_the_house_is_saved_whole_and_the_rest_goes_back_to_the_bag(client, db):
    user = ready(client, db)
    desk, = give(db, user, "tsukue")
    cup, = give(db, user, "yunomi")
    apple, = give(db, user, "ringo-aka")
    response = client.put("/api/monde/house", json={"pieces": [{"id": desk, "x": 2, "y": 2}, {"id": cup, "x": 3, "y": 2}]})
    assert response.status_code == 200, response.text
    pieces = {p["id"]: p for p in response.json()["pieces"]}
    assert pieces[desk]["x"] == 2 and pieces[cup]["y"] == 2 and pieces[apple]["x"] is None
    state = client.get("/api/monde").json()
    assert {p["id"] for p in state["house"]["pieces"] if p["x"] is not None} == {desk, cup}
    # Taking the cup back: it is no longer in the layout sent.
    assert client.put("/api/monde/house", json={"pieces": [{"id": desk, "x": 2, "y": 2}]}).status_code == 200
    assert db.get(WorldItem, cup).room is None and db.get(WorldItem, desk).room == "maison"
    assert db.query(Event).filter_by(user_id=user.id, name="monde_place").count() == 2


@pytest.mark.parametrize("layout, detail", [
    (lambda ids: [{"id": ids["desk"], "x": 9, "y": 3}], "out"),
    (lambda ids: [{"id": ids["desk"], "x": 2, "y": 2}, {"id": ids["chair"], "x": 3, "y": 2}], "overlap"),
    (lambda ids: [{"id": ids["cup"], "x": 5, "y": 5}], "support"),
    (lambda ids: [{"id": ids["chair"], "x": 3, "y": 0}], "surface"),
    (lambda ids: [{"id": ids["other"], "x": 5, "y": 5}], "owned"),
    (lambda ids: [{"id": 999999, "x": 5, "y": 5}], "owned"),
])
def test_a_layout_is_refused_by_the_api(client, db, layout, detail):
    other = me(client, db, sub="u2", name="Aiko")
    theirs, = give(db, other, "isu-kuro")
    user = ready(client, db)
    ids = {"desk": give(db, user, "tsukue")[0], "chair": give(db, user, "isu-aka")[0], "cup": give(db, user, "yunomi")[0],
           "other": theirs}
    response = client.put("/api/monde/house", json={"pieces": layout(ids)})
    assert response.status_code == 422 and detail in response.json()["detail"], response.text
    assert db.get(WorldItem, theirs).room is None


def test_the_house_is_locked_before_the_session_and_off_with_the_switch(client, db):
    me(client, db)
    assert client.put("/api/monde/house", json={"pieces": []}).status_code == 409


def test_seals_give_their_objects_once(client, db):
    user = me(client, db)
    session_done(db, user)
    db.add_all([Achievement(user_id=user.id, key="semaines-1", unlocked_at=NOW),
                Achievement(user_id=user.id, key="conteur-yuki", unlocked_at=NOW),
                Achievement(user_id=user.id, key="histoires-toutes", unlocked_at=NOW)])  # a seal with no object
    db.commit()
    state = client.get("/api/monde").json()
    assert sorted(g["item"] for g in state["gifts"]) == ["chouchin", "yunomi"]
    assert {g["kanji"] for g in state["gifts"]} == {"灯", "茶"}
    assert sorted(p["item"] for p in state["house"]["pieces"]) == ["chouchin", "yunomi"]
    assert client.get("/api/monde").json()["gifts"] == []
    # Given away (or gone), never given again.
    db.query(WorldItem).filter_by(user_id=user.id, item_id="yunomi").delete()
    db.commit()
    assert client.get("/api/monde").json()["gifts"] == []
    assert db.query(WorldItem).filter_by(user_id=user.id, source="seal:semaines-1").count() == 1


def test_every_seal_object_exists_and_one_object_per_seal():
    from app.services.achievements import BY_KEY

    seals = [o.seal for o in ITEMS().values() if o.seal]
    assert len(seals) == len(set(seals)) >= 10
    assert set(seals) <= set(BY_KEY)


# ---------------------------------------------------------------- chapter 3, the place step


def to_chapter_3(client, db):
    user = ready(client, db)
    for q in ("prologue", "pilote-1-aisatsu", "pilote-2-ringo"):
        play(client, q)
    assert client.get("/api/monde").json()["quests"]["pilote-3-isu"]["status"] == "open"
    assert step(client, "pilote-3-isu", "appel").json()["ok"]
    walk_to(client, "village", 7, 38)  # the house's door
    walk_to(client, "maison", 1, 6)
    assert step(client, "pilote-3-isu", "rentrer").json()["ok"]
    res = step(client, "pilote-3-isu", "cadeau").json()
    assert res["granted"] == [{"item": "tsukue", "n": 1, "placed": True}]
    desk = next(p for p in res["house"]["pieces"] if p["item"] == "tsukue")
    assert (desk["x"], desk["y"], desk["rot"]) == (2, 2, 0)
    return user, desk["id"]


def test_chapter_3_choose_a_chair_then_put_it_in_front_of_the_desk(client, db):
    user, desk = to_chapter_3(client, db)
    res = step(client, "pilote-3-isu", "choisir", "kuro").json()
    assert res["ok"] and res["granted"] == [{"item": "isu-kuro", "n": 1}]
    chair = next(p["id"] for p in res["house"]["pieces"] if p["item"] == "isu-kuro")
    # Beside the desk: a miss, Gen-san's 「ふむ… つくえの まえだ。」 and the chalk arrow toward the front; nothing stored.
    res = step(client, "pilote-3-isu", "poser", {"layout": [{"id": desk, "x": 2, "y": 2}, {"id": chair, "x": 4, "y": 2}],
                                                 "piece": chair}).json()
    assert not res["ok"] and res["miss"] == "rel" and "まえ" in "".join(s["t"] for s in res["reply"][0]["seg"])
    assert res["answer"] == {"ref": desk, "rel": "mae", "tiles": [[2, 3], [3, 3]]}
    assert db.get(WorldItem, chair).room is None
    # An invalid layout is refused, not judged.
    bad = step(client, "pilote-3-isu", "poser", {"layout": [{"id": desk, "x": 2, "y": 2}, {"id": chair, "x": 2, "y": 2}],
                                                 "piece": chair})
    assert bad.status_code == 422
    # In front: right, stored, and the quest goes on to Kon's ending.
    res = step(client, "pilote-3-isu", "poser", {"layout": [{"id": desk, "x": 2, "y": 2}, {"id": chair, "x": 3, "y": 3, "rot": 2}],
                                                 "piece": chair}).json()
    assert res["ok"] and res["next"] == "fin"
    row = db.get(WorldItem, chair)
    db.refresh(row)
    assert (row.room, row.x, row.y, row.rot) == ("maison", 3, 3, 2)
    res = step(client, "pilote-3-isu", "fin").json()
    assert res["done"] and {"flag": "gensan-meubles"} in res["rewards"]


def test_place_refuses_an_object_it_did_not_ask_for(client, db):
    user, desk = to_chapter_3(client, db)
    step(client, "pilote-3-isu", "choisir", "aka")
    lamp, = give(db, user, "denki")
    res = step(client, "pilote-3-isu", "poser", {"layout": [{"id": desk, "x": 2, "y": 2}, {"id": lamp, "x": 2, "y": 3}],
                                                 "piece": lamp}).json()
    assert not res["ok"] and res["miss"] == "obj"


def test_gensan_is_at_your_house_during_chapter_3():
    zones = content.content().zones
    assert any(n.npc == "gensan" and n.during == "pilote-3-isu" for n in zones["maison"].npcs)
    assert any(n.npc == "gensan" and n.away_during == "pilote-3-isu" for n in zones["village"].npcs)
    door = zones["village"].prop("maison").door
    assert any((e.x, e.y) == tuple(door) and e.to.zone == "maison" for e in zones["village"].exits)


# ---------------------------------------------------------------- the PR 2 review: rate limit, go, listen


def test_steps_are_capped_per_minute_across_pods(client, db):
    user = ready(client, db)
    # Every answer counts (a step already done answers again, and still counts).
    for i in range(30):
        assert step(client, "prologue", "bonjour").status_code == 200, i
    response = step(client, "prologue", "bonjour")
    assert response.status_code == 429
    assert db.query(WorldAction).filter_by(user_id=user.id, kind="step").count() == 30
    later(61)
    assert step(client, "prologue", "bonjour").status_code == 200
    # The house has its own count.
    assert client.put("/api/monde/house", json={"pieces": []}).status_code == 200


def test_old_world_actions_are_purged_for_everyone(client, db):
    from datetime import timedelta
    from app.models import User
    user = ready(client, db)
    other = User(sub="someone-else", display_name="Autre")
    db.add(other)
    db.flush()
    db.add_all([WorldAction(user_id=other.id, kind="step", created_at=NOW - timedelta(minutes=30)),
                WorldAction(user_id=other.id, kind="house", created_at=NOW - timedelta(minutes=2))])
    db.commit()
    assert client.put("/api/monde/house", json={"pieces": []}).status_code == 200
    db.expire_all()
    # The other learner's old row is gone, the recent one stays; the learner's own write is counted.
    assert db.query(WorldAction).filter_by(user_id=other.id).count() == 1
    assert db.query(WorldAction).filter_by(user_id=user.id).count() == 1


def test_invalid_answers_count_too(client, db):
    user = ready(client, db)
    play(client, "prologue", until="nom")
    used = db.query(WorldAction).filter_by(user_id=user.id).count()
    for _ in range(30 - used):
        assert step(client, "prologue", "nom", "no-such-option").status_code == 422
    assert step(client, "prologue", "nom", "hajimemashite").status_code == 429


def test_go_is_judged_at_its_place_from_the_last_saved_position(client, db):
    ready(client, db)
    play(client, "prologue", until="vers-suzu")
    suzu = content.content().zones["sanctuaire"].place("suzu")
    # In the zone (the foot of the path, where one starts) but far from Suzu: a miss, nothing done.
    res = step(client, "prologue", "vers-suzu").json()
    assert not res["ok"] and res["miss"] == "far" and res["next"] == "vers-suzu"
    walk_to(client, "sanctuaire", suzu.x, suzu.y + 2)
    assert step(client, "prologue", "vers-suzu").json()["ok"]


def test_listen_never_names_its_answer(client, synced):
    db = synced
    ready(client, db)
    data = client.get("/api/monde/content").json()
    listen = next(s for q in data["quests"].values() for s in q["steps"] if s["type"] == "listen")
    assert "word" not in listen and listen["whisper"] == "さかな"
    assert listen["sound"] == content.listen_key("kon-oyatsu", "ecouter", "sakana") and "sakana" not in listen["sound"]
    assert set(listen) == {"id", "type", "npc", "prompt", "board", "sound", "whisper"}  # the board, never which one


# ---------------------------------------------------------------- the textures


def test_the_house_textures_weigh_under_1_5_mb():
    public = content.MONDE_DIR.parents[2] / "frontend" / "public" / "monde"
    if not public.exists():
        pytest.skip("frontend not here (backend image)")
    for scale in (2, 3):
        sheet = json.loads((public / f"maison@{scale}x.json").read_text())
        weight = (public / f"maison@{scale}x.webp").stat().st_size + (public / f"maison@{scale}x.json").stat().st_size
        assert weight < 1.5 * 1024 * 1024
        assert max(sheet["meta"]["size"].values()) <= 2048
        art = content.content().art
        frames = set(sheet["frames"])
        assert {"room", "fenetre-hiver"} <= frames
        for obj in ITEMS().values():
            if obj.place != "none":
                assert f"obj:{obj.art}" in frames and f"obj:{obj.art}" in art, obj.id
                if obj.rotates:
                    assert f"obj:{obj.art}-cote" in frames, obj.id


# ---------------------------------------------------------------- the PR 3 review: Gen-san's tile, a `go` with its position


def test_gensan_s_tile_takes_furniture_once_chapter_3_is_done(client, db):
    gensan = next(n for n in ZONE().npcs if n.npc == "gensan")
    user, desk = to_chapter_3(client, db)
    spare, = give(db, user, "isu-aka")
    on_him = [{"id": desk, "x": 2, "y": 2}, {"id": spare, "x": gensan.x, "y": gensan.y}]
    # While he is there (the quest begun), his tile stays free.
    response = client.put("/api/monde/house", json={"pieces": on_him})
    assert response.status_code == 422 and "doorway" in response.json()["detail"]
    step(client, "pilote-3-isu", "choisir", "kuro")
    chair = next(p["id"] for p in client.get("/api/monde").json()["house"]["pieces"] if p["item"] == "isu-kuro")
    assert step(client, "pilote-3-isu", "poser", {"layout": [{"id": desk, "x": 2, "y": 2}, {"id": chair, "x": 3, "y": 3}],
                                                  "piece": chair}).json()["ok"]
    assert step(client, "pilote-3-isu", "fin").json()["done"]
    # Gone home: his tile is a tile like any other.
    response = client.put("/api/monde/house", json={"pieces": on_him + [{"id": chair, "x": 3, "y": 3}]})
    assert response.status_code == 200, response.text
    # The pure rule: told which inhabitants stay, only their tiles; not told, every inhabitant's tile.
    assert house.check(ZONE(), [piece(1, "isu-aka", gensan.x, gensan.y)], npcs=set()) is not None
    refused([piece(1, "isu-aka", gensan.x, gensan.y)], "doorway")


def test_go_takes_the_position_sent_with_it_when_reachable(client, db):
    from app.models import WorldPlayer

    user = ready(client, db)
    play(client, "prologue", until="vers-suzu")
    suzu = content.content().zones["sanctuaire"].place("suzu")
    near = {"zone": "sanctuaire", "x": suzu.x, "y": suzu.y + 2}
    # Far from where one last saved, at once: not believed, judged from the last saved position (a miss).
    res = step(client, "prologue", "vers-suzu", near).json()
    assert not res["ok"] and res["miss"] == "far"
    # Not a walkable tile, or another zone: ignored as well.
    later(30)
    assert not step(client, "prologue", "vers-suzu", {"zone": "sanctuaire", "x": 0, "y": 0}).json()["ok"]
    assert not step(client, "prologue", "vers-suzu", {"zone": "village", "x": 19, "y": 3}).json()["ok"]
    # Reachable in the time since (the arrival sent with the step, nothing saved before): taken, and saved.
    res = step(client, "prologue", "vers-suzu", near).json()
    assert res["ok"], res
    row = db.get(WorldPlayer, user.id)
    db.refresh(row)
    assert (row.x, row.y) == (near["x"], near["y"])
