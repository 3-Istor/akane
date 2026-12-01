from datetime import datetime, timedelta, timezone

import pytest

from app.models import Achievement, AnswerLog, Card, DayLog, Item, Profile, Story, StoryRead, User
from app.services import achievements, cosmetics, srs

NOW = datetime(2026, 12, 2, 10, 0, tzinfo=timezone.utc)  # Wednesday, 11:00 in Paris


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


def user(client, db, sub="u1", name=None):
    from app.main import app
    from app.security import current_claims

    app.dependency_overrides[current_claims] = lambda: {"sub": sub, "given_name": name or sub}
    client.get("/api/me")
    return db.query(User).filter_by(sub=sub).one()


def make_items(db, n, prefix="w"):
    items = [
        Item(slug=f"{prefix}{i}", jp=f"語{i}", reading="ご", meaning_fr="mot", pos="n", freq_rank=i)
        for i in range(n)
    ]
    db.add_all(items)
    db.commit()
    return items


def solid_cards(db, u, items, kind="meaning"):
    for it in items:
        c = srs.new_card(u.id, it.id, NOW - timedelta(days=30), kind=kind)
        c.state, c.stability, c.difficulty = 2, 30.0, 5.0
        c.last_review, c.due, c.verified = NOW - timedelta(days=1), NOW + timedelta(days=30), True
        db.add(c)
    db.commit()


def unlock(db, u, key):
    db.add(Achievement(user_id=u.id, key=key, unlocked_at=NOW))
    db.commit()


def keys(body):
    return [a["key"] for a in body["unlocked"]]


# Catalogue


def test_catalogue_is_consistent():
    cat_keys = [a["key"] for a in achievements.CATALOG]
    assert len(cat_keys) == len(set(cat_keys)) >= 26
    for a in achievements.CATALOG:
        assert len(a["kanji"]) == 1
        assert a["key"].isascii() and a["key"] == a["key"].lower()
        assert "\u2014" not in a["title_fr"] + a["description_fr"]
    ids = {kind: [c["id"] for c in items] for kind, items in cosmetics.KINDS.items()}
    assert ids["character"] == "kon ken yuki obaachan gensan mike shika kero tsuru saru rai kuma".split()
    assert ids["bandana"] == "vermillon indigo matcha sakura kaki fuji sumi kin".split()
    assert ids["accessory"] == (
        "hachimaki mugiwara bonnet sakura sensu higasa megane momiji kitsune chochin chawan ramen".split()
    )
    assert ids["background"] == "sanctuaire printemps ete automne hiver nuit cuisine".split()
    starters = {
        (kind, c["id"]) for kind, items in cosmetics.KINDS.items() for c in items if c["unlock"] is None
    }
    assert starters == {
        ("character", "kon"), ("character", "ken"), ("character", "yuki"),
        ("bandana", "vermillon"), ("bandana", "indigo"), ("bandana", "matcha"),
        ("background", "sanctuaire"),
    }
    # Every other cosmetic names one existing achievement; every achievement unlocks something.
    unlocking = {c["unlock"] for items in cosmetics.KINDS.values() for c in items} - {None}
    assert unlocking <= set(cat_keys)
    assert unlocking == set(cat_keys)
    assert all(c["hex"].startswith("#") for c in cosmetics.BANDANAS)


# Profile


def test_new_user_gets_default_profile(client, db):
    user(client, db, name="Brian")
    r = client.get("/api/profile")
    assert r.status_code == 200
    body = r.json()
    assert body["nickname"] is None
    assert body["display_name"] == "Brian"
    assert (body["character"], body["bandana"], body["accessory"], body["background"]) == (
        "kon", "vermillon", None, "sanctuaire",
    )
    chars = {c["id"]: c for c in body["catalog"]["characters"]}
    assert chars["kon"]["unlocked"] and chars["kon"]["unlock_title_fr"] is None
    assert not chars["mike"]["unlocked"]
    assert chars["mike"]["unlock_title_fr"] == "Première histoire"
    assert all(not a["unlocked"] for a in body["catalog"]["accessories"])
    assert body["catalog"]["bandanas"][0]["hex"]
    assert body["unlocked"] == []
    assert "email" not in r.text


def test_put_saves_an_unlocked_set(client, db):
    u = user(client, db)
    unlock(db, u, "premiere-seance")  # hachimaki
    body = {"nickname": "Bri", "character": "yuki", "bandana": "indigo",
            "accessory": "hachimaki", "background": "sanctuaire"}
    r = client.put("/api/profile", json=body)
    assert r.status_code == 200, r.text
    assert r.json()["character"] == "yuki"
    assert r.json()["accessory"] == "hachimaki"
    again = client.get("/api/profile").json()
    assert {k: again[k] for k in body} == body
    p = db.get(Profile, u.id)
    assert p.character == "yuki"


@pytest.mark.parametrize("change", [
    {"accessory": "hachimaki"},  # locked
    {"character": "godzilla"},  # unknown
    {"character": "mike"},  # locked
    {"bandana": "kin"},  # locked
    {"background": "fuji"},  # not in v0.3
    {"nickname": "x" * 41},
    {"nickname": "   "},
])
def test_put_refuses_locked_or_unknown_and_saves_nothing(client, db, change):
    u = user(client, db)
    body = {"character": "ken", "bandana": "matcha", "accessory": None, "background": "sanctuaire"}
    r = client.put("/api/profile", json={**body, **change})
    assert r.status_code == 422
    assert db.get(Profile, u.id) is None
    assert client.get("/api/profile").json()["character"] == "kon"


def test_nickname_is_trimmed_and_can_be_reset(client, db):
    user(client, db, name="Brian")
    base = {"character": "kon", "bandana": "vermillon", "accessory": None, "background": "sanctuaire"}
    r = client.put("/api/profile", json={**base, "nickname": "  " + "n" * 40 + "  "})
    assert r.status_code == 200
    assert r.json()["nickname"] == "n" * 40
    # Absent: unchanged. Null: back to the account name.
    assert client.put("/api/profile", json=base).json()["nickname"] == "n" * 40
    assert client.put("/api/profile", json={**base, "nickname": None}).json()["nickname"] is None


def test_unlocked_achievement_unlocks_its_cosmetics(client, db):
    u = user(client, db)
    unlock(db, u, "neige")
    body = client.get("/api/profile").json()
    acc = {a["id"]: a for a in body["catalog"]["accessories"]}
    bg = {b["id"]: b for b in body["catalog"]["backgrounds"]}
    assert acc["bonnet"]["unlocked"] and bg["hiver"]["unlocked"]
    assert not acc["hachimaki"]["unlocked"]
    r = client.put("/api/profile", json={"character": "kon", "bandana": "vermillon",
                                         "accessory": "bonnet", "background": "hiver"})
    assert r.status_code == 200


def test_profile_needs_login(client):
    assert client.get("/api/profile").status_code == 401
    assert client.get("/api/achievements").status_code == 401


# Achievements


def test_first_session_unlocks_premiere_seance_once(client, db):
    user(client, db)
    r = client.post("/api/session/complete")
    assert r.status_code == 200
    assert "premiere-seance" in keys(r.json())
    seal = next(a for a in r.json()["unlocked"] if a["key"] == "premiere-seance")
    assert seal["kanji"] and seal["title_fr"] == "Première séance"
    assert seal["unlocks"] == [{"kind": "accessory", "id": "hachimaki", "label_fr": "Hachimaki"}]
    again = client.post("/api/session/complete")
    assert "premiere-seance" not in keys(again.json())
    set_now(NOW + timedelta(days=1))
    assert "premiere-seance" not in keys(client.post("/api/session/complete").json())


def test_solid_words_unlock_solides_10_only_for_their_owner(client, db):
    other = user(client, db, sub="other")
    items = make_items(db, 12)
    solid_cards(db, other, items[:10])
    me = user(client, db, sub="me")
    solid_cards(db, me, items[:9])
    # A review that keeps me at 9 solid words.
    card = srs.new_card(me.id, items[11].id, NOW, kind="meaning")
    db.add(card)
    db.commit()
    r = client.post("/api/reviews", json={"card_id": card.id, "rating": 3})
    assert r.status_code == 200
    assert "solides-10" not in keys(r.json())
    solid_cards(db, me, [items[10]])
    r = client.post("/api/reviews", json={"card_id": card.id, "rating": 3})
    assert "solides-10" in keys(r.json())
    assert "solides-50" not in keys(r.json())
    # Reading cards count as readings, not words.
    assert "lectures-10" not in keys(r.json())


def test_readings_unlock_lectures_10(client, db):
    u = user(client, db)
    items = make_items(db, 11)
    solid_cards(db, u, items[:10], kind="reading")
    card = srs.new_card(u.id, items[10].id, NOW, kind="meaning")
    db.add(card)
    db.commit()
    r = client.post("/api/reviews", json={"card_id": card.id, "rating": 3})
    assert "lectures-10" in keys(r.json())
    assert "solides-10" not in keys(r.json())


def test_achievements_list(client, db):
    u = user(client, db)
    unlock(db, u, "placement")
    r = client.get("/api/achievements")
    assert r.status_code == 200
    assert r.json()["unlocked"] == []
    body = r.json()["achievements"]
    assert [a["key"] for a in body] == [a["key"] for a in achievements.CATALOG]
    by_key = {a["key"]: a for a in body}
    assert by_key["placement"]["unlocked_at"] is not None
    assert all(a["unlocked_at"] is None for k, a in by_key.items() if k != "placement")
    assert by_key["placement"]["unlocks"] == [{"kind": "bandana", "id": "sakura", "label_fr": "Sakura"}]
    assert set(by_key["neige"]) == {"key", "kanji", "title_fr", "description_fr", "group", "unlocked_at", "unlocks"}


def test_achievements_list_is_per_user(client, db):
    other = user(client, db, sub="other")
    unlock(db, other, "placement")
    user(client, db, sub="me")
    assert all(a["unlocked_at"] is None for a in client.get("/api/achievements").json()["achievements"])


def test_placement_unlocks_placement(client, db):
    make_items(db, 3)
    user(client, db)
    r = client.post("/api/placement", json={"known": ["w0"]})
    assert r.status_code == 200
    assert keys(r.json()) == ["placement"]


def add_stories(db, themes):
    stories = [
        Story(slug=f"s{i}", title_jp="話", title_fr="Histoire", theme=t, level=1,
              segments=[], translation_fr="", word_slugs=[], sort_order=i)
        for i, t in enumerate(themes)
    ]
    db.add_all(stories)
    db.commit()
    return stories


def test_stories_unlock_first_storyteller_and_all(client, db):
    add_stories(db, ["thé", "thé", "cuisine"])
    user(client, db)
    r = client.post("/api/stories/s0/finish", json={})
    assert r.status_code == 200
    assert keys(r.json()) == ["premiere-histoire"]
    r = client.post("/api/stories/s1/finish", json={})
    assert keys(r.json()) == ["conteur-yuki"]
    r = client.post("/api/stories/s2/finish", json={})
    assert keys(r.json()) == ["histoires-toutes", "conteur-obaachan"]
    assert client.post("/api/stories/s2/finish", json={}).json()["unlocked"] == []


def test_storyteller_groups_two_themes(client, db):
    add_stories(db, ["histoire", "culture", "quotidien"])
    u = user(client, db)
    db.add(StoryRead(user_id=u.id, story_id=db.query(Story).filter_by(slug="s0").one().id))
    db.commit()
    r = client.post("/api/stories/s1/finish", json={})
    assert "conteur-gensan" in keys(r.json())
    assert "conteur-ken" not in keys(r.json())


def test_weeks_count_weeks_with_five_days(client, db):
    u = user(client, db)
    monday = datetime(2026, 11, 23).date()
    for i in range(5):
        db.add(DayLog(user_id=u.id, day=monday + timedelta(days=i)))
    db.add(DayLog(user_id=u.id, day=monday - timedelta(days=7)))
    db.commit()
    r = client.post("/api/session/complete")
    assert "semaines-1" in keys(r.json())
    assert "semaines-4" not in keys(r.json())


@pytest.mark.parametrize("utc, expected, absent", [
    (datetime(2026, 12, 2, 6, 30, tzinfo=timezone.utc), {"leve-tot", "neige"}, {"oiseau-de-nuit", "nouvel-an"}),
    (datetime(2026, 12, 2, 21, 5, tzinfo=timezone.utc), {"oiseau-de-nuit", "neige"}, {"leve-tot"}),
    (datetime(2026, 12, 31, 23, 30, tzinfo=timezone.utc), {"nouvel-an", "neige", "oiseau-de-nuit"}, {"leve-tot"}),
    (datetime(2026, 6, 10, 12, 0, tzinfo=timezone.utc), set(), {"leve-tot", "oiseau-de-nuit", "neige", "nouvel-an"}),
    # 07:30 UTC in summer is 09:30 in Paris: not early.
    (datetime(2026, 6, 10, 7, 30, tzinfo=timezone.utc), set(), {"leve-tot"}),
])
def test_moments_use_paris_time_of_completion(client, db, utc, expected, absent):
    user(client, db)
    set_now(utc)
    got = set(keys(client.post("/api/session/complete").json()))
    assert expected <= got
    assert not (absent & got)


def test_moments_need_a_session(client, db):
    u = user(client, db)
    items = make_items(db, 1)
    card = srs.new_card(u.id, items[0].id, NOW, kind="meaning")
    db.add(card)
    db.commit()
    set_now(datetime(2026, 12, 2, 22, 30, tzinfo=timezone.utc))
    assert keys(client.post("/api/reviews", json={"card_id": card.id, "rating": 3}).json()) == []


def answer(db, u, card, item, verdict, normalized, at):
    db.add(AnswerLog(user_id=u.id, card_id=card.id, item_id=item.id, kind="reading", typed=normalized,
                     normalized=normalized, verdict=verdict, created_at=at))


def test_pitfall_vanquished(client, db):
    u = user(client, db)
    items = make_items(db, 1)
    card = srs.new_card(u.id, items[0].id, NOW - timedelta(days=100), kind="reading")
    db.add(card)
    db.commit()
    old = NOW - timedelta(days=90)
    answer(db, u, card, items[0], "wrong", "かう", old)
    answer(db, u, card, items[0], "wrong", "かう", old + timedelta(days=1))
    db.commit()
    # Still a pitfall: two recent identical wrong answers.
    answer(db, u, card, items[0], "wrong", "かえ", NOW - timedelta(days=3))
    answer(db, u, card, items[0], "wrong", "かえ", NOW - timedelta(days=2))
    db.commit()
    r = client.post("/api/reviews", json={"card_id": card.id, "rating": 3, "typed": "ご"})
    assert r.json()["verdict"] == "correct"
    assert "piege-vaincu" not in keys(r.json())
    # Sixty days later, the recent errors are out of the window: no longer a pitfall.
    set_now(NOW + timedelta(days=61))
    r = client.post("/api/reviews", json={"card_id": card.id, "rating": 3, "typed": "ご"})
    assert "piege-vaincu" in keys(r.json())


def test_pitfall_needs_a_correct_latest_answer(client, db):
    u = user(client, db)
    items = make_items(db, 1)
    card = srs.new_card(u.id, items[0].id, NOW - timedelta(days=100), kind="reading")
    db.add(card)
    db.commit()
    old = NOW - timedelta(days=90)
    answer(db, u, card, items[0], "wrong", "かう", old)
    answer(db, u, card, items[0], "wrong", "かう", old + timedelta(days=1))
    db.commit()
    r = client.post("/api/reviews", json={"card_id": card.id, "rating": 1, "typed": "ぜ"})
    assert r.json()["verdict"] == "wrong"
    assert "piege-vaincu" not in keys(r.json())


def test_evaluate_never_inserts_twice_when_racing(db, monkeypatch):
    u = User(sub="r", display_name="R")
    db.add(u)
    db.commit()
    db.add(DayLog(user_id=u.id, day=NOW.date()))
    db.commit()
    assert achievements.evaluate(db, u, NOW) == ["premiere-seance"]
    # A concurrent request read the unlocked keys before this one inserted them.
    monkeypatch.setattr(achievements, "unlocked_keys", lambda db, user: set())
    assert achievements.evaluate(db, u, NOW) == []
    assert db.query(Achievement).filter_by(user_id=u.id, key="premiere-seance").count() == 1


def test_evaluation_failure_does_not_fail_the_action(client, db, monkeypatch):
    user(client, db)

    def boom(*a, **k):
        raise RuntimeError("boom")

    monkeypatch.setattr(achievements, "evaluate", boom)
    r = client.post("/api/session/complete")
    assert r.status_code == 200
    assert r.json()["unlocked"] == []
    assert r.json()["done"] == 1


def test_get_achievements_catches_up_on_past_progress_once(client, db):
    other = user(client, db, sub="other")
    items = make_items(db, 10)
    solid_cards(db, other, items)
    u = user(client, db, sub="me")
    solid_cards(db, u, items)
    assert db.query(Achievement).filter_by(user_id=u.id).count() == 0
    r = client.get("/api/achievements")
    assert r.status_code == 200
    assert keys(r.json()) == ["solides-10"]
    by_key = {a["key"]: a for a in r.json()["achievements"]}
    assert by_key["solides-10"]["unlocked_at"] is not None
    assert by_key["solides-50"]["unlocked_at"] is None
    assert client.get("/api/achievements").json()["unlocked"] == []
    assert db.query(Achievement).filter_by(user_id=u.id, key="solides-10").count() == 1


def test_get_achievements_never_unlocks_moments(client, db):
    user(client, db)
    set_now(datetime(2026, 1, 1, 22, 30, tzinfo=timezone.utc))
    assert client.get("/api/achievements").json()["unlocked"] == []


def test_get_profile_catches_up_so_cosmetics_are_unlocked(client, db):
    u = user(client, db)
    items = make_items(db, 10)
    solid_cards(db, u, items)
    body = client.get("/api/profile").json()
    assert keys(body) == ["solides-10"]
    assert body["unlocked"][0]["unlocks"] == [{"kind": "accessory", "id": "megane", "label_fr": "Lunettes rondes"}]
    acc = {a["id"]: a for a in body["catalog"]["accessories"]}
    assert acc["megane"]["unlocked"]
    assert db.query(Achievement).filter_by(user_id=u.id, key="solides-10").count() == 1
    assert client.get("/api/profile").json()["unlocked"] == []
    assert client.get("/api/achievements").json()["unlocked"] == []


def test_put_catches_up_before_checking_unlocks(client, db):
    u = user(client, db)
    solid_cards(db, u, make_items(db, 10))  # meets solides-10 (megane), no achievement row yet
    r = client.put("/api/profile", json={"character": "kon", "bandana": "vermillon",
                                         "accessory": "megane", "background": "sanctuaire"})
    assert r.status_code == 200, r.text
    assert r.json()["accessory"] == "megane"
    assert r.json()["unlocked"] == []


def test_put_answers_409_when_the_save_keeps_failing(client, db, monkeypatch):
    from sqlalchemy.exc import IntegrityError

    u = user(client, db)

    def conflict():
        raise IntegrityError("insert", {}, Exception("race"))

    monkeypatch.setattr(db, "commit", conflict)
    r = client.put("/api/profile", json={"character": "ken", "bandana": "vermillon",
                                         "accessory": None, "background": "sanctuaire"})
    assert r.status_code == 409
    assert r.json() == {"detail": "Conflict, retry"}
    monkeypatch.undo()
    db.rollback()
    assert db.get(Profile, u.id) is None


def test_plain_meaning_review_skips_the_pitfall_check(client, db, monkeypatch):
    u = user(client, db)
    items = make_items(db, 2)
    meaning = srs.new_card(u.id, items[0].id, NOW, kind="meaning")
    reading = srs.new_card(u.id, items[1].id, NOW, kind="reading")
    db.add_all([meaning, reading])
    db.commit()
    calls = []
    monkeypatch.setattr(achievements, "_pitfall_vanquished", lambda *a: calls.append(a[3]) or set())
    assert client.post("/api/reviews", json={"card_id": meaning.id, "rating": 3}).status_code == 200
    assert calls == []
    client.post("/api/reviews", json={"card_id": reading.id, "rating": 3, "typed": "ご"})
    assert calls == [{items[1].id}]


@pytest.mark.parametrize("method, path, body, groups", [
    ("post", "/api/session/complete", None, {"premiers-pas", "semaines", "moments"}),
    ("post", "/api/stories/s0/finish", {}, {"premiers-pas", "histoires"}),
    ("post", "/api/placement", {"known": []}, {"premiers-pas"}),
    ("get", "/api/achievements", None, set(achievements.GROUPS) - {"moments"}),
    ("get", "/api/profile", None, set(achievements.GROUPS) - {"moments"}),
])
def test_each_action_evaluates_only_its_groups(client, db, monkeypatch, method, path, body, groups):
    add_stories(db, ["thé"])
    user(client, db)
    seen = []
    real = achievements._met
    monkeypatch.setattr(
        achievements, "_met", lambda db, user, now, g, *a: seen.append(g) or real(db, user, now, g, *a)
    )
    r = client.get(path) if method == "get" else client.post(path, json=body)
    assert r.status_code == 200
    assert seen == [groups]


def test_moments_only_on_the_first_completion_of_the_day(client, db):
    user(client, db)
    set_now(datetime(2026, 6, 10, 10, 0, tzinfo=timezone.utc))  # 12:00 in Paris
    assert keys(client.post("/api/session/complete").json()) == ["premiere-seance"]
    set_now(datetime(2026, 6, 10, 20, 30, tzinfo=timezone.utc))  # 22:30 the same Paris day
    assert keys(client.post("/api/session/complete").json()) == []
    set_now(datetime(2026, 6, 11, 20, 30, tzinfo=timezone.utc))  # next day, first completion
    assert keys(client.post("/api/session/complete").json()) == ["oiseau-de-nuit"]


def test_evaluate_keeps_keys_committed_before_a_failure(db, monkeypatch):
    u = User(sub="k", display_name="K")
    db.add(u)
    db.commit()
    db.add(DayLog(user_id=u.id, day=NOW.date()))
    db.commit()
    real_commit = db.commit
    state = {"n": 0}

    def flaky():
        state["n"] += 1
        if state["n"] == 2:
            raise RuntimeError("db hiccup")
        real_commit()

    monkeypatch.setattr(db, "commit", flaky)
    early = datetime(2026, 12, 2, 6, 30, tzinfo=timezone.utc)  # 07:30 in Paris
    got = achievements.evaluate(db, u, NOW, {"premiers-pas", "moments"}, session_at=early)
    # premiere-seance commits, leve-tot fails, neige still commits.
    assert got == ["premiere-seance", "neige"]
    monkeypatch.undo()
    assert {a.key for a in db.query(Achievement).filter_by(user_id=u.id)} == {"premiere-seance", "neige"}
