#!/usr/bin/env python3
"""Le monde's voices: every line of the inhabitants (backend/content/monde/pnj/ and quetes/, and the lore's episodes of
backend/content/episodes/, docs/superpowers/specs/2026-12-06-episodes-design.md) said by its speaker's
VOICEVOX voice (a voice id of dojo_voices.py), with the speaker's speed, pitch and intonation (pnj/<id>.json `voice`, bible-lore.md section 4).

Dev tool, standard library only, run on the workstation with a local VOICEVOX engine, like akane_voice.py:

    python3 tools/voice/monde_voices.py lines [--quest ID] [--episode ID] [--npc ID]   # what would be said, with keys
    python3 tools/voice/monde_voices.py build [--quest ID] [--episode ID] [--npc ID] [--engine URL] [--dry-run]
    python3 tools/voice/monde_voices.py index                             # rewrite index.json from the files
    python3 tools/voice/monde_voices.py listen                            # copy the `listen` steps' words, no engine

Output (frontend/public/audio/monde/):
    <npc>/<key>.m4a   one file per line; key = hash of the voice settings and the text (`audio_key`, the same in
                      backend/app/content/monde.py): a changed line or voice gets a new file, the old one stays
                      until `index` is rerun (it lists only the keys the content still has)
    index.json        {version, lines: ["<npc>/<key>", ...], credits: ["ずんだもん", ...]}: the app shows a ▶ only
                      for the lines listed, and the credits in "Aller à…" (they must stay visible)
    ecoute/<key>.m4a  a `listen` step's word: a copy of audio/words/<slug>.m4a under an opaque name (key = salted hash
                      of the quest, the step and the word, `listen_key` in app/content/monde.py), so the app never
                      asks for a file named after the answer; listed in index.json as "ecoute/<key>"
An episode's line has the same key as the same line said by the same inhabitant in a quest: one file for both.
A line naming the player ({name}) is never voiced: no voice can know a name in advance, nor one of punctuation alone. After a build, rerun
tools/voice/make_index.py so audio/versions.json knows the new files.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import akane_voice as av  # noqa: E402
from dojo_voices import VOICES  # noqa: E402  the six voices, their engine names and credits

BY_ID = {v["id"]: v for v in VOICES}

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "backend" / "content" / "monde"
EPISODES = ROOT / "backend" / "content" / "episodes"
PUNCT = set("。、？！?!.,…「」『』・ 　〜ー~")
OUT = ROOT / "frontend" / "public" / "audio" / "monde"
INDEX_VERSION = 1
NAME = "{name}"
WORDS = ROOT / "frontend" / "public" / "audio" / "words"
LISTEN_SALT = "akane-ecoute-2026"  # the same as app/content/monde.py (test_monde_voices.py checks it)


def spoken(line: dict) -> str:
    """The text said for a line (app/content/monde.py `spoken`): segments without spaces; "" with the name."""
    text = "".join(s["t"] for s in line["seg"])
    if NAME in text:
        return ""
    return text.replace(" ", "").replace("　", "")


def audio_key(voice: dict | None, text: str) -> str:
    """The same as app/content/monde.py `audio_key`."""
    v = {"speaker": "metan", "style": "ノーマル", "speed": 1.0, "pitch": 0.0, "intonation": 1.0, **(voice or {})}
    raw = f"{v['speaker']}|{v['style']}|{v['speed']:.2f}|{v['pitch']:.2f}|{v['intonation']:.2f}|{text}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:12]


def listen_key(quest: str, step: str, word: str) -> str:
    """The same as app/content/monde.py `listen_key`."""
    return hashlib.sha1(f"{LISTEN_SALT}|{quest}|{step}|{word}".encode("utf-8")).hexdigest()[:16]


def listen_jobs(content: Path = CONTENT) -> list[dict]:
    """[{key, word, where}] for every `listen` step."""
    out = []
    for path in sorted((content / "quetes").glob("*.json")):
        if path.name.startswith("_"):
            continue
        q = _read(path)
        for step in q["steps"]:
            if step.get("type") == "listen":
                out.append({"key": listen_key(q["id"], step["id"], step["word"]), "word": step["word"],
                            "where": f"{q['id']}/{step['id']}"})
    return out


def copy_listen(out: Path = OUT, words: Path = WORDS, content: Path = CONTENT) -> int:
    """Copies each `listen` word's audio under its opaque name (when the word has audio); returns how many."""
    n = 0
    for j in listen_jobs(content):
        src = words / f"{j['word']}.m4a"
        dst = out / "ecoute" / f"{j['key']}.m4a"
        if not src.is_file():
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        data = src.read_bytes()
        if not dst.is_file() or dst.read_bytes() != data:
            dst.write_bytes(data)
        n += 1
    return n


def _read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _step_lines(step: dict) -> list[dict]:
    out = list(step.get("lines") or []) + list(step.get("prompt") or []) + list(step.get("after") or [])
    for o in step.get("options") or []:
        out += list(o.get("reply") or []) + list(o.get("reply_ko") or [])
    for a in step.get("answers") or []:
        out += list(a.get("reply") or [])
    wrong = step.get("wrong")
    if isinstance(wrong, dict):
        out += list(wrong.get("obj") or []) + list(wrong.get("count") or [])
    elif isinstance(wrong, list):
        out += wrong
    return out


def episode_lines(ep: dict) -> list[tuple[str, dict]]:
    """(where, line) of an episode: each beat's line, each choice's prompt and replies (app/content/episodes.py)."""
    out = []
    for scene in ep["scenes"]:
        for i, beat in enumerate(scene["beats"]):
            where = f"{ep['id']}/{scene['id']}/{beat.get('id') or i}"
            if beat.get("line"):
                out.append((where, beat["line"]))
            choose = beat.get("choose")
            if choose:
                if choose.get("prompt"):
                    out.append((where, choose["prompt"]))
                out += [(where, r) for o in choose["options"] for r in o["reply"]]
    return out


def collect(content: Path = CONTENT, quest: str | None = None, npc: str | None = None, episode: str | None = None,
            episodes: Path = EPISODES) -> list[dict]:
    """[{npc, key, text, voice, where}] for every line one can voice, once per (npc, key): the inhabitants' idle
    lines, the quests' and the episodes' (only a quest's with `quest`, only an episode's with `episode`)."""
    npcs = {p.stem: _read(p) for p in sorted((content / "pnj").glob("*.json"))}
    found: list[tuple[str, dict]] = []
    if quest is None and episode is None:
        for nid, data in npcs.items():
            found += [(f"pnj/{nid}", i["line"]) for i in data.get("idle", [])]
    for path in sorted((content / "quetes").glob("*.json")) if episode is None else []:
        if path.name.startswith("_"):
            continue
        q = _read(path)
        if quest and q["id"] != quest:
            continue
        for step in q["steps"]:
            found += [(f"{q['id']}/{step['id']}", line) for line in _step_lines(step)]
    for path in sorted(episodes.glob("*.json")) if quest is None and episodes.is_dir() else []:
        if path.name == "arcs.json" or path.name.startswith("_"):
            continue
        ep = _read(path)
        if episode and ep["id"] != episode:
            continue
        found += episode_lines(ep)
    out, seen = [], set()
    for where, line in found:
        who = line["who"]
        if npc and who != npc:
            continue
        text = spoken(line)
        if not text or all(c in PUNCT for c in text) or who not in npcs:
            continue
        voice = npcs[who].get("voice")
        key = audio_key(voice, text)
        if (who, key) in seen:
            continue
        seen.add((who, key))
        out.append({"npc": who, "key": key, "text": text, "voice": voice, "where": where})
    return out


def index_of(out: Path, jobs: list[dict]) -> dict:
    """What the app loads: the lines whose file is there (and still in the content), and the voices' credits."""
    lines = sorted(f"{j['npc']}/{j['key']}" for j in jobs if (out / j["npc"] / f"{j['key']}.m4a").is_file())
    lines += sorted(f"ecoute/{j['key']}" for j in listen_jobs() if (out / "ecoute" / f"{j['key']}.m4a").is_file())
    voiced = {j["npc"] for j in jobs if f"{j['npc']}/{j['key']}" in lines}
    credits = sorted({BY_ID[j["voice"]["speaker"]]["credit"].removeprefix("VOICEVOX:")
                      for j in jobs if j["npc"] in voiced and j.get("voice")})
    return {"version": INDEX_VERSION, "lines": lines, "credits": credits}


def write_index(out: Path, jobs: list[dict]) -> dict:
    index = index_of(out, jobs)
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return index


def style_id(speakers: list[dict], voice: dict) -> int:
    """The engine's style id of a voice: `speaker` is a voice id of dojo_voices.VOICES (metan, zundamon, ...)."""
    name = BY_ID[voice["speaker"]]["speaker"]
    for sp in speakers:
        if sp.get("name") == name:
            for st in sp.get("styles", []):
                if st.get("name") == voice.get("style", "ノーマル"):
                    return st["id"]
    raise LookupError(f"{name} ({voice.get('style')}) is not in this engine")


def synthesize(engine: str, style: int, text: str, voice: dict) -> bytes:
    base = engine.rstrip("/")
    query = json.loads(av.http("POST", base + "/audio_query", params={"text": text, "speaker": style}))
    query["speedScale"] = float(voice.get("speed", 1.0))
    query["pitchScale"] = float(voice.get("pitch", 0.0))
    query["intonationScale"] = float(voice.get("intonation", 1.0))
    return av.http("POST", base + "/synthesis", params={"speaker": style}, body=json.dumps(query).encode("utf-8"),
                   headers={"Content-Type": "application/json"})


def cmd_lines(args) -> int:
    for j in collect(quest=args.quest, npc=args.npc, episode=args.episode):
        print(f"{j['npc']}/{j['key']}\t{j['where']}\t{j['text']}")
    return 0


def cmd_build(args) -> int:
    jobs = collect(quest=args.quest, npc=args.npc, episode=args.episode)
    todo = [j for j in jobs if not (OUT / j["npc"] / f"{j['key']}.m4a").is_file()]
    print(f"{len(jobs)} lines, {len(todo)} to make")
    if args.dry_run:
        for j in todo:
            print(f"  {j['npc']}/{j['key']}  {j['text']}")
        return 0
    speakers = av.list_speakers(args.engine)
    failed = 0
    for n, j in enumerate(todo, 1):
        try:
            wav = synthesize(args.engine, style_id(speakers, j["voice"] or {}), j["text"], j["voice"] or {})
            av.encode_audio(wav, OUT / j["npc"] / j["key"])
        except Exception as e:  # one line failing never stops the others
            failed += 1
            print(f"  failed {j['npc']}/{j['key']}: {e}")
        if n % 10 == 0:
            print(f"[{n}/{len(todo)}] failed={failed}")
    copy_listen()
    index = write_index(OUT, collect())
    print(f"index.json: {len(index['lines'])} lines, credits {', '.join(index['credits'])}")
    return 1 if failed else 0


def cmd_listen(args) -> int:
    print(f"{copy_listen()} listen words copied")
    index = write_index(OUT, collect())
    print(f"index.json: {len(index['lines'])} lines")
    return 0


def cmd_index(args) -> int:
    index = write_index(OUT, collect())
    print(f"index.json: {len(index['lines'])} lines")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("lines", "build"):
        sp = sub.add_parser(name)
        sp.add_argument("--quest")
        sp.add_argument("--episode")
        sp.add_argument("--npc")
        if name == "build":
            sp.add_argument("--engine", default=av.DEFAULT_ENGINE)
            sp.add_argument("--dry-run", action="store_true")
    sub.add_parser("index")
    sub.add_parser("listen")
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    return {"lines": cmd_lines, "build": cmd_build, "index": cmd_index, "listen": cmd_listen}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
