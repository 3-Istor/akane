import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import akane_voice as av  # noqa: E402

STORY = {"slug": "s1", "title_jp": "t", "segments": [
    {"t": "今日"}, {"t": "は"}, {"t": "雨"}, {"t": "です"}, {"t": "。"},
    {"t": "\n"},
    {"t": "行きます"}, {"t": "か"}, {"t": "？"}, {"t": "はい"}, {"t": "。"},
    {"t": "でも。いや"}, {"t": "\n"}, {"t": "\n"},
]}


class FakeEngine:
    def __init__(self):
        self.calls = []

    def __call__(self, method, url, params=None, body=None, headers=None, timeout=300):
        path = url.split("127.0.0.1:1")[-1] if "127.0.0.1" in url else url
        self.calls.append((method, url, params, body))
        if url.endswith("/audio_query"):
            return json.dumps({"speedScale": 1.0, "postPhonemeLength": 0.1, "t": params["text"]}).encode()
        if url.endswith("/synthesis"):
            return b"RIFFfakewav" + (json.loads(body)["t"].encode())
        if url.endswith("/version"):
            return b'"0.99.0"'
        if url.endswith("/speakers"):
            return json.dumps([{"name": "Zundamon", "styles": [{"name": "normal", "id": 3}]}]).encode()
        raise AssertionError(url)


def test_split_story_ranges():
    s = av.split_story(STORY["segments"])
    assert [x["text"] for x in s] == ["今日は雨です。", "行きますか？", "はい。", "でも。", "いや"]
    assert (s[0]["seg_start"], s[0]["seg_end"]) == (0, 4)
    assert (s[1]["seg_start"], s[1]["seg_end"]) == (6, 8)
    assert (s[2]["seg_start"], s[2]["seg_end"]) == (9, 10)
    assert (s[3]["seg_start"], s[3]["seg_end"]) == (11, 11)
    assert (s[4]["seg_start"], s[4]["seg_end"]) == (11, 11)


def test_split_drops_empty():
    assert av.split_story([{"t": "\n"}, {"t": " "}, {"t": "\n"}]) == []


def test_hash_changes():
    h = av.item_hash("a", 1, 0.95)
    assert h == av.item_hash("a", 1, 0.95)
    assert h != av.item_hash("a", 2, 0.95)
    assert h != av.item_hash("a", 1, 1.0)
    assert h != av.item_hash("b", 1, 0.95)


def test_query_tweak_applied(monkeypatch):
    fake = FakeEngine()
    monkeypatch.setattr(av, "http", fake)
    av.synthesize_wav("http://x", 3, "かさ", 0.95, 0.4)
    synth = [c for c in fake.calls if c[1].endswith("/synthesis")][0]
    q = json.loads(synth[3])
    assert q["speedScale"] == 0.95 and q["postPhonemeLength"] == 0.4
    assert synth[2] == {"speaker": 3}


def test_manifest_atomic_roundtrip(tmp_path):
    p = tmp_path / "manifest.json"
    av.write_manifest(p, {"files": {"a": {"x": "日本"}}})
    assert av.load_manifest(p)["files"]["a"]["x"] == "日本"
    assert not list(tmp_path.glob("*.tmp"))


def make_content(tmp_path):
    c = tmp_path / "content"
    (c / "words").mkdir(parents=True, exist_ok=True)
    (c / "stories").mkdir(exist_ok=True)
    (c / "words" / "a.json").write_text(json.dumps([
        {"slug": "taberu", "jp": "食べる", "reading": "たべる", "example_jp": "パンを食べます。"},
        {"slug": "kasa", "jp": "傘", "reading": "かさ"},
    ]), encoding="utf-8")
    (c / "stories" / "1.json").write_text(json.dumps(STORY), encoding="utf-8")
    return c


def run_build(tmp_path, *extra):
    return av.main(["build", "--engine", "http://x", "--style", "3", "--out", str(tmp_path / "out"),
                    "--content", str(make_content(tmp_path)), "--workers", "1", *extra])


def test_build_and_resume(tmp_path, monkeypatch):
    fake = FakeEngine()
    monkeypatch.setattr(av, "http", fake)
    monkeypatch.setattr(av.shutil, "which", lambda n: None)  # keep wav
    assert run_build(tmp_path) == 0
    m = av.load_manifest(tmp_path / "out" / "manifest.json")
    assert m["style_id"] == 3 and m["engine_version"] == "0.99.0"
    assert m["speaker_name"] == "Zundamon (normal)" and m["speed"] == 0.95
    assert len(m["files"]) == 2 + 1 + 5
    e = m["files"]["stories/s1/02"]
    assert e["text"] == "行きますか？" and (e["seg_start"], e["seg_end"]) == (6, 8)
    assert (tmp_path / "out" / "words" / "kasa.wav").is_file()
    n = len([c for c in fake.calls if c[1].endswith("/synthesis")])
    assert n == 8
    # second run: nothing regenerated
    assert run_build(tmp_path) == 0
    assert len([c for c in fake.calls if c[1].endswith("/synthesis")]) == n
    # changed speed: everything regenerated
    assert run_build(tmp_path, "--speed", "1.0", "--only", "words") == 0
    assert len([c for c in fake.calls if c[1].endswith("/synthesis")]) == n + 2


def test_failure_exit_code(tmp_path, monkeypatch):
    fake = FakeEngine()

    def flaky(method, url, params=None, **kw):
        if params and params.get("text") == "かさ":
            raise RuntimeError("boom")
        return fake(method, url, params=params, **kw)

    monkeypatch.setattr(av, "http", flaky)
    monkeypatch.setattr(av.shutil, "which", lambda n: None)
    assert run_build(tmp_path, "--only", "words") == 1
    m = av.load_manifest(tmp_path / "out" / "manifest.json")
    assert list(m["files"]) == ["words/taberu"]


def test_jlpt_listening_scripts_become_one_file_each(tmp_path):
    c = make_content(tmp_path)
    (c / "jlpt" / "listening").mkdir(parents=True)
    (c / "jlpt" / "listening" / "l.json").write_text(json.dumps([
        {"id": "n5-li-01", "level": "N5", "type": "key_points", "script": ["もしもし。", "たなかです。"]},
    ], ensure_ascii=False), encoding="utf-8")
    jobs = av.collect_jobs(c, "jlpt")
    assert [(j["key"], j["text"]) for j in jobs] == [("jlpt/n5-li-01", "もしもし。たなかです。")]
    assert jobs[0]["extra"] == {"level": "N5", "type": "key_points"}
    assert "jlpt/n5-li-01" in {j["key"] for j in av.collect_jobs(c, None)}


def test_repository_jlpt_scripts_are_collected():
    jobs = av.collect_jobs(av.DEFAULT_CONTENT, "jlpt")
    assert len(jobs) >= 10
    assert all(j["rel"].startswith("jlpt/") and j["text"] for j in jobs)


def test_pause_scale_only_on_engines_that_have_it():
    assert av.tweak_query({"speedScale": 1.0}, 0.72, 0.3, 1.4) == {"speedScale": 0.72, "postPhonemeLength": 0.3}
    q = av.tweak_query({"speedScale": 1.0, "pauseLengthScale": 1.0}, 0.72, None, 1.4)
    assert q["pauseLengthScale"] == 1.4
    assert av.item_hash("a", 1, 0.72, 0.3) != av.item_hash("a", 1, 0.72, 0.3, 1.4)


def test_slow_build_writes_words_and_stories_into_slow_with_an_index(tmp_path, monkeypatch):
    fake = FakeEngine()
    monkeypatch.setattr(av, "http", fake)

    def fake_encode(wav, dest_noext):  # as with ffmpeg: .m4a files
        dest = dest_noext.with_suffix(".m4a")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(wav)
        return dest

    monkeypatch.setattr(av, "encode_audio", fake_encode)
    out = tmp_path / "out"
    av.write_manifest(out / "manifest.json", {"speed": 0.9, "files": {}})  # the normal files, said at 0.9
    assert run_build(tmp_path, "--slow") == 0
    slow = out / "slow"
    m = av.load_manifest(slow / "manifest.json")
    assert m["slow"] is True and m["speed"] == av.SLOW_SPEED and m["pause"] == av.SLOW_PAUSE
    # Words and story sentences only: no examples, no JLPT.
    assert sorted(m["files"]) == ["stories/s1/01", "stories/s1/02", "stories/s1/03", "stories/s1/04", "stories/s1/05",
                                  "words/kasa", "words/taberu"]
    assert (slow / "words" / "kasa.m4a").is_file() and (slow / "stories" / "s1" / "02.m4a").is_file()
    synth = [json.loads(c[3]) for c in fake.calls if c[1].endswith("/synthesis")]
    assert {q["speedScale"] for q in synth} == {av.SLOW_SPEED}
    assert {q["postPhonemeLength"] for q in synth} == {av.SLOW_PAUSE}
    index = json.loads((slow / "index.json").read_text(encoding="utf-8"))
    assert index == {"ratio": round(av.SLOW_SPEED / 0.9, 3), "words": ["kasa", "taberu"],
                     "stories": {"s1": ["01", "02", "03", "04", "05"]}}
    # The normal manifest is left alone.
    assert av.load_manifest(out / "manifest.json") == {"speed": 0.9, "files": {}}


def test_slow_build_keeps_an_explicit_speed_and_refuses_other_kinds(tmp_path, monkeypatch):
    fake = FakeEngine()
    monkeypatch.setattr(av, "http", fake)
    monkeypatch.setattr(av.shutil, "which", lambda n: None)
    assert run_build(tmp_path, "--slow", "--only", "words", "--speed", "0.8") == 0
    m = av.load_manifest(tmp_path / "out" / "slow" / "manifest.json")
    assert m["speed"] == 0.8 and sorted(m["files"]) == ["words/kasa", "words/taberu"]
    # .wav files without ffmpeg: the app only plays .m4a, so the index lists none.
    index = json.loads((tmp_path / "out" / "slow" / "index.json").read_text(encoding="utf-8"))
    assert index["words"] == [] and index["ratio"] == round(0.8 / av.DEFAULT_SPEED, 3)
    assert run_build(tmp_path, "--slow", "--only", "examples") == 1
