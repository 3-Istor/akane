"""Parler pour de vrai (flag speaking): the scenes, the self-ratings and the text for Claude."""
import copy
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import unquote

import pytest

from app.content import scenes
from app.content.schema import ContentError, load_stories, load_words
from app.content.sync import DEFAULT_CONTENT_DIR, sync
from app.models import Card, Event, Item, JlptAttempt, ScenePractice, Story, StoryRead, User
from app.services import srs

NOW = datetime(2026, 12, 3, 10, 0, tzinfo=timezone.utc)
AUDIO_WORDS = Path(__file__).resolve().parents[2] / "frontend" / "public" / "audio" / "words"


@pytest.fixture(autouse=True)
def fixed_now():
    from app.main import app
    from app.services.clock import get_now

    app.dependency_overrides[get_now] = lambda: NOW
    yield


def me(client, db, sub="u1", name="Brian"):
    from app.main import app
    from app.security import current_claims

    app.dependency_overrides[current_claims] = lambda: {
        "sub": sub, "given_name": name, "email": f"{name.lower()}@example.org"}
    client.get("/api/me")
    return db.query(User).filter_by(sub=sub).one()


@pytest.fixture
def synced(db):
    sync(db, DEFAULT_CONTENT_DIR)
    db.commit()
    return db


def raw():
    return json.loads(scenes.SCENES_FILE.read_text(encoding="utf-8"))


def word_slugs():
    return {w.slug for w in load_words(DEFAULT_CONTENT_DIR / "words")}


def story_slugs():
    return {s.slug for s in load_stories(DEFAULT_CONTENT_DIR / "stories", word_slugs())}


# ---------------------------------------------------------------- content


def test_the_repository_scenes_are_valid():
    c = scenes.load(word_slugs=word_slugs(), story_slugs=story_slugs())
    assert 8 <= len(c.scenes) <= 12
    for s in c.scenes:
        assert 4 <= len(s.tasks) <= 6
        for t in s.tasks:
            assert 2 <= len(t.answers) <= 4
            assert len(t.distractors) == 2
    assert "—" not in scenes.SCENES_FILE.read_text(encoding="utf-8")


def test_the_scenes_asked_for_are_there_and_most_link_a_story():
    c = scenes.load()
    slugs = {s.slug for s in c.scenes}
    assert {"restaurant-entrer", "restaurant-commander", "restaurant-addition", "konbini", "gare", "chemin",
            "se-presenter", "hotel", "vetements", "medecin"} <= slugs
    assert sum(bool(s.stories) for s in c.scenes) >= len(c.scenes) - 1


# Polite endings (です/ます and their forms); set phrases are listed one by one.
POLITE = ("です", "ます", "ました", "ください", "下さい", "でした", "ません", "ございます", "ございました", "でしょう")
SET_PHRASES = {"肉はちょっと"}


def test_every_answer_is_polite():
    for s in scenes.load().scenes:
        for t in s.tasks:
            for a in t.answers:
                text = "".join(tok.t for tok in a if not scenes.is_punct(tok.t))
                core = text[:-1] if text.endswith(("か", "ね")) else text
                assert core.endswith(POLITE) or text in SET_PHRASES, (s.slug, t.id, text)


@pytest.mark.skipif(not AUDIO_WORDS.is_dir(), reason="the frontend audio is not in the backend image (CI)")
def test_key_words_have_their_audio():
    for s in scenes.load().scenes:
        for t in s.tasks:
            for w in t.words:
                assert (AUDIO_WORDS / f"{w}.m4a").exists(), (s.slug, t.id, w)


def test_tokens_read_like_the_words_they_link():
    words = {w.slug: w for w in load_words(DEFAULT_CONTENT_DIR / "words")}
    for s in scenes.load().scenes:
        for t in s.tasks:
            for a in t.answers:
                for tok in a:
                    for w in t.words:
                        if tok.t == words[w].jp:
                            assert (tok.r or tok.t) == words[w].reading, (s.slug, t.id, tok.t)


def broken(change):
    data = raw()
    change(data["scenes"][0]["tasks"][0])
    return data


def test_a_kanji_token_needs_its_reading():
    def change(task):
        task["answers"][0][0].pop("r")

    with pytest.raises(ContentError, match="needs its reading"):
        scenes.validate(broken(change))


def test_a_distractor_cannot_be_a_tile_of_the_model():
    def change(task):
        task["distractors"][0] = copy.deepcopy(task["answers"][0][0])

    with pytest.raises(ContentError, match="distractors"):
        scenes.validate(broken(change))


def test_unknown_words_and_stories_are_refused():
    def change(task):
        task["words"] = ["no-such-word"]

    with pytest.raises(ContentError, match="unknown word"):
        scenes.validate(broken(change), word_slugs())
    data = raw()
    data["scenes"][0]["stories"] = ["no-such-story"]
    with pytest.raises(ContentError, match="unknown story"):
        scenes.validate(data, story_slugs=story_slugs())


def test_an_em_dash_is_refused():
    def change(task):
        task["prompt_fr"] = "Dis bonjour — poliment"

    with pytest.raises(ContentError, match="em dash"):
        scenes.validate(broken(change))


# ---------------------------------------------------------------- API


def test_list_gives_every_scene_in_the_language_asked(client, synced):
    me(client, synced)
    r = client.get("/api/scenes")
    assert r.status_code == 200
    body = r.json()
    assert body["on"] is True and body["suggestion"] is None
    assert len(body["scenes"]) == len(scenes.content().scenes)
    first = body["scenes"][0]
    assert first["title"] == "Entrer au restaurant" and first["done"] == 0
    assert first["stories"][0] == {"slug": "ramen-sous-la-pluie", "title": "Des ramen un jour de pluie"}
    en = client.get("/api/scenes", headers={"Accept-Language": "en"}).json()
    assert en["scenes"][0]["title"] == "Walking into a restaurant"


def test_a_scene_gives_its_tasks_with_key_words(client, synced):
    me(client, synced)
    r = client.get("/api/scenes/gare")
    assert r.status_code == 200
    body = r.json()
    assert body["role"] == "l'employé du guichet" and body["tip"]
    task = body["items"][0]
    assert task["id"] == "billet" and task["last"] is None and task["tries"] == 0
    assert {k: task["answers"][0][0][k] for k in ("t", "r")} == {"t": "京都", "r": "きょうと"}
    assert {"slug": "kippu", "jp": "切符", "reading": "きっぷ", "meaning_fr": "billet (de train, de métro)"} in task["words"]
    assert client.get("/api/scenes/nowhere").status_code == 404


def test_ratings_are_kept_per_task_and_hard_tasks_come_first(client, synced):
    user = me(client, synced)
    for task, rating in [("billet", "easy"), ("changer", "stuck"), ("heure", "hesitated"), ("changer", "stuck")]:
        r = client.post("/api/scenes/gare/ratings", json={"task": task, "rating": rating, "correct": False,
                                                            "mode": "typing"})
        assert r.status_code == 200
    assert r.json() == {"task": "changer", "rating": "stuck", "tries": 2}
    order = [t["id"] for t in client.get("/api/scenes/gare").json()["items"]]
    assert order == ["changer", "heure", "quai", "arret", "billet"]
    rows = synced.query(ScenePractice).filter_by(user_id=user.id).all()
    assert len(rows) == 3
    summary = next(s for s in client.get("/api/scenes").json()["scenes"] if s["slug"] == "gare")
    assert (summary["done"], summary["stuck"]) == (3, 1)
    # No FSRS card is touched.
    assert synced.query(Card).filter_by(user_id=user.id).count() == 0


def test_a_rating_leaves_an_event_without_text(client, synced):
    me(client, synced)
    client.post("/api/scenes/konbini/ratings", json={"task": "sac", "rating": "easy", "correct": True})
    event = synced.query(Event).filter_by(name="scene_rate").one()
    assert event.feature == "speaking"
    assert event.props == {"scene": "konbini", "rating": "easy", "mode": "tiles", "correct": True}


def test_rating_refuses_unknown_tasks_bad_values_and_a_switched_off_test(client, synced):
    user = me(client, synced)
    assert client.post("/api/scenes/gare/ratings", json={"task": "nope", "rating": "easy"}).status_code == 404
    assert client.post("/api/scenes/nope/ratings", json={"task": "billet", "rating": "easy"}).status_code == 404
    assert client.post("/api/scenes/gare/ratings", json={"task": "billet", "rating": "great"}).status_code == 422
    user.flags = {"speaking": False}
    synced.commit()
    assert client.post("/api/scenes/gare/ratings", json={"task": "billet", "rating": "easy"}).status_code == 409
    assert client.get("/api/scenes").json()["on"] is False


def test_ratings_are_per_learner(client, synced):
    me(client, synced, sub="u1")
    client.post("/api/scenes/gare/ratings", json={"task": "billet", "rating": "stuck"})
    me(client, synced, sub="u2", name="Yuki")
    body = client.get("/api/scenes/gare").json()
    assert all(t["last"] is None for t in body["items"])


def read_story(db, user, slug, at):
    story = db.query(Story).filter_by(slug=slug).one()
    db.add(StoryRead(user_id=user.id, story_id=story.id, finished_at=at))
    db.commit()


def test_a_story_read_this_week_suggests_its_scene_until_it_is_practised(client, synced):
    user = me(client, synced)
    read_story(synced, user, "shinkansen-vers-le-fuji", NOW - timedelta(days=10))
    assert client.get("/api/scenes").json()["suggestion"] is None
    read_story(synced, user, "ramen-sous-la-pluie", NOW - timedelta(days=1))
    suggestion = client.get("/api/scenes").json()["suggestion"]
    assert suggestion == {"scene": "restaurant-entrer", "title": "Entrer au restaurant",
                          "story_slug": "ramen-sous-la-pluie", "story_title": "Des ramen un jour de pluie"}
    client.post("/api/scenes/restaurant-entrer/ratings", json={"task": "menu", "rating": "easy"})
    assert client.get("/api/scenes").json()["suggestion"] is None


# ---------------------------------------------------------------- the text for Claude


def give_words(db, user, n_solid=3, n_learning=2):
    items = db.query(Item).filter_by(kind="word").order_by(Item.id).limit(n_solid + n_learning).all()
    for n, item in enumerate(items):
        card = srs.new_card(user.id, item.id, NOW)
        card.stability = 30.0 + n if n < n_solid else 2.0 + n
        card.verified = True
        db.add(card)
    db.commit()
    return items


def test_the_text_for_claude_holds_the_scene_the_level_and_the_words_and_nothing_personal(client, synced):
    user = me(client, synced, sub="kc-1234-secret", name="Brian")
    user.display_name = "Brian Dupont"
    synced.commit()
    items = give_words(synced, user)
    r = client.get("/api/scenes/restaurant-commander/claude")
    assert r.status_code == 200
    body = r.json()
    prompt = body["prompt"]
    assert len(prompt) < 3000
    assert "Commander" in prompt and "le serveur" in prompt and "Commande un ramen au miso." in prompt
    assert "débutant, vers le N5" in prompt and body["words"] == 5
    for item in items:
        assert item.jp in prompt
    # Retained words come first.
    assert prompt.index(items[2].jp) < prompt.index(items[3].jp)
    assert "indice" in prompt and "tableau" in prompt and "3 mots" in prompt
    for secret in ("Brian", "Dupont", "kc-1234-secret", "@", "example.org"):
        assert secret not in prompt
    assert body["web_url"].startswith("https://claude.ai/new?q=")
    assert body["app_url"].startswith("claude://claude.ai/new?q=")
    assert unquote(body["web_url"].split("?q=", 1)[1]) == prompt
    assert " " not in body["web_url"] and "\n" not in body["app_url"]


def test_the_text_for_claude_follows_the_language_and_the_jlpt_estimate(client, synced):
    user = me(client, synced)
    synced.add(JlptAttempt(user_id=user.id, seed=1, started_at=NOW, finished_at=NOW,
                           result={"overall": {"low": "N5", "high": "N4"}}))
    synced.commit()
    body = client.get("/api/scenes/gare/claude", headers={"Accept-Language": "en"}).json()
    assert body["level"] == "JLPT between N5 and N4 (Akane's estimate)"
    assert "You play the ticket clerk." in body["prompt"] and "I know only a few words" in body["prompt"]
    assert client.get("/api/scenes/nowhere/claude").status_code == 404


def test_the_text_for_claude_keeps_at_most_sixty_words_and_stays_short(client, synced):
    user = me(client, synced)
    give_words(synced, user, n_solid=80, n_learning=0)
    for s in scenes.content().scenes:
        body = client.get(f"/api/scenes/{s.slug}/claude").json()
        assert body["words"] <= 60 and len(body["prompt"]) < 3000, s.slug
        # The desktop app cuts q near 14,000 characters: the encoded text stays well below.
        assert len(body["app_url"]) < 12000, s.slug
