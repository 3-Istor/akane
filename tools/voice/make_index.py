#!/usr/bin/env python3
"""Write frontend/public/audio/stories.json and words.json from manifest.json (standard library only), and
slow/index.json when the slow variant (akane_voice.py build --slow) is there.

The app does not load the full manifest (about 400 KB). It only needs, for each story, the
sentences in reading order: [[seg_start, seg_end, "NN"], ...], where seg_start and seg_end
are inclusive segment indices and NN is the file name in /audio/stories/<slug>/NN.m4a.
Word and example audio are found by convention (/audio/words/<slug>.m4a, /audio/examples/<slug>.m4a);
words.json lists the word slugs that have their audio, so a "listen" button is drawn only when the file exists.

Usage: python3 tools/voice/make_index.py [--audio frontend/public/audio]
"""
from __future__ import annotations

import argparse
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
    # The slow variant (akane_voice.py build --slow), when it was copied in: slow/index.json.
    if (audio_dir / "slow" / "manifest.json").is_file():
        write_slow_index(audio_dir / "slow", float(manifest.get("speed") or 0.95))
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
    print(f"wrote {out} and {out.with_name('words.json')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
