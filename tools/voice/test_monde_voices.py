"""monde_voices.py: the lines it would voice, their file keys (the same as the app's), and the index."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import monde_voices as mv  # noqa: E402


def test_every_voiced_line_has_the_key_the_app_sends():
    from app.content import monde as content

    world = content.load()
    jobs = mv.collect()
    assert len(jobs) > 60
    keys = {(j["npc"], j["key"]) for j in jobs}
    for where, line in content.all_lines(world):
        text = content.spoken(line)
        if not text:
            continue
        assert (line.who, content.audio_key(line.who, world.npcs[line.who].voice, text)) in keys, where


def test_lines_naming_the_player_are_never_voiced():
    assert mv.spoken({"seg": [{"t": "{name}"}, {"t": "さん"}]}) == ""
    assert mv.spoken({"seg": [{"t": "こっち"}, {"t": " "}, {"t": "だよ"}]}) == "こっちだよ"
    assert all("{name}" not in j["text"] for j in mv.collect())


def test_a_quest_or_an_inhabitant_alone():
    ringo = mv.collect(quest="pilote-2-ringo")
    assert ringo and all(j["where"].startswith("pilote-2-ringo/") for j in ringo)
    assert {j["npc"] for j in mv.collect(npc="rai")} == {"rai"}


def test_the_index_lists_only_the_files_there_with_their_credits(tmp_path):
    jobs = mv.collect(quest="pilote-2-ringo")
    one = next(j for j in jobs if j["npc"] == "rai")
    (tmp_path / "rai").mkdir()
    (tmp_path / "rai" / f"{one['key']}.m4a").write_bytes(b"x")
    index = mv.write_index(tmp_path, jobs)
    assert index == {"version": 1, "lines": [f"rai/{one['key']}"], "credits": ["白上虎太郎"]}
    assert json.loads((tmp_path / "index.json").read_text(encoding="utf-8")) == index


def test_build_dry_run_needs_no_engine(capsys):
    assert mv.main(["build", "--quest", "prologue", "--dry-run"]) == 0
    assert "lines" in capsys.readouterr().out


def test_listen_audio_has_the_opaque_key_the_app_sends(tmp_path):
    from app.content import monde as content

    assert mv.LISTEN_SALT == content.LISTEN_SALT
    world = content.content()
    jobs = {j["where"]: j for j in mv.listen_jobs()}
    for q in world.quests.values():
        for s in q.steps:
            if s.type == "listen":
                job = jobs[f"{q.id}/{s.id}"]
                assert job["key"] == content.listen_key(q.id, s.id, s.word)
                assert s.word not in job["key"]
    words = tmp_path / "words"
    words.mkdir()
    for j in jobs.values():
        (words / f"{j['word']}.m4a").write_bytes(b"m4a")
    assert mv.copy_listen(tmp_path / "out", words) == len(jobs)
    assert all((tmp_path / "out" / "ecoute" / f"{j['key']}.m4a").read_bytes() == b"m4a" for j in jobs.values())


# ------------------------------------------------------------- readings.json in the world

def test_readings_fix_the_said_text_never_the_line_nor_its_key():
    ov = mv.av.load_readings(mv.av.DEFAULT_READINGS, world=True)
    jobs = {(j["npc"], j["key"]): j for j in mv.collect(overrides=ov)}
    plain = {(j["npc"], j["key"]): j for j in mv.collect()}
    assert jobs.keys() == plain.keys()  # the key is the hash of the line as shown: the app's
    lecon = next(j for j in jobs.values() if j["text"] == "むかしはね、みどりも「あお」だったのよ。")
    assert lecon["said"] == "むかしわね、みどりも「あお」だったのよ。"
    assert lecon["overrides"] == ["むかしはね"]
    changed = {k for k, j in jobs.items() if j["said"] != j["text"]}
    assert changed  # Obaachan's lesson at least; any speaker may have some
    for k, j in jobs.items():
        # The line shown and its key are the uncorrected ones; only the text said changes, and only by a correction.
        assert (j["text"], j["key"]) == (plain[k]["text"], plain[k]["key"])
        assert j["key"] == mv.audio_key(j["voice"], j["text"])
        assert plain[k]["said"] == plain[k]["text"] and plain[k]["overrides"] == []
        assert (j["said"] != j["text"]) == bool(j["overrides"]) == (k in changed)
    # The lessons' audio never sees a correction scoped to the world.
    assert "むかしはね" not in {o["text"] for o in mv.av.load_readings(mv.av.DEFAULT_READINGS)}


def test_a_rerun_regenerates_only_the_lines_whose_said_text_changed(tmp_path):
    jobs = mv.collect(overrides=[{"text": "むかしはね", "say": "むかしわね"}])
    for j in jobs:  # every file made before the correction, said as shown
        (tmp_path / j["npc"]).mkdir(exist_ok=True)
        (tmp_path / j["npc"] / f"{j['key']}.m4a").write_bytes(b"x")
    todo = mv.to_make(tmp_path, jobs, {})
    assert sorted(j["said"] for j in todo) == sorted(["むかしわね、みどりも「あお」だったのよ。", "むかしわね…", "むかしわね…このやかんにははなしがあるのよ。"])
    manifest = {f"{j['npc']}/{j['key']}": j["said"] for j in todo}
    assert mv.to_make(tmp_path, jobs, manifest) == []
    # The correction taken away: the same three are said as shown again.
    assert {j["key"] for j in mv.to_make(tmp_path, mv.collect(), manifest)} == {j["key"] for j in todo}
    # A missing file is always made.
    (tmp_path / jobs[0]["npc"] / f"{jobs[0]['key']}.m4a").unlink()
    assert jobs[0] in mv.to_make(tmp_path, jobs, manifest)


def test_build_says_the_corrected_text_and_keeps_it_in_the_manifest(tmp_path, monkeypatch, capsys):
    said = []
    monkeypatch.setattr(mv, "OUT", tmp_path)
    monkeypatch.setattr(mv.av, "list_speakers", lambda engine: [])
    monkeypatch.setattr(mv, "style_id", lambda speakers, voice: 1)
    monkeypatch.setattr(mv, "synthesize", lambda engine, style, text, voice: said.append(text) or b"wav")
    monkeypatch.setattr(mv, "copy_listen", lambda: 0)

    def encode(wav, stem):
        stem.parent.mkdir(parents=True, exist_ok=True)
        stem.with_suffix(".m4a").write_bytes(wav)

    monkeypatch.setattr(mv.av, "encode_audio", encode)
    readings = tmp_path / "r.json"
    readings.write_text(json.dumps({"overrides": [{"text": "むかしはね", "say": "むかしわね", "scope": "monde"}]}),
                        encoding="utf-8")
    assert mv.main(["build", "--npc", "obaachan", "--readings", str(readings)]) == 0
    assert "むかしわね…" in said and "むかしはね…" not in said
    manifest = mv.read_manifest(tmp_path)
    assert sorted(manifest.values()) == sorted(["むかしわね、みどりも「あお」だったのよ。", "むかしわね…", "むかしわね…このやかんにははなしがあるのよ。"])
    said.clear()
    assert mv.main(["build", "--npc", "obaachan", "--readings", str(readings)]) == 0
    assert said == []  # nothing new
    assert mv.main(["build", "--npc", "obaachan", "--readings", ""]) == 0
    assert sorted(said) == sorted(["むかしはね、みどりも「あお」だったのよ。", "むかしはね…", "むかしはね…このやかんにははなしがあるのよ。"])
    assert mv.read_manifest(tmp_path) == {}
    assert not (tmp_path / mv.MANIFEST).exists()
    # An entry of a line the content no longer has is dropped at the next build.
    mv.write_manifest(tmp_path, {"obaachan/000000000000": "むかしわね"})
    assert mv.main(["build", "--npc", "obaachan", "--readings", ""]) == 0
    assert not (tmp_path / mv.MANIFEST).exists()


def test_particles_in_kana_only_lines_are_flagged_unless_corrected():
    def job(text, seg, said=None):
        return {"npc": "kon", "key": "k", "where": "q/s", "text": text, "said": said or text, "seg": seg}

    assert mv.particle_warnings([job("ぼくはコン。", ["ぼくは", " ", "コン", "。"])])
    assert mv.particle_warnings([job("むらへいこう！", ["むら", "へ", " ", "いこう", "！"])])
    assert not mv.particle_warnings([job("むかしはね…", ["むかしは", " ", "ね", "…"], "むかしわね…")])
    assert not mv.particle_warnings([job("こんにちは！", ["こんにちは", "！"])])
    assert not mv.particle_warnings([job("駅はどこ？", ["駅は", " ", "どこ", "？"])])  # kanji: the engine parses it
    assert not mv.particle_warnings([job("はな", ["はな"])])


def test_lines_warns_about_particles_without_failing(capsys):
    assert mv.main(["lines", "--npc", "kon"]) == 0
    err = capsys.readouterr().err
    assert "warning:" in err and "ぼくはコン。" in err
    assert "むかしは" not in err


def test_every_episode_line_has_the_key_the_app_sends():
    from app.content import episodes, monde as content

    world = content.content()
    keys = {(j["npc"], j["key"]) for j in mv.collect()}
    lines = [line for ep in episodes.content().episodes.values() for line in ep.lines()]
    assert len(lines) > 40
    for line in lines:
        text = content.spoken(line)
        if not text or content.is_punct(text):
            assert all(j["text"] != text for j in mv.collect()), text  # punctuation alone is never voiced
            continue
        assert (line.who, content.audio_key(line.who, world.npcs[line.who].voice, text)) in keys, text


def test_one_episode_alone(capsys):
    jobs = mv.collect(episode="hiver-1")
    assert jobs and all(j["where"].startswith("hiver-1/") for j in jobs)
    assert {j["npc"] for j in jobs} == {"kon", "rai"}
    assert not any(j["where"].startswith("hiver-1/") for j in mv.collect(quest="prologue"))
    assert mv.main(["build", "--episode", "hiver-2", "--dry-run"]) == 0
    assert "lines" in capsys.readouterr().out
