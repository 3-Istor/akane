"""Pourquoi ce kanji, pourquoi ce mot: origins.json, its checks and its endpoints."""
import copy
import json
from pathlib import Path

import pytest

from app.content import origins as oc
from app.content.schema import ContentError, load_words
from app.content.sync import sync
from app.test_kanji import add_words

CONTENT = Path(__file__).resolve().parents[1] / "content"
SRC = "https://en.wiktionary.org/wiki/%E6%99%82#Chinese"

SAMPLE = {
    "source": {"name": "Wiktionary"},
    "kanji": {
        "時": {
            "type": "phono_semantic",
            "parts": [
                {"c": "日", "role": "meaning", "fr": "soleil", "en": "sun"},
                {"c": "寺", "role": "sound", "fr": "temple", "en": "temple"},
            ],
            "fr": "Le soleil pour le sens, 寺 pour le son.",
            "en": "The sun for the meaning, 寺 for the sound.",
            "src": SRC,
        },
    },
    "words": {
        "jikan": {
            "literal_fr": "intervalle de temps",
            "literal_en": "interval of time",
            "fr": "時 l'heure et 間 l'intervalle.",
            "en": "時 the hour and 間 the interval.",
            "src": "https://en.wiktionary.org/wiki/%E6%99%82%E9%96%93#Japanese",
        },
    },
}


@pytest.fixture
def sample(monkeypatch):
    found = oc.validate(copy.deepcopy(SAMPLE), {"時"}, {"jikan"})
    monkeypatch.setattr(oc, "content", lambda: found)
    return found


# ---------------------------------------------------------------- content

def test_the_repository_file_is_valid_and_every_entry_known():
    kanji = set(json.loads((CONTENT / "kanji" / "kanji.json").read_text(encoding="utf-8"))["kanji"])
    words = {w.slug for w in load_words(CONTENT / "words")}
    found = oc.load(oc.ORIGINS_FILE, kanji, words)
    assert found.kanji and found.words
    assert "—" not in oc.ORIGINS_FILE.read_text(encoding="utf-8")


def test_the_sync_checks_the_origins(tmp_path, db):
    import shutil

    shutil.copytree(CONTENT, tmp_path / "content")
    bad = json.loads((tmp_path / "content" / "kanji" / "origins.json").read_text(encoding="utf-8"))
    bad["words"]["not-a-word"] = SAMPLE["words"]["jikan"]
    (tmp_path / "content" / "kanji" / "origins.json").write_text(json.dumps(bad, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(ContentError, match="not-a-word"):
        sync(db, tmp_path / "content")


@pytest.mark.parametrize("change, message", [
    (lambda d: d["kanji"].update({"龍": d["kanji"]["時"]}), "not a kanji of Akane"),
    (lambda d: d["words"].update({"ryu": d["words"]["jikan"]}), "not a word of Akane"),
    (lambda d: d["kanji"]["時"].update({"type": "mnemonic"}), "`type`"),
    (lambda d: d["kanji"]["時"]["parts"][1].pop("en"), "exactly `c`, `role`, `fr` and `en`"),
    (lambda d: d["kanji"]["時"]["parts"][0].update({"role": "nose"}), "`role`"),
    (lambda d: d["kanji"]["時"].update({"fr": "Le soleil — et le temple."}), "em dash"),
    (lambda d: d["kanji"]["時"].update({"src": "https://example.org/時"}), "`src`"),
    (lambda d: d["kanji"]["時"].update({"variant": "時"}), "`variant`"),
    (lambda d: d["kanji"]["時"].update({"astuce": "x"}), "unknown keys"),
    (lambda d: d["words"]["jikan"].pop("literal_en"), "together"),
    (lambda d: d["words"]["jikan"].update({"en": ""}), "`en` a non-empty text"),
    (lambda d: d["words"]["jikan"].update({"fr": "x" * 500}), "longer than"),
])
def test_validate_refuses(change, message):
    data = copy.deepcopy(SAMPLE)
    change(data)
    with pytest.raises(ContentError, match=message):
        oc.validate(data, {"時"}, {"jikan"})


# ---------------------------------------------------------------- API

def test_a_kanji_page_carries_its_origin_in_the_language_asked(client, as_user, db, sample):
    as_user()
    add_words(db, client)
    body = client.get("/api/kanji/時").json()
    assert body["origin"] == {
        "type": "phono_semantic",
        "parts": [
            {"char": "日", "role": "meaning", "meaning": "soleil"},
            {"char": "寺", "role": "sound", "meaning": "temple"},
        ],
        "text": "Le soleil pour le sens, 寺 pour le son.", "variant": None, "src": SRC,
    }
    en = client.get("/api/kanji/時", headers={"Accept-Language": "en"}).json()["origin"]
    assert en["text"].startswith("The sun") and en["parts"][1]["meaning"] == "temple"


def test_a_kanji_without_an_explanation_has_none(client, as_user, db, sample):
    as_user()
    add_words(db, client)
    assert client.get("/api/kanji/晴").json()["origin"] is None


def test_the_index_lists_the_words_with_an_explanation(client, as_user, sample):
    as_user()
    assert client.get("/api/origins/words").json() == {"words": ["jikan"]}


def test_a_word_origin_in_french_and_english(client, as_user, sample):
    as_user()
    r = client.get("/api/origins/words/jikan")
    assert r.status_code == 200
    assert r.json() == {
        "slug": "jikan", "literal": "intervalle de temps", "text": "時 l'heure et 間 l'intervalle.",
        "src": SAMPLE["words"]["jikan"]["src"],
    }
    en = client.get("/api/origins/words/jikan", headers={"Accept-Language": "en"}).json()
    assert en["literal"] == "interval of time" and en["text"].startswith("時 the hour")


def test_a_word_without_an_explanation_is_404(client, as_user, sample):
    as_user()
    r = client.get("/api/origins/words/hare")
    assert r.status_code == 404
    assert r.json() == {"detail": "No origin written for this word"}


def test_the_real_file_is_served(client, as_user):
    as_user()
    oc.content.cache_clear()
    index = client.get("/api/origins/words").json()["words"]
    assert index
    body = client.get(f"/api/origins/words/{index[0]}").json()
    assert body["text"] and body["src"].startswith(oc.SRC_PREFIX)
