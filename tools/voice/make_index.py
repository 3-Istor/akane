#!/usr/bin/env python3
"""Write frontend/public/audio/stories.json and words.json from manifest.json (standard library only), and
slow/index.json when the slow variant (akane_voice.py build --slow) is there.

The app does not load the full manifest (about 400 KB). It only needs, for each story, the
sentences in reading order: [[seg_start, seg_end, "NN"], ...], where seg_start and seg_end
are inclusive segment indices and NN is the file name in /audio/stories/<slug>/NN.m4a.
Word and example audio are found by convention (/audio/words/<slug>.m4a, /audio/examples/<slug>.m4a);
words.json lists the word slugs that have their audio, so a "listen" button is drawn only when the file exists.
jlpt/index.json lists the JLPT listening items the app may offer: their file is there and was said with the
reading readings.json now asks for (an item waiting for a corrected reading stays out until it is regenerated).
versions.json gives every .m4a under the audio folder (words, examples, stories, slow, jlpt, dojo) a short hash of its
content, nested by folder: {"words": {"ame": "1a2b3c4d"}, "stories": {"<slug>": {"01": ...}}, "dojo": {"metan": ...}}.
The app asks for /audio/<path>.m4a?v=<hash>: a regenerated file (same name, new sound) is fetched at once, an unchanged
one stays in the phone's cache. Run this script after any audio is copied in, dojo voices included.

Usage: python3 tools/voice/make_index.py [--audio frontend/public/audio]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

DEFAULT_AUDIO = Path(__file__).resolve().parents[2] / "frontend" / "public" / "audio"


def story_index(manifest: dict) -> dict[str, list[list]]:
    """Return {story_slug: [[seg_start, seg_end, "NN"], ...]} sorted by sentence number."""
    stories: dict[str, list[tuple[int, list]]] = {}
    for entry in manifest.get("files", {}).values():
        if "story" not in entry or "seg_start" not in entry:
            continue
        path = entry["path"]  # stories/<slug>/NN.m4a
        name = path.rsplit("/", 1)[-1].rsplit(".", 1)[0]
        stories.setdefault(entry["story"], []).append(
            (int(entry["index"]), [int(entry["seg_start"]), int(entry["seg_end"]), name]))
    return {slug: [row for _, row in sorted(rows, key=lambda r: r[0])]
            for slug, rows in sorted(stories.items())}


def word_index(manifest: dict) -> list[str]:
    """The slugs of the words that have their audio (words/<slug>.m4a), sorted."""
    return sorted(
        entry["path"][len("words/"):].rsplit(".", 1)[0]
        for entry in manifest.get("files", {}).values()
        if entry.get("path", "").startswith("words/")
    )


def jlpt_index(manifest: dict, audio_dir: Path, overrides: list[dict]) -> list[str]:
    """Ids of the JLPT listening items ready to play: jlpt/<id>.m4a is there and the text the engine said is the one
    readings.json asks for now. A misread item (say 10ぷん said ジュウプン) waits for its regeneration."""
    import akane_voice  # same folder

    ready = []
    for key, entry in manifest.get("files", {}).items():
        path = entry.get("path", "")
        if not key.startswith("jlpt/") or not path.endswith(".m4a") or not (audio_dir / path).is_file():
            continue
        said = entry.get("spoken", entry.get("text", ""))
        if said == akane_voice.apply_readings(entry.get("text", ""), overrides)[0]:
            ready.append(key[len("jlpt/"):])
    return sorted(ready)


def kana_index(manifest: dict, audio_dir: Path) -> list[str]:
    """The sound names of le chemin des kana whose file is there (kana/<name>.m4a), sorted: the app draws a sound button
    only for those."""
    return sorted(
        entry["path"][len("kana/"):-len(".m4a")]
        for entry in manifest.get("files", {}).values()
        if entry.get("path", "").startswith("kana/") and entry["path"].endswith(".m4a")
        and (audio_dir / entry["path"]).is_file()
    )


def slow_index(manifest: dict, slow_dir: Path, normal_speed: float) -> dict:
    """slow/index.json: {ratio, words: [slug], stories: {slug: ["NN", ...]}}, only for the .m4a files really there.
    ratio is the slow speed over the normal one: the app plays a slow file at (chosen rate / ratio)."""
    words, stories = [], {}
    for entry in manifest.get("files", {}).values():
        path = entry.get("path", "")
        if not path.endswith(".m4a") or not (slow_dir / path).is_file():
            continue
        if path.startswith("words/"):
            words.append(path[len("words/"):-len(".m4a")])
        elif "story" in entry and "index" in entry:
            stories.setdefault(entry["story"], []).append((int(entry["index"]), path.rsplit("/", 1)[-1][:-len(".m4a")]))
    speed = manifest.get("speed")
    ratio = round(float(speed) / normal_speed, 3) if speed and normal_speed else None
    return {
        "ratio": ratio,
        "words": sorted(words),
        "stories": {slug: [name for _, name in sorted(rows)] for slug, rows in sorted(stories.items())},
    }


VERSION_LEN = 8  # hex digits of the content's sha256: a new sound gets a new url, an old one keeps its cache


def file_version(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:VERSION_LEN]


def versions_index(audio_dir: Path) -> dict:
    """{folder: {... {name without .m4a: hash}}} for every .m4a under audio_dir, sorted, nested like the paths."""
    out: dict = {}
    for path in sorted(audio_dir.rglob("*.m4a")):
        parts = path.relative_to(audio_dir).with_suffix("").parts
        node = out
        for part in parts[:-1]:
            node = node.setdefault(part, {})
            if not isinstance(node, dict):  # a file and a folder of the same name: the folder is skipped
                break
        else:
            node[parts[-1]] = file_version(path)
    return out


def write_versions(audio_dir: Path) -> Path:
    out = audio_dir / "versions.json"
    _write_json(out, versions_index(audio_dir))
    return out


def write_slow_index(slow_dir: Path, normal_speed: float) -> Path:
    manifest = json.loads((slow_dir / "manifest.json").read_text(encoding="utf-8"))
    out = slow_dir / "index.json"
    _write_json(out, slow_index(manifest, slow_dir, normal_speed))
    return out


def _write_json(out: Path, data) -> None:
    tmp = out.with_name(out.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    os.replace(tmp, out)


def write_index(audio_dir: Path) -> Path:
    manifest = json.loads((audio_dir / "manifest.json").read_text(encoding="utf-8"))
    out = audio_dir / "stories.json"
    _write_json(out, story_index(manifest))
    # Only the files really there: a slug in the manifest whose file was not shipped would draw a broken button.
    _write_json(audio_dir / "words.json",
                [slug for slug in word_index(manifest) if (audio_dir / "words" / f"{slug}.m4a").is_file()])
    # JLPT listening: only items whose audio is there and right.
    if (audio_dir / "jlpt").is_dir():
        import akane_voice  # same folder

        overrides = akane_voice.load_readings(akane_voice.DEFAULT_READINGS)
        _write_json(audio_dir / "jlpt" / "index.json", jlpt_index(manifest, audio_dir, overrides))
    # Le chemin des kana: only the sounds whose file is there.
    if (audio_dir / "kana").is_dir():
        _write_json(audio_dir / "kana" / "index.json", kana_index(manifest, audio_dir))
    # The slow variant (akane_voice.py build --slow), when it was copied in: slow/index.json.
    if (audio_dir / "slow" / "manifest.json").is_file():
        write_slow_index(audio_dir / "slow", float(manifest.get("speed") or 0.95))
    # Last: the version of every file there, whatever wrote it (this script, --slow, dojo_voices.py).
    write_versions(audio_dir)
    return out


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Write stories.json (story sentence index) and words.json from manifest.json")
    p.add_argument("--audio", default=str(DEFAULT_AUDIO), help="audio folder holding manifest.json")
    args = p.parse_args(argv)
    try:
        out = write_index(Path(args.audio))
    except (FileNotFoundError, json.JSONDecodeError, KeyError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    print(f"wrote {out}, {out.with_name('words.json')} and {out.with_name('versions.json')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
