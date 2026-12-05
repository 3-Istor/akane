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
