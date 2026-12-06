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
