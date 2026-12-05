import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import akane_voice as av  # noqa: E402
import dojo_voices as dv  # noqa: E402

SPEAKERS = [
    {"name": "四国めたん", "styles": [{"name": "ノーマル", "id": 2}, {"name": "あまあま", "id": 0}]},
    {"name": "ずんだもん", "styles": [{"name": "ノーマル", "id": 3}]},
    {"name": "白上虎太郎", "styles": [{"name": "ふつう", "id": 12}]},
]


class FakeEngine:
    def __init__(self):
        self.calls = []

    def __call__(self, method, url, params=None, body=None, headers=None, timeout=300):
        self.calls.append((method, url, params, body))
        if url.endswith("/audio_query"):
            return json.dumps({"speedScale": 1.0, "accent_phrases": "engine", "t": params["text"]}).encode()
        if url.endswith("/accent_phrases"):
            return json.dumps([{"marked": params["text"], "kana": params["is_kana"]}]).encode()
        if url.endswith("/synthesis"):
            return b"RIFF" + body
        if url.endswith("/version"):
            return b'"0.26.2"'
        if url.endswith("/speakers"):
            return json.dumps(SPEAKERS).encode()
        raise AssertionError(url)


PAIRS = {"contrasts": [], "pairs": [], "words": [
    {"slug": "yuki", "reading": "ゆき"},
    {"slug": "hashi-pont", "reading": "はし", "accent": 2},
    {"slug": "kyou", "reading": "きょう"},
]}


def test_accent_kana():
    assert av.accent_kana("はし", 1) == "ハ'シ"
    assert av.accent_kana("はし", 2) == "ハシ'"
    assert av.accent_kana("あめ", 0) == "アメ'"
    assert av.accent_kana("きょうと", 1) == "キョ'ウト"
    assert av.accent_kana("あつい", 2) == "アツ'イ"
    try:
        av.accent_kana("はし", 3)
    except ValueError:
        pass
    else:
        raise AssertionError("accent past the end accepted")


def test_synthesis_with_accent_replaces_the_engines_accent_phrases(monkeypatch):
    fake = FakeEngine()
    monkeypatch.setattr(av, "http", fake)
    wav = av.synthesize_wav("http://x", 2, "はし", 0.95, None, accent=1)
    q = json.loads(wav[4:])
    assert q["accent_phrases"] == [{"marked": "ハ'シ", "kana": "true"}]
    assert q["speedScale"] == 0.95
    # without accent the engine's guess stays and /accent_phrases is not called
    fake.calls.clear()
    q = json.loads(av.synthesize_wav("http://x", 2, "ゆき", None, None)[4:])
    assert q["accent_phrases"] == "engine"
    assert not [c for c in fake.calls if c[1].endswith("/accent_phrases")]


def test_resolve_styles_by_name():
    assert dv.resolve_styles(SPEAKERS, dv.VOICES) == {"metan": 2, "zundamon": 3, "kotarou": 12}


def test_voices_are_credited_and_four_to_six():
    assert 4 <= len(dv.VOICES) <= 6
    for v in dv.VOICES:
        assert v["credit"] == f"VOICEVOX:{v['speaker']}"
        assert v["terms"].startswith("https://") and v["page"].startswith("https://")
    assert len({v["id"] for v in dv.VOICES}) == len(dv.VOICES)


def test_terms_are_the_policy_urls_of_voicevox():
    # From voicevox_resource character_info/*/policy.md (checked 2026-12-02).
    expected = {
        "四国めたん": "https://zunko.jp/con_ongen_kiyaku.html",
        "ずんだもん": "https://zunko.jp/con_ongen_kiyaku.html",
        "春日部つむぎ": "https://tsumugi-official.studio.site/rule",
        "玄野武宏": "https://www.virvoxproject.com/voicevoxの利用規約",
        "白上虎太郎": "https://www.virvoxproject.com/voicevoxの利用規約",
        "雀松朱司": "https://www.virvoxproject.com/voicevoxの利用規約",
    }
    assert {v["speaker"]: v["terms"] for v in dv.VOICES} == expected
    # 青山龍星 needs prior approval when a company is involved: not used.
    assert all(v["speaker"] != "青山龍星" for v in dv.VOICES)


def run(tmp_path, *extra):
    pairs = tmp_path / "pairs.json"
    pairs.write_text(json.dumps(PAIRS, ensure_ascii=False), encoding="utf-8")
    return dv.main(["build", "--engine", "http://x", "--out", str(tmp_path / "dojo"), "--pairs", str(pairs),
                    "--workers", "1", *extra])


def synth_count(fake):
    return len([c for c in fake.calls if c[1].endswith("/synthesis")])


def test_build_index_credits_and_resume(tmp_path, monkeypatch):
    fake = FakeEngine()
    monkeypatch.setattr(av, "http", fake)
    monkeypatch.setattr(av.shutil, "which", lambda n: None)  # keep wav
    assert run(tmp_path) == 0  # 3 of the 6 voices are on this engine
    out = tmp_path / "dojo"
    assert synth_count(fake) == 9
    assert (out / "metan" / "hashi-pont.wav").is_file() and (out / "kotarou" / "kyou.wav").is_file()
    m = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert m["voices"]["zundamon"]["style_id"] == 3 and m["engine_version"] == "0.26.2"
    assert m["files"]["metan/hashi-pont"]["accent"] == 2
    index = json.loads((out / "index.json").read_text(encoding="utf-8"))
    assert index["version"] == 1
    assert [v["id"] for v in index["voices"]] == ["metan", "zundamon", "kotarou"]
    assert index["voices"][0]["credit"] == "VOICEVOX:四国めたん"
    assert index["words"]["yuki"] == ["metan", "zundamon", "kotarou"]
    credits = (out / "CREDITS.md").read_text(encoding="utf-8")
    assert "VOICEVOX:ずんだもん" in credits and "VOICEVOX:白上虎太郎" in credits
    # second run: nothing regenerated
    assert run(tmp_path) == 0
    assert synth_count(fake) == 9
    # an accent change regenerates that word only
    PAIRS["words"][1]["accent"] = 1
    try:
        assert run(tmp_path, "--voices", "metan") == 0
    finally:
        PAIRS["words"][1]["accent"] = 2
    assert synth_count(fake) == 10


def test_failures_are_counted_and_the_index_keeps_what_worked(tmp_path, monkeypatch):
    fake = FakeEngine()

    def flaky(method, url, params=None, **kw):
        if params and params.get("text") == "きょう":
            raise RuntimeError("boom")
        return fake(method, url, params=params, **kw)

    monkeypatch.setattr(av, "http", flaky)
    monkeypatch.setattr(av.shutil, "which", lambda n: None)
    assert run(tmp_path, "--voices", "metan") == 1
    index = json.loads((tmp_path / "dojo" / "index.json").read_text(encoding="utf-8"))
    assert set(index["words"]) == {"yuki", "hashi-pont"}


def test_unknown_voice_and_missing_engine_voices(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(av, "http", FakeEngine())
    assert run(tmp_path, "--voices", "nobody") == 1
    assert "unknown voices" in capsys.readouterr().err
    assert run(tmp_path, "--voices", "akashi") == 1  # not on this engine
    assert dv.main(["voices", "--engine", "http://x"]) == 1
    assert "MISSING" in capsys.readouterr().out


def test_index_command_rewrites_from_manifest(tmp_path):
    out = tmp_path / "dojo"
    out.mkdir()
    (out / "manifest.json").write_text(json.dumps({"files": {
        "akashi/kin": {"voice": "akashi", "slug": "kin"}, "metan/kin": {"voice": "metan", "slug": "kin"}}}),
        encoding="utf-8")
    assert dv.main(["index", "--out", str(out)]) == 0
    index = json.loads((out / "index.json").read_text(encoding="utf-8"))
    assert index["words"] == {"kin": ["metan", "akashi"]}


def test_repository_pairs_load():
    words = dv.load_words(dv.DEFAULT_PAIRS)
    assert len(words) >= 100 and all(w["reading"] for w in words)


def test_pitch_pairs_keep_only_voices_that_tell_them_apart():
    pairs = json.loads(dv.DEFAULT_PAIRS.read_text(encoding="utf-8"))
    pitch = {tuple(p["words"]) for p in pairs["pairs"] if p["contrast"] == "pitch"}
    ids = {v["id"] for v in dv.VOICES}
    for pair, voices in dv.PITCH_UNCLEAR.items():
        assert pair in pitch, pair
        assert set(voices) <= ids
        assert ids - set(voices), f"{pair} keeps at least one voice"
    files = {f"{v}/{slug}": {"voice": v, "slug": slug} for v in ids for slug in ("hashi-pont", "hashi-baguettes", "obasan")}
    index = dv.dojo_index({"files": files})
    assert "akashi" not in index["words"]["hashi-pont"] and "metan" in index["words"]["hashi-baguettes"]
    assert set(index["words"]["obasan"]) == ids
