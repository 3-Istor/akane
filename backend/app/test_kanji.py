import copy
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from app.content import kanji as kc
from app.content.schema import ContentError, load_words
from app.models import Item, User
from app.services import kanji as service
from app.services import srs

NOW = datetime(2026, 12, 2, 10, 0, tzinfo=timezone.utc)
REPO_WORDS = Path(__file__).resolve().parents[1] / "content" / "words"
WORDS = [
    ("hare", "晴れ", "はれ", "beau temps", "fine weather", 283),
    ("shizuka", "静か", "しずか", "calme", "quiet", 180),
    ("aoi", "青い", "あおい", "bleu", "blue", 149),
    ("matsu", "待つ", "まつ", "attendre", "to wait", 127),
    ("ji", "時", "じ", "heure", "o'clock", 227),
    ("jikan", "時間", "じかん", "temps", "time", 223),
]


def add_words(db, client=None):
    if client is not None:
        client.get("/api/me")  # creates the learner
    items = {}
    for slug, jp, reading, fr, en, rank in WORDS:
        items[slug] = Item(slug=slug, jp=jp, reading=reading, meaning_fr=fr, meaning_en=en, pos="nom", freq_rank=rank)
    db.add_all(items.values())
    db.commit()
    return items


def user(db, sub="u1"):
    return db.query(User).filter_by(sub=sub).one()


def card(db, u, item, solid=False):
    c = srs.new_card(u.id, item.id, NOW - timedelta(days=30))
    if solid:
        c.state, c.stability, c.verified = 2, 30.0, True
    db.add(c)
    db.commit()


# ---------------------------------------------------------------- content

def test_every_kanji_of_akane_has_strokes_and_every_component_a_keyword():
    c = kc.load()
    used = {ch for w in load_words(REPO_WORDS) for ch in w.jp if "一" <= ch <= "鿿"}
    assert used == set(c.kanji), used ^ set(c.kanji)
    for ch, k in c.kanji.items():
        assert k["strokes"], ch
        for comp in k["components"]:
            assert comp["c"] in c.meanings, (ch, comp)
    assert "—" not in kc.MEANINGS_FILE.read_text(encoding="utf-8")


def test_strokes_and_families_look_right():
    c = kc.load()
    assert len(c.kanji["一"]["strokes"]) == 1 and c.kanji["一"]["components"] == []
    assert len(c.kanji["晴"]["strokes"]) == 12 and c.kanji["晴"]["phon"] == "青"
    assert [x["c"] for x in c.kanji["晴"]["components"]] == ["日", "青"]
    fam = c.families["青"]
    assert fam["reading"] == "セイ" and {"晴", "静", "清"} <= {m["c"] for m in fam["members"]}


def test_bad_content_is_refused():
    data = json.loads(kc.DATA_FILE.read_text(encoding="utf-8"))
    meanings = json.loads(kc.MEANINGS_FILE.read_text(encoding="utf-8"))
    bad = copy.deepcopy(meanings)
    del bad["青"]
    with pytest.raises(ContentError, match="no keyword"):
        kc.validate(data, bad)
    bad = copy.deepcopy(meanings)
    bad["日"]["fr"] = "soleil — jour"
    with pytest.raises(ContentError, match="em dash"):
        kc.validate(data, bad)
    d = copy.deepcopy(data)
    d["families"]["青"]["reading"] = "ナイ"
    with pytest.raises(ContentError, match="nobody"):
        kc.validate(d, meanings)
    d = copy.deepcopy(data)
    for m in d["families"]["青"]["members"][1:]:
        m["on"] = ["ナイ"]
    with pytest.raises(ContentError, match="read alike"):
        kc.validate(d, meanings)
    d = copy.deepcopy(data)
    d["kanji"]["晴"]["strokes"] = []
    with pytest.raises(ContentError, match="no strokes"):
        kc.validate(d, meanings)


def test_plain_and_match():
    assert service.plain("ボウ") == "ホウ" and service.plain("ジ") == "シ" and service.plain("パン") == "ハン"
    assert service.match(["ホウ"], "ホウ") == "same"
    assert service.match(["ボウ"], "ホウ") == "near"
    assert service.match(["タイ"], "ジ") == "other"
    # Only the main reading counts: 聞 is ブン, even if KANJIDIC2 also lists モン.
    assert service.match(["ブン", "モン"], "モン") == "other"
    assert service.match([], "モン") == "other"


def test_hand_written_keywords_replace_the_kanjidic_meanings():
    c = kc.load()
    assert (c.kanji["晴"]["meaning_fr"], c.kanji["晴"]["meaning_en"]) == ("beau temps", "clear sky")
    assert c.kanji["話"]["meaning_en"] == "talk"
    # In the families too, for a kanji outside Akane's words.
    members = {m["c"]: m for f in c.families.values() for m in f["members"]}
    assert members["頂"]["meaning_fr"] == "sommet"
    raw = json.loads(kc.DATA_FILE.read_text(encoding="utf-8"))
    assert raw["kanji"]["晴"]["meaning_fr"] == "éclaircir"  # kanji.json keeps KANJIDIC2 as built


def test_bad_keywords_are_refused():
    data = json.loads(kc.DATA_FILE.read_text(encoding="utf-8"))
    meanings = json.loads(kc.MEANINGS_FILE.read_text(encoding="utf-8"))
    with pytest.raises(ContentError, match="em dash"):
        kc.validate(copy.deepcopy(data), meanings, {"晴": {"fr": "beau — temps", "en": "clear sky"}})
    with pytest.raises(ContentError, match="French and English"):
        kc.validate(copy.deepcopy(data), meanings, {"晴": {"fr": "beau temps"}})
    with pytest.raises(ContentError, match="neither"):
        kc.validate(copy.deepcopy(data), meanings, {"鬱": {"fr": "x", "en": "x"}})


def test_every_keyword_is_short_and_has_no_em_dash():
    keywords = json.loads(kc.KEYWORDS_FILE.read_text(encoding="utf-8"))
    for c, kw in keywords.items():
        for value in (kw["fr"], kw["en"]):
            assert len(value) <= 24 and "—" not in value, (c, value)


# ---------------------------------------------------------------- API

def test_kanji_page_in_french(client, as_user, db):
    as_user()
    items = add_words(db, client)
    card(db, user(db), items["hare"], solid=True)
    card(db, user(db), items["matsu"])
    r = client.get("/api/kanji/晴")
    assert r.status_code == 200
    body = r.json()
    assert body["char"] == "晴" and body["on"] == ["セイ"] and len(body["strokes"]) == 12
    assert body["meaning"] == "beau temps"
    assert [(c["char"], c["phonetic"], c["page"]) for c in body["components"]] == [("日", False, "日"), ("青", True, "青")]
    parts = client.get("/api/kanji/海").json()["components"]
    assert parts[0]["char"] == "氵" and parts[0]["original"] == "水" and parts[0]["page"] == "水"
    assert body["components"][1]["meaning"] == "bleu"
    assert body["words"] == [{"slug": "hare", "jp": "晴れ", "reading": "はれ", "meaning": "beau temps", "status": "solid"}]
    fam = body["families"][0]
    assert fam["phonetic"] == "青" and fam["role"] == "member" and fam["reading"] == "セイ"
    assert fam["same"] == 6 and fam["total"] == 7  # 情 reads ジョウ first
    members = {m["char"]: m for m in fam["members"]}
    assert members["情"]["match"] == "other"
    assert members["晴"]["met"] and members["晴"]["in_akane"] and not members["清"]["in_akane"]
    assert body["met"] is True and body["guess"] is None


def test_family_counts_honestly_and_in_english(client, as_user, db):
    as_user()
    add_words(db)
    body = client.get("/api/kanji/待", headers={"Accept-Language": "en"}).json()
    assert body["meaning"] == "wait"
    assert body["words"][0]["meaning"] == "to wait" and body["words"][0]["status"] is None
    fam = body["families"][0]
    assert fam["phonetic"] == "寺" and fam["reading"] == "ジ" and fam["phonetic_meaning"] == "temple"
    assert fam["same"] < fam["total"]
    assert {m["char"]: m["match"] for m in fam["members"]}["待"] == "other"
    # 寺 heads the family it gives its sound to.
    head = client.get("/api/kanji/寺").json()["families"]
    assert ("寺", "head") in [(f["phonetic"], f["role"]) for f in head]


def test_near_readings_are_counted_apart(client, as_user):
    as_user()
    fam = client.get("/api/kanji/房").json()["families"]
    head = next(f for f in fam if f["phonetic"] == "方")
    assert head["role"] == "member" and head["reading"] == "ボウ" and head["near"] >= 3 and head["near_readings"] == ["ホウ"]
    assert head["same"] + head["near"] <= head["total"]


def test_kon_asks_the_reading_of_a_new_kanji_of_a_known_family(client, as_user, db):
    as_user()
    items = add_words(db, client)
    card(db, user(db), items["hare"])
    body = client.get("/api/kanji/静").json()
    assert body["met"] is False
    guess = body["guess"]
    assert guess["family"] == "青" and guess["known"] == ["晴"]
    assert "セイ" in guess["choices"] and len(guess["choices"]) == 4 and len(set(guess["choices"])) == 4
    assert body == client.get("/api/kanji/静").json()  # the same choices every time
    # Once a word of it is in the reviews, the kanji is no longer new.
    card(db, user(db), items["shizuka"])
    assert client.get("/api/kanji/静").json()["guess"] is None


def test_no_guess_when_the_family_is_unknown_or_the_switch_is_off(client, as_user, db):
    as_user()
    items = add_words(db, client)
    assert client.get("/api/kanji/静").json()["guess"] is None
    card(db, user(db), items["hare"])
    r = client.patch("/api/me/settings", json={"flags": {"kanji": False}})
    assert r.status_code == 200 and r.json()["flags"]["kanji"] is False
    assert client.get("/api/kanji/静").json()["guess"] is None


def test_list_marks_the_kanji_met(client, as_user, db):
    as_user()
    items = add_words(db, client)
    card(db, user(db), items["jikan"], solid=True)
    card(db, user(db), items["matsu"])
    body = client.get("/api/kanji").json()["kanji"]
    assert len(body) == len(kc.content().kanji)
    by = {k["char"]: k for k in body}
    assert by["時"] == {"char": "時", "meaning": "heure, temps", "strokes": 10, "met": True, "solid": True}
    assert by["間"]["solid"] and by["待"]["met"] and not by["待"]["solid"] and not by["晴"]["met"]


def test_unknown_kanji_is_404_and_login_is_required(client, as_user):
    assert client.get("/api/kanji/晴").status_code == 401
    as_user()
    r = client.get("/api/kanji/鬱")
    assert r.status_code == 404 and "detail" in r.json()
    assert client.get("/api/kanji/abc").status_code == 404


def test_kanji_events_are_accepted(client, as_user):
    as_user()
    r = client.post("/api/events", json={"events": [
        {"name": "kanji_open", "feature": "kanji", "props": {"from": "review"}},
        {"name": "kanji_trace", "feature": "kanji", "props": {"strokes": 12, "hints": 1}},
        {"name": "kanji_guess", "feature": "kanji", "props": {"ok": True}},
    ]})
    assert r.status_code == 204
