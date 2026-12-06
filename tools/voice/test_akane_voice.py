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


# ------------------------------------------------------------- readings

def test_apply_readings_longest_first_and_left_to_right():
    ov = av.load_readings(None) + [{"text": "降りません", "say": "おりません"},
                                    {"text": "雪はあまり降りません", "say": "ゆきはあまりふりません"}]
    ov.sort(key=lambda o: -len(o["text"]))
    assert av.apply_readings("東京では、雪はあまり降りません。", ov) == (
        "東京では、ゆきはあまりふりません。", ["雪はあまり降りません"])
    assert av.apply_readings("次の駅で降ります。", ov) == ("次の駅で降ります。", [])
    assert av.apply_readings("源さんと源さん", [{"text": "源さん", "say": "げんさん"}]) == (
        "げんさんとげんさん", ["源さん", "源さん"])


def test_load_readings_refuses_bad_entries(tmp_path):
    p = tmp_path / "r.json"
    for bad in ([{"text": "a"}], [{"text": "a", "say": "a"}], [{"text": "a", "say": "b"}, {"text": "a", "say": "c"}]):
        p.write_text(json.dumps({"overrides": bad}), encoding="utf-8")
        try:
            av.load_readings(p)
        except RuntimeError:
            continue
        raise AssertionError(bad)
    assert av.load_readings(tmp_path / "missing.json") == []


def test_repository_readings_fix_the_reported_traps_and_leave_the_rest():
    ov = av.load_readings(av.DEFAULT_READINGS)
    jobs = {j["key"]: j for j in av.collect_jobs(av.DEFAULT_CONTENT, None, ov)}
    assert "ふりません" in jobs["stories/neige-a-tokyo/04"]["spoken"]
    assert "あめがふりました" in jobs["stories/le-parapluie-oublie/06"]["spoken"]
    assert jobs["stories/soir-de-curry/08"]["spoken"] == "「からい！」"
    assert "たなばた" in jobs["stories/les-voeux-de-tanabata/01"]["spoken"]
    assert "ちいさいかみ" in jobs["stories/les-voeux-de-tanabata/03"]["spoken"]
    assert "とお" in jobs["stories/liste-de-courses-au-marche/15"]["spoken"]
    assert "10分" in jobs["jlpt/n5-li-05"]["spoken"]
    assert "にほんちゃ" in jobs["examples/nihoncha"]["spoken"]
    assert not any("源" in j["spoken"] for j in jobs.values())
    # Correct readings stay untouched: 降りる (get off), 七夕の話, 三十分後, words (always sent as kana).
    for key in ("examples/oriru", "stories/le-parapluie-oublie/04", "stories/shinkansen-vers-le-fuji/13",
                "examples/sanpun", "examples/go"):
        assert jobs[key]["spoken"] == jobs[key]["text"], key
    assert "七夕の話" in jobs["stories/les-voeux-de-tanabata/07"]["spoken"]
    assert all(j["spoken"] == j["text"] for k, j in jobs.items() if k.startswith("words/"))
    # Every override is used: a typo or a content change shows here.
    used = {t for j in jobs.values() for t in j["overrides"]}
    assert used == {o["text"] for o in ov}


def test_hash_of_untouched_files_is_unchanged_so_a_rerun_only_redoes_overridden_ones(tmp_path, monkeypatch, capsys):
    fake = FakeEngine()
    monkeypatch.setattr(av, "http", fake)
    monkeypatch.setattr(av.shutil, "which", lambda n: None)
    readings = tmp_path / "r.json"
    readings.write_text(json.dumps({"overrides": []}), encoding="utf-8")
    assert run_build(tmp_path, "--readings", str(readings)) == 0
    n = len([c for c in fake.calls if c[1].endswith("/synthesis")])
    readings.write_text(json.dumps({"overrides": [{"text": "雨", "say": "あめ"}]}), encoding="utf-8")
    # The dry run names exactly the overridden file, without the engine.
    calls = len(fake.calls)
    capsys.readouterr()
    assert run_build(tmp_path, "--readings", str(readings), "--dry-run") == 0
    assert len(fake.calls) == calls
    assert capsys.readouterr().out.splitlines() == ["stories/s1/01\t今日はあめです。"]
    assert run_build(tmp_path, "--readings", str(readings)) == 0
    synth = [c for c in fake.calls if c[1].endswith("/synthesis")]
    assert len(synth) == n + 1
    m = av.load_manifest(tmp_path / "out" / "manifest.json")
    e = m["files"]["stories/s1/01"]
    assert e["text"] == "今日は雨です。" and e["spoken"] == "今日はあめです。"
    assert "spoken" not in m["files"]["stories/s1/02"]
    queried = [c[2]["text"] for c in fake.calls if c[1].endswith("/audio_query")]
    assert queried[-1] == "今日はあめです。"
    assert run_build(tmp_path, "--readings", str(readings)) == 0
    assert len([c for c in fake.calls if c[1].endswith("/synthesis")]) == n + 1


def test_repository_audio_needs_only_the_overridden_files():
    """Against the audio in the repo: what a rerun would regenerate is exactly what readings.json changes."""
    audio = av.DEFAULT_CONTENT.parents[1] / "frontend" / "public" / "audio"
    ov = av.load_readings(av.DEFAULT_READINGS)
    # Le chemin des kana: its sounds count once they were made on the workstation (tools/voice/prompt-kana.md).
    main_kinds = ["words", "examples", "stories", "jlpt"] + (["kana"] if (audio / "kana" / "index.json").exists() else [])
    for out, speed, pause, scale, kinds in ((audio, av.DEFAULT_SPEED, None, None, main_kinds),
                                           (audio / av.SLOW_DIR, av.SLOW_SPEED, av.SLOW_PAUSE, av.SLOW_PAUSE_SCALE,
                                            ["words", "stories"])):
        files = av.load_manifest(out / "manifest.json").get("files", {})
        if not files:
            continue
        jobs = [j for k in kinds for j in av.collect_jobs(av.DEFAULT_CONTENT, k, ov)]
        stale = {j["key"] for j in jobs if files.get(j["key"], {}).get("sha256")
                 != av.item_hash(j["spoken"], 2, speed, pause, scale)}
        overridden = {j["key"] for j in jobs if j["overrides"]
                      and files.get(j["key"], {}).get("spoken") != j["spoken"]}
        assert stale == overridden


def test_readings_command_lists_the_files_of_each_override(tmp_path, capsys):
    assert av.main(["readings"]) == 0
    out = capsys.readouterr().out
    assert "源さん -> げんさん  (15 normal, 15 slow)" in out and "  jlpt/n5-li-05" in out
    r = tmp_path / "r.json"
    r.write_text(json.dumps({"overrides": [{"text": "存在しない", "say": "そんざいしない"}]}), encoding="utf-8")
    assert av.main(["readings", "--readings", str(r)]) == 1


def test_a_correction_scoped_to_the_world_never_touches_the_lessons(tmp_path):
    p = tmp_path / "r.json"
    p.write_text(json.dumps({"overrides": [{"text": "雨", "say": "あめ"},
                                           {"text": "むかしはね", "say": "むかしわね", "scope": "monde"}]}),
                 encoding="utf-8")
    assert [o["text"] for o in av.load_readings(p)] == ["雨"]
    assert sorted(o["text"] for o in av.load_readings(p, world=True)) == ["むかしはね", "雨"]
    p.write_text(json.dumps({"overrides": [{"text": "雨", "say": "あめ", "scope": "lune"}]}), encoding="utf-8")
    try:
        av.load_readings(p)
    except RuntimeError:
        return
    raise AssertionError("an unknown scope must be refused")


def test_repository_kana_become_one_file_per_sound():
    jobs = av.collect_jobs(av.DEFAULT_CONTENT, "kana")
    keys = [j["key"] for j in jobs]
    assert len(keys) == len(set(keys)) and "kana/a" in keys and "kana/kya" in keys and "kana/wo" in keys
    by_key = {j["key"]: j["text"] for j in jobs}
    assert by_key["kana/shi"] == "し" and by_key["kana/di"] == "ぢ"
    assert all(len(j["text"]) <= 2 for j in jobs)
    assert not any(j["key"].startswith("kana/") for j in av.collect_jobs(av.DEFAULT_CONTENT, "words"))


def test_kana_sounds_are_said_in_katakana_so_ha_and_he_are_not_read_as_particles():
    spoken = {j["key"]: j["spoken"] for j in av.collect_jobs(av.DEFAULT_CONTENT, "kana")}

    assert (spoken["kana/ha"], spoken["kana/he"], spoken["kana/kya"]) == ("ハ", "ヘ", "キャ")
