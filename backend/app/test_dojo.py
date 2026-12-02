import copy
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from app.content import dojo
from app.content.schema import ContentError, load_words
from app.models import EarTrial

NOW = datetime(2026, 12, 2, 10, 0, tzinfo=timezone.utc)  # a Wednesday; the week starts on 2026-11-30
REPO_WORDS = Path(__file__).resolve().parents[1] / "content" / "words"


@pytest.fixture(autouse=True)
def fixed_now():
    from app.main import app
    from app.services.clock import get_now

    app.dependency_overrides[get_now] = lambda: NOW
    yield


def raw():
    return json.loads(dojo.DOJO_FILE.read_text(encoding="utf-8"))


# ---------------------------------------------------------------- content

def test_repository_pairs_are_valid_and_cover_every_contrast():
    c = dojo.load()
    assert len(c.pairs) >= 60
    by = {k: sum(1 for p in c.pairs if p.contrast == k) for k in dojo.CONTRASTS}
    assert all(n >= 5 for n in by.values()), by
    assert "—" not in dojo.DOJO_FILE.read_text(encoding="utf-8")


# Tokyo accents (NHK dictionary numbers) checked by hand: a wrong number would teach the wrong melody.
TOKYO_ACCENTS = {
    "hashi-pont": 2, "hashi-baguettes": 1, "ame-pluie": 1, "ame-bonbon": 0, "kaki": 0, "kaki-huitre": 1,
    "kami-dieu": 1, "kami-papier": 2, "sake-alcool": 0, "sake-saumon": 1, "kiru-porter": 0, "kiru-couper": 1,
    "kaeru-rentrer": 1, "kaeru-changer": 0, "aki-automne": 1, "aki-libre": 0, "atsui-epais": 0,
    "atsui-brulant": 2, "ishi-pierre": 2, "ishi-volonte": 1,
}


def test_pitch_accents_are_the_tokyo_ones():
    words = {w.slug: w for w in dojo.load().words}
    assert {s: w.accent for s, w in words.items() if w.accent is not None} == TOKYO_ACCENTS


def test_no_word_above_the_level_that_was_replaced():
    jp = {w.jp for w in dojo.load().words}
    assert not jp & {"飛躍", "囚人", "華道", "一致", "担任", "あっと"}


def test_audio_slugs_name_a_word_read_the_same_way_and_never_a_pitch_word():
    words = {w.slug: w for w in load_words(REPO_WORDS)}
    c = dojo.load()
    pitch = {s for p in c.pairs if p.contrast == "pitch" for s in p.words}
    for w in c.words:
        if w.audio_slug is None:
            continue
        assert w.audio_slug in words, w.slug
        assert words[w.audio_slug].reading == w.reading, w.slug
        # The single-voice audio was made from kana alone: its accent is the engine's guess.
        assert w.slug not in pitch, w.slug


def test_morae():
    assert dojo.morae("きょう") == ["きょ", "う"]
    assert dojo.morae("がっこう") == ["が", "っ", "こ", "う"]
    assert dojo.morae("チーズ") == ["チ", "ー", "ズ"]


@pytest.mark.parametrize("change, message", [
    (lambda d: d["pairs"].append({"id": "x", "contrast": "voicing", "words": ["kin", "nope"]}), "unknown word"),
    (lambda d: d["pairs"][0].update(contrast="lisp"), "contrast"),
    (lambda d: d["words"][0].update(reading="abc"), "reading"),
    (lambda d: d["words"].append({**d["words"][0]}), "duplicate word"),
    (lambda d: d["pairs"].append({**d["pairs"][0]}), "duplicate pair"),
    (lambda d: d["words"][0].update(meaning_fr="a — b"), "em dash"),
    (lambda d: d["pairs"].append({"id": "same", "contrast": "voicing", "words": ["kin", "kin"]}), "twice"),
])
def test_bad_content_is_refused(change, message):
    d = copy.deepcopy(raw())
    change(d)
    with pytest.raises(ContentError, match=message):
        dojo.validate(d)


def test_pitch_pairs_need_accents_that_differ_alone():
    d = copy.deepcopy(raw())
    for w in d["words"]:
        if w["slug"] == "hashi-baguettes":
            w["accent"] = 0  # flat sounds like the bridge's 2 on a word said alone
    with pytest.raises(ContentError, match="sound the same"):
        dojo.validate(d)
    d = copy.deepcopy(raw())
    for w in d["words"]:
        if w["slug"] == "hashi-baguettes":
            del w["accent"]
    with pytest.raises(ContentError, match="accent on every word"):
        dojo.validate(d)


# ---------------------------------------------------------------- API

def test_catalogue_in_french_and_english(client, as_user):
    as_user()
    body = client.get("/api/dojo").json()
    assert len(body["pairs"]) >= 60 and body["contrasts"][0] == "long_vowel"
    words = {w["slug"]: w for w in body["words"]}
    assert words["biiru"]["meaning"] == "bière" and words["biiru"]["audio_slug"] == "biiru"
    assert words["hashi-pont"]["accent"] == 2
    body = client.get("/api/dojo", headers={"Accept-Language": "en"}).json()
    assert {w["slug"]: w for w in body["words"]}["biiru"]["meaning"] == "beer"


def test_round_is_judged_by_the_server_and_counted_per_contrast(client, as_user, db):
    as_user()
    trials = [
        {"pair_id": "yuki-yuuki", "kind": "pick", "voice": "metan", "target": "yuki", "answer": "yuki"},
        {"pair_id": "yuki-yuuki", "kind": "pick", "voice": "zundamon", "target": "yuuki", "answer": "yuki"},
        {"pair_id": "kin-gin", "kind": "odd", "voice": None, "target": "gin", "answer": "gin"},
    ]
    r = client.post("/api/dojo/rounds", json={"trials": trials})
    assert r.status_code == 200
    body = r.json()
    per = {c["contrast"]: c for c in body["contrasts"]}
    assert per["long_vowel"]["week"] == {"trials": 2, "correct": 1}
    assert per["voicing"]["total"] == {"trials": 1, "correct": 1}
    assert per["pitch"]["week"] == {"trials": 0, "correct": 0}
    assert body["week_start"] == "2026-11-30"
    assert body["weeks"][-1] == {"week_start": "2026-11-30", "trials": 3, "correct": 2}
    assert len(body["weeks"]) == 6
    rows = db.query(EarTrial).all()
    assert [r.contrast for r in rows] == ["long_vowel", "long_vowel", "voicing"]
    assert [r.correct for r in rows] == [True, False, True]


def test_last_week_and_older_trials(client, as_user, db):
    as_user()
    client.get("/api/dojo/progress")  # creates the user
    for days_ago, ok in [(3, True), (3, False), (20, True), (100, True)]:  # Sun 29 Nov, Thu 12 Nov, then long ago
        db.add(EarTrial(user_id=1, pair_id="kin-gin", contrast="voicing", kind="pick", target="kin",
                        answer="kin" if ok else "gin", correct=ok, created_at=NOW - timedelta(days=days_ago)))
    db.commit()
    body = client.get("/api/dojo/progress").json()
    voicing = {c["contrast"]: c for c in body["contrasts"]}["voicing"]
    assert voicing["week"] == {"trials": 0, "correct": 0}
    assert voicing["last_week"] == {"trials": 2, "correct": 1}
    assert voicing["total"] == {"trials": 4, "correct": 3}
    assert [w["trials"] for w in body["weeks"]] == [0, 0, 1, 0, 2, 0]


def test_progress_is_per_user(client, as_user, db):
    as_user("a")
    client.post("/api/dojo/rounds", json={"trials": [
        {"pair_id": "kin-gin", "kind": "pick", "target": "kin", "answer": "kin"}]})
    as_user("b")
    per = {c["contrast"]: c for c in client.get("/api/dojo/progress").json()["contrasts"]}
    assert per["voicing"]["total"]["trials"] == 0


@pytest.mark.parametrize("trial", [
    {"pair_id": "nope", "kind": "pick", "target": "kin", "answer": "kin"},
    {"pair_id": "kin-gin", "kind": "pick", "target": "yuki", "answer": "kin"},
    {"pair_id": "kin-gin", "kind": "pick", "target": "kin", "answer": "yuki"},
])
def test_round_refuses_words_outside_the_pair(client, as_user, db, trial):
    as_user()
    r = client.post("/api/dojo/rounds", json={"trials": [trial]})
    assert r.status_code == 422
    assert db.query(EarTrial).count() == 0


def test_round_size_and_kind_are_checked(client, as_user):
    as_user()
    one = {"pair_id": "kin-gin", "kind": "pick", "target": "kin", "answer": "kin"}
    assert client.post("/api/dojo/rounds", json={"trials": []}).status_code == 422
    assert client.post("/api/dojo/rounds", json={"trials": [one] * 31}).status_code == 422
    assert client.post("/api/dojo/rounds", json={"trials": [{**one, "kind": "abx"}]}).status_code == 422


def test_round_refused_when_the_switch_is_off(client, as_user, db):
    as_user()
    assert client.patch("/api/me/settings", json={"flags": {"ear_dojo": False}}).json()["flags"]["ear_dojo"] is False
    r = client.post("/api/dojo/rounds", json={"trials": [
        {"pair_id": "kin-gin", "kind": "pick", "target": "kin", "answer": "kin"}]})
    assert r.status_code == 403
    assert db.query(EarTrial).count() == 0


def test_migration_0013_adds_the_table_and_downgrades(tmp_path, monkeypatch):
    import sqlite3

    from app.test_migrations import downgrade_to, upgrade_to

    db_path = tmp_path / "app.db"
    upgrade_to(db_path, monkeypatch, "0013")
    with sqlite3.connect(db_path) as c:
        cols = [r[1] for r in c.execute("PRAGMA table_info(ear_trials)")]
        assert {"pair_id", "contrast", "kind", "voice", "target", "answer", "correct"} <= set(cols)
    downgrade_to(db_path, monkeypatch, "0009")
    with sqlite3.connect(db_path) as c:
        assert not c.execute("SELECT name FROM sqlite_master WHERE name='ear_trials'").fetchall()
