"""Responses in the learner's language: profile setting, else Accept-Language, else French."""
from datetime import datetime, timezone

import pytest

from app.models import Achievement, Item, Story, User
from app.services import language

NOW = datetime(2026, 12, 2, 10, 0, tzinfo=timezone.utc)
KON = {"character": "kon", "bandana": "vermillon", "accessory": None, "background": "sanctuaire"}


@pytest.fixture(autouse=True)
def fixed_now():
    from app.main import app
    from app.services.clock import get_now

    app.dependency_overrides[get_now] = lambda: NOW
    yield


def me(client, db, sub="u1", lang=None):
    client.get("/api/me")
    user = db.query(User).filter_by(sub=sub).one()
    if lang is not None:
        user.language = lang
        db.commit()
    return user


def add_words(db):
    db.add_all([
        Item(slug="mizu", jp="水", reading="みず", meaning_fr="eau", meaning_en="water", pos="nom",
             example_jp="水を飲む。", example_fr="Boire de l'eau.", example_en="I drink water.", freq_rank=1),
        # No English yet: French it is.
        Item(slug="yama", jp="山", reading="やま", meaning_fr="montagne", pos="adjectif-na",
             example_jp="山に行く。", example_fr="Aller à la montagne.", freq_rank=2),
    ])
    db.commit()


def add_story(db, english=True):
    db.add(Story(
        slug="s1", title_jp="雨", title_fr="La pluie", title_en="Rain" if english else None,
        theme="cuisine", level=1, sort_order=1,
        segments=[{"t": "水", "r": "みず", "g": "eau", "ge": "water", "s": "mizu"},
                  {"t": "山", "r": "やま", "g": "montagne", "s": "yama"}, {"t": "。"}],
        translation_fr="De l'eau.", translation_en="Some water." if english else None, word_slugs=["mizu"],
    ))
    db.commit()


def new_cards(client, **headers):
    body = client.post("/api/session/start", headers=headers).json()
    return {c["item"]["slug"]: c["item"] for c in body["new"]}


# The rule


@pytest.mark.parametrize("header, expected", [
    (None, None),
    ("", None),
    ("en-US,en;q=0.9", "en"),
    ("fr-FR,fr;q=0.9,en;q=0.8", "fr"),
    ("de-DE,de;q=0.9,en;q=0.8,fr;q=0.7", "en"),
    ("fr;q=0.5, en", "en"),
    ("ja, *;q=0.1", None),
    ("en;q=0, fr", "fr"),
])
def test_accept_language_picks_the_first_of_fr_or_en(header, expected):
    assert language.from_accept_language(header) == expected


def test_profile_setting_wins_over_the_header():
    assert language.resolve("fr", "en-US") == "fr"
    assert language.resolve("en", "fr-FR") == "en"
    assert language.resolve(None, "en-GB") == "en"
    assert language.resolve(None, None) == "fr"


# Words


def test_english_user_gets_english_meaning_example_and_pos(client, as_user, db):
    as_user()
    me(client, db, lang="en")
    add_words(db)

    items = new_cards(client)

    assert items["mizu"]["meaning_fr"] == "water"
    assert items["mizu"]["example_fr"] == "I drink water."
    assert items["mizu"]["pos"] == "noun"
    assert set(items["mizu"]) == {"slug", "jp", "reading", "meaning_fr", "pos", "example_jp", "example_fr"}


def test_missing_english_falls_back_to_french(client, as_user, db):
    as_user()
    me(client, db, lang="en")
    add_words(db)

    items = new_cards(client)

    assert items["yama"]["meaning_fr"] == "montagne"
    assert items["yama"]["example_fr"] == "Aller à la montagne."
    assert items["yama"]["pos"] == "na-adjective"


def test_accept_language_en_with_no_profile_language_gets_english(client, as_user, db):
    as_user()
    me(client, db)
    add_words(db)

    items = new_cards(client, **{"Accept-Language": "en-US,en;q=0.9"})

    assert items["mizu"]["meaning_fr"] == "water"


def test_french_by_default_and_for_a_french_profile_whatever_the_header(client, as_user, db):
    as_user()
    me(client, db, lang="fr")
    add_words(db)

    items = new_cards(client, **{"Accept-Language": "en"})

    assert items["mizu"]["meaning_fr"] == "eau"
    assert items["mizu"]["pos"] == "nom"


# Stories


def test_story_in_english_with_english_glosses_in_g(client, as_user, db):
    as_user()
    me(client, db, lang="en")
    add_words(db)
    add_story(db)

    listed = client.get("/api/stories").json()
    story = client.get("/api/stories/s1").json()

    assert listed[0]["title_fr"] == "Rain"
    assert story["title_fr"] == "Rain"
    assert story["translation_fr"] == "Some water."
    assert [s.get("g") for s in story["segments"]] == ["water", "montagne", None]
    assert all("ge" not in s for s in story["segments"])
    assert story["words"]["mizu"]["meaning_fr"] == "water"
    assert story["theme"] == "cuisine"  # a key, translated by the browser


def test_story_in_french_drops_the_english_gloss(client, as_user, db):
    as_user()
    me(client, db)
    add_words(db)
    add_story(db)

    story = client.get("/api/stories/s1").json()

    assert story["title_fr"] == "La pluie"
    assert story["segments"][0] == {"t": "水", "r": "みず", "g": "eau", "s": "mizu"}


def test_story_without_english_falls_back_to_french(client, as_user, db):
    as_user()
    me(client, db, lang="en")
    add_words(db)
    add_story(db, english=False)

    story = client.get("/api/stories/s1").json()
    brief = client.post("/api/session/start").json()["story"]

    assert story["title_fr"] == "La pluie" == brief["title_fr"]
    assert story["translation_fr"] == "De l'eau."


# Achievements and cosmetics


def test_english_user_gets_english_achievements_and_cosmetics(client, as_user, db):
    as_user()
    user = me(client, db, lang="en")
    db.add(Achievement(user_id=user.id, key="premiere-seance", unlocked_at=NOW))
    db.commit()

    seals = {a["key"]: a for a in client.get("/api/achievements").json()["achievements"]}
    profile = client.get("/api/profile").json()

    assert seals["premiere-seance"]["title_fr"] == "First session"
    assert seals["premiere-seance"]["description_fr"] == "Finish your first session."
    assert seals["premiere-seance"]["unlocks"] == [{"kind": "accessory", "id": "hachimaki", "label_fr": "Hachimaki"}]
    assert seals["solides-1000"]["title_fr"] == "1,000 words remembered"
    assert seals["conteur-obaachan"]["description_fr"] == "Read all of Grandma's cooking stories."
    characters = {c["id"]: c for c in profile["catalog"]["characters"]}
    assert characters["obaachan"]["label_fr"] == "Grandma"
    assert characters["obaachan"]["unlock_title_fr"] == "Grandma's stories"
    bandanas = {c["id"]: c for c in profile["catalog"]["bandanas"]}
    assert bandanas["fuji"]["label_fr"] == "Wisteria"
    assert "label_en" not in bandanas["fuji"]
    assert profile["language"] == "en"


def test_unlocked_seal_comes_in_the_request_language(client, as_user, db):
    as_user()
    me(client, db)

    body = client.post("/api/session/complete", headers={"Accept-Language": "en"}).json()

    titles = {a["key"]: a["title_fr"] for a in body["unlocked"]}
    assert titles["premiere-seance"] == "First session"
    assert titles["neige"] == "Snow day"


def test_every_achievement_and_cosmetic_has_an_english_text():
    from app.services import achievements, cosmetics

    for a in achievements.CATALOG:
        assert a["title_en"] and a["description_en"]
        assert "—" not in a["title_en"] + a["description_en"]
    for entries in cosmetics.KINDS.values():
        for c in entries:
            assert c["label_en"] and "—" not in c["label_en"]


# The profile setting


def test_put_language_saves_and_answers_in_it(client, as_user, db):
    as_user()
    me(client, db)
    assert client.get("/api/profile").json()["language"] is None

    r = client.put("/api/profile", json={**KON, "language": "en"})

    assert r.status_code == 200
    assert r.json()["language"] == "en"
    assert r.json()["catalog"]["characters"][3]["label_fr"] == "Grandma"
    assert db.query(User).one().language == "en"
    assert client.get("/api/me").json()["language"] == "en"


def test_put_without_language_leaves_it_and_null_follows_the_device(client, as_user, db):
    as_user()
    me(client, db, lang="en")

    assert client.put("/api/profile", json=KON).json()["language"] == "en"
    r = client.put("/api/profile", json={**KON, "language": None}, headers={"Accept-Language": "fr-FR"})

    assert r.json()["language"] is None
    assert r.json()["catalog"]["characters"][3]["label_fr"] == "La grand-mère"
    assert db.query(User).one().language is None


@pytest.mark.parametrize("value", ["de", "EN", "", 3, "english"])
def test_put_refuses_an_unknown_language(client, as_user, db, value):
    as_user()
    me(client, db)

    r = client.put("/api/profile", json={**KON, "language": value})

    assert r.status_code == 422
    assert db.query(User).one().language is None


# Stats


def test_top_lookups_in_english(client, as_user, db):
    as_user()
    me(client, db, lang="en")
    add_words(db)
    client.post("/api/lookups", json={"kind": "meaning", "item_slug": "mizu"})

    top = client.get("/api/stats").json()["top_lookups"]

    assert top[0]["meaning_fr"] == "water"
