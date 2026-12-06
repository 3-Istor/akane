"""Le monde, PR 5 (« Le village entier »): the retained words lift the mist on the right places at the right
thresholds (and nobody walks under it), Kon's tails are never lost, the requests of the day (two a day at most, the
objects once), the secrets checked by the server on Paris time (the hour, the place, an emote, the mist), the sky of
the village, the content checks of the new fields, and the weight of the full village zone."""
import shutil
from datetime import datetime, timedelta, timezone

import pytest

from app.content import monde as content
from app.content.schema import ContentError
from app.models import WorldItem, WorldPlayer
from app.services import monde as service
from app.test_monde import (clock, fixed_now, later, me, play, rewrite, session_done, step, synced, vocab,  # noqa: F401
                            walk_to, world_copy)

VILLAGE = lambda: content.content().zones["village"]  # noqa: E731


@pytest.fixture
def retained(monkeypatch):
    """The learner's retained words, set by the test (the one definition, services/retained.py, is tested apart)."""
    box = {"n": 0}
    monkeypatch.setattr("app.services.retained.words", lambda db, user: box["n"])
    return box


def ready(client, db, sub="u1"):
    user = me(client, db, sub)
    session_done(db, user)
    assert client.get("/api/monde").status_code == 200
    return user


def to_village(client):
    walk_to(client, "village", 19, 3)


# ---------------------------------------------------------------- the mist


THRESHOLDS = {"kissaten": 50, "atelier": 100, "riviere": 150, "ecole": 200, "teinturerie": 200, "colline": 250,
              "onsen": 350}


def test_the_village_has_its_places_under_the_mist_at_the_bible_s_thresholds():
    assert {a.id: a.opens_at for a in VILLAGE().areas} == THRESHOLDS
    places = {p.id for p in VILLAGE().places}
    assert {"kissaten", "atelier", "ecole", "someya", "riviere", "colline"} <= places


@pytest.mark.parametrize("area_id", sorted(THRESHOLDS))
def test_the_retained_words_open_the_right_place(client, db, retained, area_id):
    area = VILLAGE().area(area_id)
    tile = next((x, y) for y in range(area.y, area.y + area.h) for x in range(area.x, area.x + area.w)
                if VILLAGE().walkable(x, y))
    retained["n"] = area.opens_at - 1
    ready(client, db)
    state = client.get("/api/monde").json()
    assert state["areas"]["village"][area_id] == {"open": False, "left": 1}
    others = {a: v["open"] for a, v in state["areas"]["village"].items()}
    assert others == {a: n <= area.opens_at - 1 for a, n in THRESHOLDS.items()}
    to_village(client)
    later(2)
    refused = client.put("/api/monde/position", json={"zone": "village", "x": tile[0], "y": tile[1]})
    assert refused.status_code == 422 and "mist" in refused.json()["detail"]

    retained["n"] = area.opens_at
    assert client.get("/api/monde").json()["areas"]["village"][area_id] == {"open": True, "left": 0}
    walk_to(client, "village", *tile)


def test_a_go_step_never_takes_a_position_under_the_mist(client, db, retained):
    user = ready(client, db)
    to_village(client)
    row = db.get(WorldPlayer, user.id)
    ctx = service.Ctx(db, user, row, clock["now"])
    later(30)
    ctx.now = clock["now"]
    service._take_position(ctx, {"zone": "village", "x": 27, "y": 31})  # the kissaten, closed at 0 words
    assert (row.x, row.y) == (19, 3)
    retained["n"] = 50
    ctx = service.Ctx(db, user, row, clock["now"])  # the retained words are read once per request
    service._take_position(ctx, {"zone": "village", "x": 27, "y": 31})
    assert (row.x, row.y) == (27, 31)


# ---------------------------------------------------------------- Kon's tails


def test_kon_grows_with_the_retained_words_and_never_loses_a_tail(client, db, retained):
    ready(client, db)
    kon = client.get("/api/monde").json()["kon"]
    assert kon == {"tails": 1, "bell": False, "gold": False, "shadow": False, "next": 10}
    retained["n"] = 120
    assert client.get("/api/monde").json()["kon"] == {"tails": 1, "bell": True, "gold": True, "shadow": False,
                                                      "next": 200}
    retained["n"] = 260
    assert client.get("/api/monde").json()["kon"]["tails"] == 2
    retained["n"] = 90  # words faded: the lanterns tell it, Kon keeps his tail
    kon = client.get("/api/monde").json()["kon"]
    assert kon["tails"] == 2 and kon["shadow"] and kon["gold"] and kon["next"] == 500
    retained["n"] = 1000
    assert client.get("/api/monde").json()["kon"]["tails"] == 4


# ---------------------------------------------------------------- the requests of the day


def right_answer(quest_id, s):
    """The right answer of any step, read from the content (the requests of the day are many)."""
    if s.type == "choose":
        return next(o.id for o in s.options if o.ok)
    if s.type == "read":
        return next(a.id for a in s.answers if a.ok)
    if s.type in ("pick",):
        return {s.want.obj: s.want.count}
    if s.type == "give":
        return {s.obj: s.count}
    if s.type == "listen":
        return s.want.obj
    if s.type == "build":
        return "".join(t.t for t in s.build[0])
    return None


def play_any(client, quest_id):
    quest = content.content().quests[quest_id]
    for s in quest.steps:
        if s.type == "go":
            place = content.content().zones[s.zone].place(s.place)
            walk_to(client, s.zone, place.x, place.y)
        later(3)
        response = step(client, quest_id, s.id, right_answer(quest_id, s))
        assert response.status_code == 200, (quest_id, s.id, response.text)
        assert response.json()["ok"], (quest_id, s.id)
    return response.json()


@pytest.fixture
def after_pilot(client, synced, retained, monkeypatch):
    """A learner past the pilot (the requests of the day come after it), every place open, every word known."""
    monkeypatch.setattr(service, "COVERAGE", 0)
    retained["n"] = 400
    user = ready(client, synced)
    for q in ("prologue", "pilote-1-aisatsu", "pilote-2-ringo"):
        play(client, q)
        later(61)
    return user


def test_at_most_two_requests_a_day(client, synced, after_pilot):
    world = content.content()
    state = client.get("/api/monde").json()
    assert len(state["daily"]) == 1 and not state["daily"][0]["done"]
    first = state["daily"][0]["quest"]
    assert world.quests[first].kind == "daily"
    assert state["quests"][first]["status"] == "open" and state["quests"][first]["daily"]
    hidden = [q for q, v in state["quests"].items() if world.quests[q].kind == "daily" and q != first]
    assert all(state["quests"][q] == {**state["quests"][q], "status": "hidden", "why": "daily"} for q in hidden)
    # Another request is refused while it is not one of today's.
    assert step(client, hidden[0], world.quests[hidden[0]].steps[0].id).status_code == 409

    assert client.get("/api/monde").json()["daily"] == state["daily"]  # the same all day
    play_any(client, first)
    later(61)
    state = client.get("/api/monde").json()
    assert [d["quest"] for d in state["daily"]][0] == first and len(state["daily"]) == 2
    second = state["daily"][1]["quest"]
    assert second != first and state["daily"][0]["done"] and not state["daily"][1]["done"]
    play_any(client, second)
    later(61)
    state = client.get("/api/monde").json()
    assert state["daily"] == [{"quest": first, "done": True}, {"quest": second, "done": True}]  # never a third
    opened = [q for q, v in state["quests"].items() if world.quests[q].kind == "daily" and v["status"] in ("open", "active")]
    assert opened == []

    clock["now"] = clock["now"] + timedelta(days=1)  # the next Paris day: a new request
    session_done(synced, after_pilot)
    state = client.get("/api/monde").json()
    assert len(state["daily"]) == 1 and state["daily"][0]["quest"] not in (first, second)


def test_a_request_done_again_gives_its_object_once(client, synced, after_pilot):
    first = client.get("/api/monde").json()["daily"][0]["quest"]
    reward = next(r.item for r in content.content().quests[first].rewards if r.item)
    count = lambda: synced.query(WorldItem).filter_by(user_id=after_pilot.id, item_id=reward).count()  # noqa: E731
    play_any(client, first)
    assert count() == 1
    # Another day, the same request comes back (forced here): it is played again, its object not given twice.
    clock["now"] = clock["now"] + timedelta(days=1)
    session_done(synced, after_pilot)
    row = synced.get(WorldPlayer, after_pilot.id)
    today = clock["now"].astimezone(service.days.PARIS).date().isoformat()
    progress = dict(row.progress)
    progress["daily"] = {"day": today, "picks": [first]}
    progress["quests"] = {**progress["quests"], first: {"day": today}}
    row.progress = progress
    synced.commit()
    later(61)
    state = client.get("/api/monde").json()
    assert state["quests"][first]["status"] == "open"
    play_any(client, first)
    assert count() == 1


def test_the_requests_prefer_the_words_due_today(client, synced, after_pilot, monkeypatch):
    """The pick is seeded by learner and day and prefers the requests on a word due today."""
    world = content.content()
    target = "d-kero-kaeru"
    words = set(world.quests[target].known_words())
    monkeypatch.setattr(service, "_pressing_slugs", lambda ctx, slugs: words & set(slugs))
    row = synced.get(WorldPlayer, after_pilot.id)
    row.progress = {k: v for k, v in row.progress.items() if k != "daily"}
    synced.commit()
    picked = client.get("/api/monde").json()["daily"][0]["quest"]
    assert words & set(world.quests[picked].known_words())


def test_a_beginner_still_gets_a_request_of_the_day(client, synced, retained):
    """Brian, past the pilot with only a few cards: no request has 90 % of its words met, yet one comes, among the
    closest to his words, and he can play it to the end (every word of a request is glossed)."""
    from app.models import Item
    from app.services import srs
    from app.test_monde import NOW

    world = content.content()
    user = ready(client, synced)
    for q in ("prologue", "pilote-1-aisatsu", "pilote-2-ringo"):
        play(client, q)
        later(61)
    # Two words of d-kon-michi met (a third of it): the closest request, none covered.
    for item in synced.query(Item).filter(Item.slug.in_(["michi", "doko"])):
        synced.add(srs.new_card(user.id, item.id, NOW - timedelta(days=3)))
    synced.commit()
    state = client.get("/api/monde").json()
    assert len(state["daily"]) == 1
    first = state["daily"][0]["quest"]
    assert world.quests[first].kind == "daily" and state["quests"][first]["status"] == "open"
    ranked = sorted((q for q in world.quests.values() if q.kind == "daily" and not q.requires.retained_at_least),
                    key=lambda q: (-len(set(q.known_words()) & {"michi", "doko"}) / len(q.known_words()), q.id))
    assert first in [q.id for q in ranked[:service.DAILY_CLOSEST]]
    play_any(client, first)
    assert client.get("/api/monde").json()["quests"][first]["status"] == "done"
    # The other quests keep the 90 % rule (Kon's snack: hidden until its words are met).
    assert state["quests"]["kon-oyatsu"]["status"] == "hidden"


# ---------------------------------------------------------------- the secrets


def secret(client, secret_id, x=None, y=None, zone="village"):
    body = {"zone": zone, "x": x, "y": y} if x is not None else {}
    return client.post(f"/api/monde/secrets/{secret_id}", json=body)


def test_rai_crosses_the_square_at_noon_paris_time_only(client, synced):
    db = synced
    clock["now"] = datetime(2026, 12, 7, 10, 30, tzinfo=timezone.utc)
    user = ready(client, db)
    to_village(client)
    walk_to(client, "village", 21, 17)
    clock["now"] = datetime(2026, 12, 7, 11, 20, tzinfo=timezone.utc)  # 12:20 in Paris: gone back to the market
    assert secret(client, "rai-midi", 21, 17).json() == {"found": False}
    clock["now"] = datetime(2026, 12, 7, 12, 5, tzinfo=timezone.utc)  # 12:05 UTC is 13:05 in Paris (winter)
    assert secret(client, "rai-midi", 21, 17).json() == {"found": False}
    clock["now"] = datetime(2026, 12, 8, 11, 5, tzinfo=timezone.utc)  # 12:05 in Paris
    session_done(db, user)
    res = secret(client, "rai-midi", 21, 17).json()
    assert res["found"] and res["first"] and res["secret"]["word"]["slug"] == "hiru"
    assert res["secret"]["line"]["who"] == "rai" and res["secret"]["title_jp"]
    again = secret(client, "rai-midi", 21, 17).json()
    assert again["found"] and not again["first"]
    found = client.get("/api/monde").json()["secrets"]
    assert [s["id"] for s in found] == ["rai-midi"] and found[0]["fact"]
    from app.models import Event
    assert db.query(Event).filter_by(user_id=user.id, name="monde_secret").count() == 1


def test_a_secret_is_found_only_where_it_hides(client, db):
    clock["now"] = datetime(2026, 12, 8, 11, 5, tzinfo=timezone.utc)
    ready(client, db)
    to_village(client)
    walk_to(client, "village", 8, 27)  # the market, far from the square
    assert secret(client, "rai-midi", 8, 27).json() == {"found": False}


def test_shika_bows_back_after_a_bow_once_the_dye_house_is_open(client, db, retained):
    ready(client, db)
    to_village(client)
    walk_to(client, "village", 27, 4)  # just outside the dye house's mist
    assert client.post("/api/monde/emote", json={"emote": "bow"}).status_code == 200
    assert secret(client, "shika-ojigi", 27, 4).json() == {"found": False}  # Shika is under the mist at 0 words
    retained["n"] = 200
    walk_to(client, "village", 30, 5)
    assert client.post("/api/monde/emote", json={"emote": "wave"}).status_code == 200
    assert secret(client, "shika-ojigi", 30, 5).json() == {"found": False}  # a wave is not a bow
    assert client.post("/api/monde/emote", json={"emote": "bow"}).status_code == 200
    assert secret(client, "shika-ojigi", 30, 5).json()["found"] is True
    later(31)  # a bow is answered within 30 s
    assert secret(client, "shika-ojigi", 30, 5).json() == {"found": False}


def test_suzu_says_the_last_word_retained_today_at_midnight(client, synced):
    from app.models import Card, Item
    from app.services import srs

    clock["now"] = datetime(2026, 12, 7, 22, 30, tzinfo=timezone.utc)  # 23:30 in Paris
    user = ready(client, synced)
    item = synced.query(Item).filter_by(slug="neko").one()
    card = srs.new_card(user.id, item.id, clock["now"], kind=srs.MEANING)
    card.stability, card.verified, card.last_review = 30.0, True, clock["now"]
    synced.add(card)
    synced.commit()
    walk_to(client, "sanctuaire", 7, 6)
    assert secret(client, "suzu-minuit", 7, 6, "sanctuaire").json() == {"found": False}
    clock["now"] = datetime(2026, 12, 7, 23, 5, tzinfo=timezone.utc)  # 00:05 in Paris, the next day
    # The new day's session is not done: the world is open still these few minutes for yesterday's, and Suzu says
    # the last word retained in the day that just ended.
    res = secret(client, "suzu-minuit", 7, 6, "sanctuaire").json()
    assert res["found"] and res["secret"]["said"]["slug"] == "neko" and res["secret"]["word"] is None
    clock["now"] = datetime(2026, 12, 7, 23, 20, tzinfo=timezone.utc)  # 00:20: locked until today's session
    assert secret(client, "suzu-minuit", 7, 6, "sanctuaire").status_code == 409
    assert synced.query(Card).filter_by(user_id=user.id).count() == 1  # nothing written to the reviews


def test_the_secrets_route_guards(client, db):
    me(client, db)
    assert secret(client, "rai-midi").status_code == 409  # before the session
    ready(client, db)
    assert secret(client, "nope").status_code == 404
    assert client.patch("/api/me/settings", json={"flags": {"monde": False}}).status_code == 200
    assert secret(client, "rai-midi").status_code == 403


def test_the_content_says_where_the_secrets_hide_never_when_nor_what(client, db):
    ready(client, db)
    data = client.get("/api/monde/content").json()
    assert len(data["secrets"]) == 20
    for s in data["secrets"]:
        assert set(s) <= {"id", "zone", "prop", "npc", "place", "radius", "taps", "emote"}
    assert next(s for s in data["secrets"] if s["id"] == "chagama")["taps"] == 3
    village = data["zones"]["village"]
    assert {a["id"] for a in village["areas"]} == set(THRESHOLDS)
    assert next(p for p in village["props"] if p["id"] == "guirlande")["district"] == "marche"
    assert next(p for p in village["props"] if p["id"] == "brume-kissaten")["fog"] == "kissaten"
    rai = [n for n in village["npcs"] if n["npc"] == "rai"]
    assert sorted(n["when"]["hours"][0] for n in rai) == ["12:00", "12:15"]


# ---------------------------------------------------------------- the sky


def test_the_weather_is_the_same_for_everyone_and_the_full_moon_is_right():
    day = datetime(2026, 10, 26, 20, tzinfo=timezone.utc)
    assert service.full_moon(day)  # the full moon of 26 October 2026
    assert not service.full_moon(day + timedelta(days=7))
    assert service.weather(day) == service.weather(day + timedelta(hours=2))
    winter = {service.weather(datetime(2026, 12, 1, tzinfo=timezone.utc) + timedelta(days=d)) for d in range(60)}
    assert winter == {"clair", "neige"}
    summer = [service.weather(datetime(2026, 7, 1, tzinfo=timezone.utc) + timedelta(days=d)) for d in range(60)]
    assert set(summer) == {"clair", "pluie"} and summer.count("pluie") < 30


def test_hours_wrap_over_midnight():
    paris = lambda h, m=0: datetime(2026, 12, 7, h, m, tzinfo=service.days.PARIS)  # noqa: E731
    assert service.in_hours(paris(20), ("20:00", "04:00")) and service.in_hours(paris(3, 59), ("20:00", "04:00"))
    assert not service.in_hours(paris(4), ("20:00", "04:00")) and not service.in_hours(paris(19, 59), ("20:00", "04:00"))
    assert service.in_hours(paris(23, 59), ("20:00", "00:00")) and not service.in_hours(paris(0, 1), ("20:00", "00:00"))


# ---------------------------------------------------------------- content checks


@pytest.mark.parametrize("change, message", [
    (lambda z: z["areas"].append({**z["areas"][0], "id": "autre"}), "overlap"),
    (lambda z: z["props"].append({"id": "brume-x", "art": "panneau", "x": 3, "y": 6, "solid": False, "fog": "nulle"}),
     "unknown area"),
    (lambda z: z["npcs"].append({"npc": "yuki", "x": 3, "y": 6}), "two places at once"),
    (lambda z: z["npcs"].append({"npc": "mike", "x": 3, "y": 7, "when": {"flag": "x"}}), "clock and the sky"),
    (lambda z: z["props"][0].update(district="nulle-part"), "unknown district"),
    (lambda z: z["areas"].append({"id": "spawn", "x": 18, "y": 3, "w": 3, "h": 2, "opens_at": 10, "name_jp": "x",
                                  "name_fr": "x", "name_en": "x"}), "spawn is under the mist"),
])
def test_zone_checks_of_the_mist(world_copy, change, message):
    shutil.copy(content.MONDE_DIR.parent / "quartiers.json", world_copy.parent / "quartiers.json")
    rewrite(world_copy, "zones/village.json", change)
    with pytest.raises(ContentError, match=message):
        content.load(world_copy)


def test_a_quest_with_someone_under_the_mist_asks_for_the_words(world_copy):
    rewrite(world_copy, "quetes/d-yuki-ocha.json", lambda q: q["requires"].pop("retained_at_least"))
    with pytest.raises(ContentError, match="requires retained_at_least 50"):
        content.load(world_copy)


@pytest.mark.parametrize("change, message", [
    (lambda s: s[0].update(prop="nulle"), "unknown prop"),
    (lambda s: s[0].update(npc="kon"), "one of prop, npc, place"),
    (lambda s: s[0]["say"][0]["line"].update(who="nobody"), "unknown inhabitant"),
    (lambda s: s[1].update(word="pas-un-mot"), "unknown word"),
    (lambda s: s[0]["when"].update(hours=["25:00", "02:00"]) if "when" in s[0] else s[0].update(
        when={"hours": ["25:00", "02:00"]}), "HH:MM"),
])
def test_secret_checks(world_copy, vocab, change, message):
    rewrite(world_copy, "secrets.json", change)
    with pytest.raises(ContentError, match=message):
        content.load(world_copy, *vocab)


# ---------------------------------------------------------------- the weight of the full village


def test_the_full_village_zone_stays_within_its_budget():
    """What the engine loads for the village (docs/qualite-de-service.md, « Le monde de jeu »): the grid, the ground
    of each season (one texture, its resolution capped by the engine), the props' and inhabitants' drawings."""
    public = content.MONDE_DIR.parents[2] / "frontend" / "public" / "monde"
    if not public.exists():
        pytest.skip("frontend not here (backend image)")
    zone = VILLAGE()
    assert zone.width <= 40 and zone.height <= 64
    art = content.content().art
    arts = {p.art for p in zone.props} | {n.npc for n in zone.npcs}
    assert len(arts) <= 60  # one texture each
    for season in content.SEASONS:
        ground = (public / f"village-sol-{season}.svg").stat().st_size
        assert ground < 1_000_000, (season, ground)
        drawn = sum((public / (f"{a}-{season}.svg" if art[a]["seasonal"] else f"{a}.svg")).stat().st_size for a in arts)
        assert drawn < 450_000, (season, drawn)
    assert len(zone.props) <= 140
