"""Écrire, le parcours: kanji one by one, expressions, sentences once their words are known, and the day's writing
slot (docs/superpowers/specs/2026-12-06-ecrire-parcours-design.md)."""
import json
from datetime import timedelta

import fsrs
import pytest

from app.content import expressions as expressions_content
from app.content.schema import ContentError
from app.services import writing_path as path
from app.test_writing import CLOCK, NOW, add_card, read_story, setup  # noqa: F401 (fixtures)


@pytest.fixture(autouse=True)
def fixed_now():
    from app.main import app
    from app.services.clock import get_now

    CLOCK["now"] = NOW
    app.dependency_overrides[get_now] = lambda: CLOCK["now"]
    yield


def rate(client, key, rating, shadow=False):
    return client.post("/api/writing/reviews", json={"key": key, "rating": rating, "shadow": shadow})


def learn(db, setup, *slugs, review=False):
    for slug in slugs:
        card = add_card(db, setup["user"], setup["items"][slug])
        if review:
            card.state = int(fsrs.State.Review)
            card.stability = 10.0
            card.due = NOW + timedelta(days=5)
    db.commit()


# ---------------------------------------------------------------- the kanji path

def test_the_kanji_path_goes_from_simple_to_complex():
    rank = path.kanji_rank()
    order = path.path_order(["曜", "夜", "日", "雨"])
    assert order[0] == "日"  # 4 strokes, a component everywhere
    assert order[-1] == "曜"  # 18 strokes
    assert all(rank[a] <= rank[b] for a, b in zip(order, order[1:]))
    assert path.stroke_slice(4) == 0 and path.stroke_slice(5) == 1 and path.stroke_slice(11) == 3


def test_the_atelier_hook_puts_a_kanji_after_its_components(tmp_path):
    f = tmp_path / "atelier.json"
    f.write_text(json.dumps({"paliers": [{"components": ["日", {"c": "亻"}]}, {"components": ["夕"], "kanji": ["雨"]}]}))
    atelier = path._atelier_paliers(f)
    assert atelier == ({"日": 0, "亻": 0, "夕": 1}, {"雨": 1}, 2)
    assert path.palier_of("明", ["日", "月"], atelier) == 2  # 月 in no palier: after the last
    assert path.palier_of("昨", ["日"], atelier) == 0
    assert path.palier_of("雨", [], atelier) == 1
    # Missing or of another shape: every kanji on palier 0.
    assert path._atelier_paliers(tmp_path / "none.json") == ({}, {}, 0)
    f.write_text("[1, 2]")
    assert path._atelier_paliers(f) == ({}, {}, 0)
    assert path.palier_of("明", ["日"], ({}, {}, 0)) == 0


def test_kanji_one_by_one_comes_from_the_learners_words(client, setup, db):
    r = client.get("/api/writing/kanji")
    assert r.status_code == 200, r.text
    assert r.json() == {"items": [], "written": 0, "pool": 0}
    learn(db, setup, "yoru", "kinyoubi")  # 夜 金 曜 日
    body = client.get("/api/writing/kanji").json()
    assert body["pool"] == 4 and body["written"] == 0
    chars = [i["text"] for i in body["items"]]
    assert chars == path.path_order(["夜", "金", "曜", "日"])[:3]
    first = body["items"][0]
    assert first["key"] == f"k:{first['text']}" and first["kind"] == "kanji" and first["stage"] == "new"
    assert first["kanji"]["strokes"] and first["kanji"]["meaning"]
    assert first["kanji"]["example"]["jp"] == "金曜日"  # one of the learner's words written with it
    assert first["tokens"] == [{"t": first["text"], "r": None, "accept_kana": False}]


def test_kanji_by_char_and_unknown(client, setup, db):
    body = client.get("/api/writing/kanji?char=雨").json()
    assert [i["key"] for i in body["items"]] == ["k:雨"]
    assert body["items"][0]["kanji"]["example"]["jp"] == "雨"
    assert client.get("/api/writing/kanji?char=x").status_code == 404
    assert client.get("/api/writing/kanji?char=日本").status_code == 404


def test_a_kanji_card_learns_and_comes_back_due_first(client, setup, db):
    learn(db, setup, "yoru", "kinyoubi")
    first = path.path_order(["夜", "金", "曜", "日"])[0]
    r = rate(client, f"k:{first}", 1)
    assert r.status_code == 200, r.text
    assert r.json()["stage"] == "learning"
    CLOCK["now"] = NOW + timedelta(minutes=30)
    body = client.get("/api/writing/kanji").json()
    assert body["items"][0]["key"] == f"k:{first}" and body["items"][0]["stage"] == "learning"
    assert body["written"] == 1
    assert rate(client, "k:x", 3).status_code == 404
    assert rate(client, "k:日本", 3).status_code == 422
    assert rate(client, "k:犬", 3).status_code in (200, 404)  # a kanji of Akane or not, never a 500


def test_unknown_kanji_or_expression_is_404(client, setup, db):
    assert rate(client, "k:鬱", 3).status_code == 404
    assert rate(client, "e:nope", 3).status_code == 404
    assert rate(client, "e:Bad", 3).status_code == 422


# ---------------------------------------------------------------- expressions

def test_the_repository_expressions_are_valid():
    content = expressions_content.load()
    assert len(content.expressions) >= 40
    ids = [x.id for x in content.expressions]
    assert ids[0] == "ohayou"
    assert {"ganbatte", "irasshaimase", "itadakimasu", "otsukaresama", "yoroshiku", "sumimasen", "dokidoki",
            "wakuwaku", "pekopeko", "perapera", "yukkuri"} <= set(ids)
    assert {x.kind for x in content.expressions} == {"phrase", "mimetic"}


def expression(**over):
    x = {"id": "a", "kind": "phrase", "tokens": [{"t": "どうぞ"}], "meaning_fr": "m", "meaning_en": "m",
         "note_fr": "n", "note_en": "n", "example": {"tokens": [{"t": "どうぞ"}, {"t": "。"}], "fr": "f", "en": "e"}}
    return {**x, **over}


@pytest.mark.parametrize("bad, message", [
    ({"tokens": [{"t": "元気"}]}, "needs its reading"),
    ({"tokens": [{"t": "げんき", "r": "げんき"}]}, "no reading"),
    ({"tokens": [{"t": "ありがとうございましたよね"}]}, "1 to 12"),
    ({"tokens": [{"t": "どうぞ"}, {"t": "。"}]}, "no punctuation"),
    ({"tokens": [{"t": "どう ぞ"}]}, "no space"),
    ({"id": "Ab"}, "id must"),
    ({"kind": "other"}, "kind"),
    ({"note_fr": "un tiret — long"}, "em dash"),
])
def test_bad_expressions_stop_the_sync(bad, message):
    with pytest.raises(ContentError, match=message):
        expressions_content.validate({"expressions": [expression(**bad)]})
    with pytest.raises(ContentError, match="duplicate id"):
        expressions_content.validate({"expressions": [expression(), expression(tokens=[{"t": "どうも"}])]})


def test_expressions_new_then_due_and_kana_for_unknown_kanji(client, setup, db):
    body = client.get("/api/writing/expressions").json()
    assert body["written"] == 0 and body["total"] == len(expressions_content.content().expressions)
    assert [i["key"] for i in body["items"]] == ["e:ohayou", "e:konnichiwa", "e:konbanwa"]
    one = body["items"][0]
    assert one["kind"] == "expression" and one["stage"] == "new" and one["meaning"] == "Bonjour (le matin)"
    assert one["expression"]["note"] and one["expression"]["example"] and one["expression"]["example_tr"]
    assert rate(client, "e:yoroshiku", 1).status_code == 200
    CLOCK["now"] = NOW + timedelta(minutes=20)
    body = client.get("/api/writing/expressions").json()
    yoroshiku = body["items"][0]
    assert yoroshiku["key"] == "e:yoroshiku" and yoroshiku["stage"] == "learning"
    # 願 is in none of the learner's words: its kana are accepted.
    assert [t["accept_kana"] for t in yoroshiku["tokens"]] == [False, False, True, False]
    assert yoroshiku["tokens"][2] == {"t": "願い", "r": "ねがい", "accept_kana": True}


def test_expressions_in_english(client, setup, db):
    client.patch("/api/me/settings", json={})
    body = client.get("/api/writing/expressions", headers={"Accept-Language": "en"}).json()
    assert body["items"][0]["meaning"] == "Good morning"


# ---------------------------------------------------------------- the day's slot

def test_the_days_slot_new_items_of_the_path(client, setup, db):
    r = client.get("/api/writing/today")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["minutes"] == 15
    # A beginner with no word: no kanji yet, the first expression.
    assert [i["key"] for i in body["items"]] == ["e:ohayou"] and body["new"] == 1 and body["due"] == 0
    learn(db, setup, "yoru", "kinyoubi")
    keys = [i["key"] for i in client.get("/api/writing/today").json()["items"]]
    order = path.path_order(["夜", "金", "曜", "日"])
    assert keys == [f"k:{order[0]}", f"k:{order[1]}", "e:ohayou"]


def test_the_slot_gives_dues_first_and_no_more_new_after_a_reload(client, setup, db):
    learn(db, setup, "yoru", "kinyoubi")
    order = path.path_order(["夜", "金", "曜", "日"])
    assert rate(client, f"k:{order[0]}", 1).status_code == 200
    assert rate(client, "e:ohayou", 3).status_code == 200
    CLOCK["now"] = NOW + timedelta(minutes=15)
    body = client.get("/api/writing/today").json()
    keys = [i["key"] for i in body["items"]]
    # The kanji rated Again is due; one new kanji left today, no new expression (one begun today).
    assert keys[0] == f"k:{order[0]}" and body["due"] >= 1
    assert f"k:{order[1]}" in keys and f"k:{order[2]}" not in keys
    assert not any(k.startswith("e:") and k != "e:ohayou" for k in keys)
    # The next Paris day: new items again.
    CLOCK["now"] = NOW + timedelta(days=1)
    keys = [i["key"] for i in client.get("/api/writing/today").json()["items"]]
    assert "e:konnichiwa" in keys


def test_the_slot_closed_today_stays_closed_on_every_device(client, as_user, setup, db):
    assert client.get("/api/writing/today").json()["closed"] is False
    r = client.post("/api/writing/today/close", json={"action": "elsewhere"})
    assert r.status_code == 204, r.text
    # Twice (two devices, a replay): one event.
    assert client.post("/api/writing/today/close", json={"action": "stop"}).status_code == 204
    from app.models import Event

    assert db.query(Event).filter(Event.name == "writing_slot_close").count() == 1
    assert client.get("/api/writing/today").json()["closed"] is True
    assert client.post("/api/writing/today/close", json={"action": "nope"}).status_code == 422
    # Never accepted from the app's events.
    bad = client.post("/api/events", json={"events": [{"name": "writing_slot_close"}]})
    assert bad.status_code == 422
    # The next Paris day: offered again; another learner never closed.
    CLOCK["now"] = NOW + timedelta(days=1)
    assert client.get("/api/writing/today").json()["closed"] is False
    CLOCK["now"] = NOW
    as_user("u2", "Aiko")
    client.get("/api/me")
    assert client.get("/api/writing/today").json()["closed"] is False


def test_a_sentence_comes_once_its_words_are_known(client, setup, db):
    read_story(db, setup["user"], setup["story"])
    learn(db, setup, "yoru")
    learn(db, setup, "ame", review=True)
    # No segment names its word: nothing says the words are known.
    assert not any(i["kind"] == "sentence" for i in client.get("/api/writing/today").json()["items"])
    story = setup["story"]
    slugs = {"夜": "yoru", "雨": "ame"}
    story.segments = [{**s, "s": slugs[s["t"]]} if s["t"] in slugs else dict(s) for s in story.segments]
    db.commit()
    sentences = [i for i in client.get("/api/writing/today").json()["items"] if i["kind"] == "sentence"]
    # 金曜日の夜です。 waits for 夜 (still learning); 外は雨です。 has its word in review.
    assert len(sentences) == 1
    s = sentences[0]
    assert s["key"] == "s:pluie:1" and s["text"] == "外は雨です。" and s["story_title"] == "La pluie"
    assert s["fr"] == "Dehors, il pleut." and s["stage"] == "new"


def test_the_writing_minutes_setting(client, setup, db):
    assert client.get("/api/me").json()["writing_minutes"] == 15
    r = client.patch("/api/me/settings", json={"writing_minutes": 5})
    assert r.status_code == 200 and r.json()["writing_minutes"] == 5
    assert client.get("/api/writing/today").json()["minutes"] == 5
    assert client.patch("/api/me/settings", json={"writing_minutes": 0}).json()["writing_minutes"] == 0
    assert client.patch("/api/me/settings", json={"writing_minutes": 7}).status_code == 422


def test_the_path_is_off_with_the_switch(client, setup, db):
    client.patch("/api/me/settings", json={"flags": {"writing": False}})
    for url in ("/api/writing/today", "/api/writing/kanji", "/api/writing/expressions"):
        assert client.get(url).status_code == 403, url
    assert client.post("/api/writing/today/close", json={"action": "skip"}).status_code == 403
    assert rate(client, "e:ohayou", 3).status_code == 403


def test_the_path_is_private(client, as_user, setup, db):
    assert rate(client, "e:ohayou", 3).status_code == 200
    as_user("u2", "Aiko")
    client.get("/api/me")
    body = client.get("/api/writing/expressions").json()
    assert body["written"] == 0 and body["items"][0]["stage"] == "new"
