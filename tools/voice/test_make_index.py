import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import make_index as mi  # noqa: E402

MANIFEST = {
    "style_id": 2,
    "files": {
        "words/ame": {"key": "words/ame", "path": "words/ame.m4a", "text": "あめ"},
        "examples/ame": {"key": "examples/ame", "path": "examples/ame.m4a", "text": "雨です。"},
        "stories/b/02": {"key": "stories/b/02", "path": "stories/b/02.m4a", "story": "b", "index": 2,
                         "seg_start": 4, "seg_end": 4},
        "stories/b/10": {"key": "stories/b/10", "path": "stories/b/10.m4a", "story": "b", "index": 10,
                         "seg_start": 5, "seg_end": 9},
        "stories/b/01": {"key": "stories/b/01", "path": "stories/b/01.m4a", "story": "b", "index": 1,
                         "seg_start": 0, "seg_end": 4},
        "stories/a/01": {"key": "stories/a/01", "path": "stories/a/01.m4a", "story": "a", "index": 1,
                         "seg_start": 0, "seg_end": 2},
    },
}


def test_story_index_orders_sentences_and_skips_words():
    assert mi.story_index(MANIFEST) == {
        "a": [[0, 2, "01"]],
        "b": [[0, 4, "01"], [4, 4, "02"], [5, 9, "10"]],
    }


def test_story_index_empty_manifest():
    assert mi.story_index({}) == {}


def test_write_index(tmp_path):
    (tmp_path / "manifest.json").write_text(json.dumps(MANIFEST), encoding="utf-8")
    assert mi.main(["--audio", str(tmp_path)]) == 0
    data = json.loads((tmp_path / "stories.json").read_text(encoding="utf-8"))
    assert data["b"][2] == [5, 9, "10"]
    assert not (tmp_path / "stories.json.tmp").exists()


def test_missing_manifest(tmp_path):
    assert mi.main(["--audio", str(tmp_path)]) == 1


def test_word_index_lists_word_slugs_sorted():
    manifest = {"files": {**MANIFEST["files"],
                          "words/ame-2": {"key": "words/ame-2", "path": "words/ame-2.m4a", "text": "あめ"}}}
    assert mi.word_index(manifest) == ["ame", "ame-2"]


def test_write_index_also_writes_words(tmp_path):
    (tmp_path / "manifest.json").write_text(json.dumps(MANIFEST), encoding="utf-8")
    (tmp_path / "words").mkdir()
    (tmp_path / "words" / "ame.m4a").write_bytes(b"")
    assert mi.main(["--audio", str(tmp_path)]) == 0
    assert json.loads((tmp_path / "words.json").read_text(encoding="utf-8")) == ["ame"]
    assert not (tmp_path / "words.json.tmp").exists()


def test_write_index_leaves_out_a_word_whose_file_is_missing(tmp_path):
    (tmp_path / "manifest.json").write_text(json.dumps(MANIFEST), encoding="utf-8")
    assert mi.main(["--audio", str(tmp_path)]) == 0
    assert json.loads((tmp_path / "words.json").read_text(encoding="utf-8")) == []


def test_shipped_words_json_matches_the_shipped_audio():
    """frontend/public/audio/words.json is up to date: exactly the words/<slug>.m4a files shipped, as the manifest
    says (rerun make_index.py after a regeneration)."""
    audio = mi.DEFAULT_AUDIO
    index = json.loads((audio / "words.json").read_text(encoding="utf-8"))
    files = sorted(p.stem for p in (audio / "words").glob("*.m4a"))
    assert index == sorted(index)
    assert index == files
    manifest = json.loads((audio / "manifest.json").read_text(encoding="utf-8"))
    assert index == [s for s in mi.word_index(manifest) if s in set(files)]


def test_write_index_also_writes_the_slow_index_when_the_slow_variant_is_there(tmp_path):
    audio = tmp_path / "audio"
    (audio / "words").mkdir(parents=True)
    (audio / "manifest.json").write_text(json.dumps({"speed": 0.95, "files": {}}), encoding="utf-8")
    mi.write_index(audio)
    assert not (audio / "slow" / "index.json").exists()
    slow = audio / "slow"
    (slow / "words").mkdir(parents=True)
    (slow / "stories" / "b").mkdir(parents=True)
    for rel in ("words/ame.m4a", "stories/b/01.m4a", "stories/b/02.m4a"):
        (slow / rel).write_bytes(b"x")
    files = {
        "words/ame": {"path": "words/ame.m4a"},
        "words/gone": {"path": "words/gone.m4a"},
        "stories/b/02": {"path": "stories/b/02.m4a", "story": "b", "index": 2},
        "stories/b/01": {"path": "stories/b/01.m4a", "story": "b", "index": 1},
    }
    (slow / "manifest.json").write_text(json.dumps({"speed": 0.76, "files": files}), encoding="utf-8")
    mi.write_index(audio)
    index = json.loads((slow / "index.json").read_text(encoding="utf-8"))
    assert index == {"ratio": 0.8, "words": ["ame"], "stories": {"b": ["01", "02"]}}


def test_jlpt_index_lists_items_with_their_file_said_with_the_current_reading(tmp_path):
    manifest = {"files": {
        "jlpt/n5-li-01": {"path": "jlpt/n5-li-01.m4a", "text": "いま なんじですか。"},
        "jlpt/n5-li-05": {"path": "jlpt/n5-li-05.m4a", "text": "10ぷんぐらい"},
        "jlpt/n5-li-06": {"path": "jlpt/n5-li-06.m4a", "text": "やすいです。"},  # file not shipped
        "words/ame": {"path": "words/ame.m4a", "text": "あめ"},
    }}
    for name in ("n5-li-01", "n5-li-05"):
        (tmp_path / "jlpt").mkdir(exist_ok=True)
        (tmp_path / "jlpt" / f"{name}.m4a").write_bytes(b"x")
    fix = [{"text": "10ぷん", "say": "じゅっぷん"}]
    # Said before the correction: it waits.
    assert mi.jlpt_index(manifest, tmp_path, fix) == ["n5-li-01"]
    # Regenerated with it: ready.
    manifest["files"]["jlpt/n5-li-05"]["spoken"] = "じゅっぷんぐらい"
    assert mi.jlpt_index(manifest, tmp_path, fix) == ["n5-li-01", "n5-li-05"]
    assert mi.jlpt_index(manifest, tmp_path, []) == ["n5-li-01"]


def test_shipped_jlpt_index_matches_the_shipped_audio_and_readings():
    audio = mi.DEFAULT_AUDIO
    manifest = json.loads((audio / "manifest.json").read_text(encoding="utf-8"))
    import akane_voice

    overrides = akane_voice.load_readings(akane_voice.DEFAULT_READINGS)
    shipped = json.loads((audio / "jlpt" / "index.json").read_text(encoding="utf-8"))
    assert shipped == mi.jlpt_index(manifest, audio, overrides)


def test_versions_hash_each_file_by_content_nested_by_folder(tmp_path):
    (tmp_path / "words").mkdir()
    (tmp_path / "stories" / "b").mkdir(parents=True)
    (tmp_path / "dojo" / "metan").mkdir(parents=True)
    (tmp_path / "words" / "ame.m4a").write_bytes(b"rain")
    (tmp_path / "stories" / "b" / "01.m4a").write_bytes(b"one")
    (tmp_path / "dojo" / "metan" / "hashi.m4a").write_bytes(b"rain")
    (tmp_path / "words" / "notes.txt").write_text("not audio")
    versions = mi.versions_index(tmp_path)
    assert versions == {
        "dojo": {"metan": {"hashi": versions["words"]["ame"]}},
        "stories": {"b": {"01": mi.file_version(tmp_path / "stories" / "b" / "01.m4a")}},
        "words": {"ame": versions["words"]["ame"]},
    }
    assert len(versions["words"]["ame"]) == mi.VERSION_LEN


def test_a_regenerated_file_gets_a_new_version_the_others_keep_theirs(tmp_path):
    (tmp_path / "words").mkdir()
    (tmp_path / "words" / "ame.m4a").write_bytes(b"ame said wrong")
    (tmp_path / "words" / "kasa.m4a").write_bytes(b"kasa")
    before = mi.versions_index(tmp_path)
    (tmp_path / "words" / "ame.m4a").write_bytes(b"ame said right")
    after = mi.versions_index(tmp_path)
    assert after["words"]["ame"] != before["words"]["ame"]
    assert after["words"]["kasa"] == before["words"]["kasa"]


def test_write_index_also_writes_versions(tmp_path):
    (tmp_path / "manifest.json").write_text(json.dumps(MANIFEST), encoding="utf-8")
    (tmp_path / "words").mkdir()
    (tmp_path / "words" / "ame.m4a").write_bytes(b"rain")
    assert mi.main(["--audio", str(tmp_path)]) == 0
    data = json.loads((tmp_path / "versions.json").read_text(encoding="utf-8"))
    assert data == {"words": {"ame": mi.file_version(tmp_path / "words" / "ame.m4a")}}
    assert not (tmp_path / "versions.json.tmp").exists()


def test_kana_index_lists_the_sounds_whose_file_is_there(tmp_path):
    manifest = {"files": {
        "kana/a": {"path": "kana/a.m4a", "text": "あ"},
        "kana/ka": {"path": "kana/ka.m4a", "text": "か"},  # file not shipped
        "words/ame": {"path": "words/ame.m4a", "text": "あめ"},
    }}
    (tmp_path / "kana").mkdir()
    (tmp_path / "kana" / "a.m4a").write_bytes(b"x")
    assert mi.kana_index(manifest, tmp_path) == ["a"]
