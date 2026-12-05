#!/usr/bin/env python3
"""Ear dojo audio: every word of backend/content/dojo/pairs.json said by several VOICEVOX voices.

Dev tool, standard library only, run on Brian's GPU workstation (see prompt-dojo.md). Several voices,
because high-variability phonetic training (many speakers) generalises better than one voice.

    python3 tools/voice/dojo_voices.py voices                 # which of the chosen voices the engine has
    python3 tools/voice/dojo_voices.py build [--voices metan,zundamon] [--limit N] [--workers 2]
    python3 tools/voice/dojo_voices.py index                  # rewrite index.json from manifest.json

Output (default frontend/public/audio/dojo/):
    <voice>/<word-slug>.m4a   one file per word and voice (pitch pairs said with their dictionary accent)
    manifest.json             engine, voices with their style ids, and per file: text, accent, sha256
    index.json                what the app loads: {version, voices: [{id, name, credit, terms}],
                              words: {slug: [voice ids]}}
    CREDITS.md                the credit of every voice used, to keep visible in the app

Resumable like akane_voice.py: files whose hash (text, accent, style, speed) did not change are skipped.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import akane_voice as av  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PAIRS = ROOT / "backend" / "content" / "dojo" / "pairs.json"
DEFAULT_OUT = ROOT / "frontend" / "public" / "audio" / "dojo"
INDEX_VERSION = 1

# Six voices, three women's and three men's, each free for commercial use with the credit shown.
# Speaker and style are matched by name on the engine (style ids change between engine versions).
# Terms: the policyUrl of each character in VOICEVOX's own resources (voicevox_resource character_info/*/policy.md,
# checked 2026-12-02): "「VOICEVOX:<name>」とクレジットを記載すれば、商用・非商用で利用可能". Read again before publishing.
# 青山龍星 is left out: his terms ask for prior approval from ななはぴ whenever a company is involved.
ZUNKO = "https://zunko.jp/con_ongen_kiyaku.html"
VIRVOX = "https://www.virvoxproject.com/voicevoxの利用規約"
VOICES = [
    {"id": "metan", "speaker": "四国めたん", "style": "ノーマル", "credit": "VOICEVOX:四国めたん",
     "terms": ZUNKO, "page": "https://voicevox.hiroshiba.jp/product/shikoku_metan/"},
    {"id": "zundamon", "speaker": "ずんだもん", "style": "ノーマル", "credit": "VOICEVOX:ずんだもん",
     "terms": ZUNKO, "page": "https://voicevox.hiroshiba.jp/product/zundamon/"},
    {"id": "tsumugi", "speaker": "春日部つむぎ", "style": "ノーマル", "credit": "VOICEVOX:春日部つむぎ",
     "terms": "https://tsumugi-official.studio.site/rule",
     "page": "https://voicevox.hiroshiba.jp/product/kasukabe_tsumugi/"},
    {"id": "takehiro", "speaker": "玄野武宏", "style": "ノーマル", "credit": "VOICEVOX:玄野武宏",
     "terms": VIRVOX, "page": "https://voicevox.hiroshiba.jp/product/kurono_takehiro/"},
    {"id": "kotarou", "speaker": "白上虎太郎", "style": "ふつう", "credit": "VOICEVOX:白上虎太郎",
     "terms": VIRVOX, "page": "https://voicevox.hiroshiba.jp/product/shirakami_kotarou/"},
    {"id": "akashi", "speaker": "雀松朱司", "style": "ノーマル", "credit": "VOICEVOX:雀松朱司",
     "terms": VIRVOX, "page": "https://voicevox.hiroshiba.jp/product/wakamatsu_akashi/"},
]
VOICE_BY_ID = {v["id"]: v for v in VOICES}


def load_words(pairs_file: Path) -> list[dict]:
    data = json.loads(Path(pairs_file).read_text(encoding="utf-8"))
    return data["words"]


def resolve_styles(speakers: list[dict], voices: list[dict]) -> dict[str, int]:
    """{voice id: style id} for the chosen voices the engine has (matched by speaker and style name)."""
    out = {}
    for v in voices:
        for sp in speakers:
            if sp.get("name") != v["speaker"]:
                continue
            for st in sp.get("styles", []):
                if st.get("name") == v["style"]:
                    out[v["id"]] = int(st["id"])
    return out


def collect_jobs(words: list[dict], styles: dict[str, int], speed: float | None) -> list[dict]:
    jobs = []
    for voice_id, style in styles.items():
        for w in words:
            accent = w.get("accent")
            key = f"{voice_id}/{w['slug']}"
            digest = av.item_hash(f"{w['reading']}\x00{accent}", style, speed)
            jobs.append({"key": key, "voice": voice_id, "slug": w["slug"], "style": style,
                         "text": w["reading"], "accent": accent, "sha256": digest})
    return jobs


# Pitch pairs a voice does not tell apart: measured on the generated files (dojo_pitch_check.py, 2026-12-05,
# VOICEVOX 0.26.2): the two words' pitch contours differ by less than 1.8 semitones in that voice. A trial and its
# replay stay in one voice that says every word of the pair, so dropping the voice from both words is enough.
PITCH_UNCLEAR = {
    ("hashi-pont", "hashi-baguettes"): ["takehiro", "akashi"],
    ("ame-pluie", "ame-bonbon"): ["metan", "zundamon", "akashi"],
    ("kaki", "kaki-huitre"): ["takehiro"],
    ("kami-dieu", "kami-papier"): ["metan", "zundamon", "tsumugi", "takehiro", "akashi"],
    ("sake-alcool", "sake-saumon"): ["takehiro"],
    ("kiru-porter", "kiru-couper"): ["takehiro"],
    ("kaeru-rentrer", "kaeru-changer"): ["takehiro", "kotarou"],
    ("aki-automne", "aki-libre"): ["akashi"],
    ("atsui-epais", "atsui-brulant"): ["takehiro", "kotarou", "akashi"],
    ("ishi-pierre", "ishi-volonte"): ["metan", "zundamon", "tsumugi", "akashi"],
}


def unclear_voices() -> dict[str, set[str]]:
    """Per word slug, the voices left out of the index because they blur its pitch pair."""
    out: dict[str, set[str]] = {}
    for pair, voices in PITCH_UNCLEAR.items():
        for slug in pair:
            out.setdefault(slug, set()).update(voices)
    return out


def dojo_index(manifest: dict) -> dict:
    """The small file the app loads: the voices used and, per word, the voices it can be heard in (minus the voices
    that blur its pitch pair, PITCH_UNCLEAR: their files stay, the app just never plays them)."""
    words: dict[str, list[str]] = {}
    used = []
    unclear = unclear_voices()
    for entry in manifest.get("files", {}).values():
        if entry["voice"] in unclear.get(entry["slug"], ()):
            continue
        words.setdefault(entry["slug"], []).append(entry["voice"])
    for v in VOICES:  # catalogue order, only voices that have files
        if any(v["id"] in ids for ids in words.values()):
            used.append({"id": v["id"], "name": v["speaker"], "credit": v["credit"], "terms": v["terms"]})
    order = {v["id"]: n for n, v in enumerate(VOICES)}
    return {"version": INDEX_VERSION, "voices": used,
            "words": {s: sorted(set(ids), key=lambda i: order.get(i, 99)) for s, ids in sorted(words.items())}}


def credits_md(index: dict, manifest: dict) -> str:
    lines = [
        "# Crédits audio du dojo de l'oreille", "",
        "Chaque mot des paires minimales est dit par plusieurs voix VOICEVOX "
        f"(moteur {manifest.get('engine_version', '?')}, vitesse {manifest.get('speed')}, "
        f"généré le {str(manifest.get('updated_at', ''))[:10]}).",
        "Les crédits ci-dessous doivent rester visibles dans l'appli (écran du dojo).", "",
    ]
    for v in index["voices"]:
        full = VOICE_BY_ID[v["id"]]
        lines.append(f"- **{v['credit']}** ({full['style']}) : conditions {full['terms']} ; page {full['page']}")
    lines += ["", "Conditions du logiciel VOICEVOX : https://voicevox.hiroshiba.jp/term/", ""]
    return "\n".join(lines)


def write_outputs(out: Path, manifest: dict) -> dict:
    av.write_manifest(out / "manifest.json", manifest)
    index = dojo_index(manifest)
    tmp = out / "index.json.tmp"
    tmp.write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    os.replace(tmp, out / "index.json")
    (out / "CREDITS.md").write_text(credits_md(index, manifest), encoding="utf-8")
    return index


def chosen(arg: str | None) -> list[dict]:
    if not arg:
        return list(VOICES)
    ids = [x.strip() for x in arg.split(",") if x.strip()]
    unknown = [i for i in ids if i not in VOICE_BY_ID]
    if unknown:
        raise RuntimeError(f"unknown voices {unknown}; known: {', '.join(VOICE_BY_ID)}")
    return [VOICE_BY_ID[i] for i in ids]


# ------------------------------------------------------------- commands

def cmd_voices(args) -> int:
    styles = resolve_styles(av.list_speakers(args.engine), VOICES)
    for v in VOICES:
        sid = styles.get(v["id"])
        print(f"{v['id']}\t{v['speaker']}\t{v['style']}\t{sid if sid is not None else 'MISSING'}\t{v['credit']}")
    return 0 if len(styles) == len(VOICES) else 1


def cmd_build(args) -> int:
    out = Path(args.out)
    voices = chosen(args.voices)
    styles = resolve_styles(av.list_speakers(args.engine), voices)
    missing = [v["id"] for v in voices if v["id"] not in styles]
    if missing:
        print(f"warning: the engine has no {', '.join(missing)}; skipped", file=sys.stderr)
    if not styles:
        raise RuntimeError("none of the chosen voices is on this engine (run the voices command)")
    old = av.load_manifest(out / "manifest.json")
    manifest = {
        "engine": args.engine,
        "engine_version": av.engine_version(args.engine),
        "speed": args.speed,
        "voices": {**old.get("voices", {}), **{vid: {"style_id": sid, **{k: VOICE_BY_ID[vid][k] for k in
                                                     ("speaker", "style", "credit", "terms")}}
                                               for vid, sid in styles.items()}},
        "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "files": dict(old.get("files", {})),
    }
    jobs = collect_jobs(load_words(Path(args.pairs)), styles, args.speed)
    if args.limit:
        jobs = jobs[:args.limit]
    todo = [j for j in jobs if not av.is_up_to_date(manifest["files"].get(j["key"]), j["sha256"], out)]
    print(f"{len(jobs)} files, {len(jobs) - len(todo)} up to date, {len(todo)} to generate")

    def work(j):
        wav = av.synthesize_wav(args.engine, j["style"], j["text"], args.speed, args.pause, accent=j["accent"])
        return av.encode_audio(wav, out / j["voice"] / j["slug"])

    done = failed = 0
    start = time.time()
    try:
        with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
            futures = {ex.submit(work, j): j for j in todo}
            for fut in as_completed(futures):
                j = futures[fut]
                try:
                    path = fut.result()
                    manifest["files"][j["key"]] = {
                        "key": j["key"], "voice": j["voice"], "slug": j["slug"],
                        "path": path.relative_to(out).as_posix(), "text": j["text"],
                        "accent": j["accent"], "sha256": j["sha256"]}
                except Exception as e:
                    failed += 1
                    print(f"ERROR {j['key']}: {e}", file=sys.stderr)
                done += 1
                if done % 25 == 0 or done == len(todo):
                    eta = (time.time() - start) / done * (len(todo) - done)
                    print(f"[{done}/{len(todo)}] failed={failed} ETA {av.fmt_eta(eta)}")
    finally:
        index = write_outputs(out, manifest)
    print(f"done: generated={done - failed} failed={failed}; index: {len(index['words'])} words, "
          f"{len(index['voices'])} voices")
    return 1 if failed else 0


def cmd_index(args) -> int:
    out = Path(args.out)
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    index = write_outputs(out, manifest)
    print(f"wrote {out / 'index.json'}: {len(index['words'])} words, {len(index['voices'])} voices")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Ear dojo audio in several VOICEVOX voices")
    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("voices", help="show the chosen voices and their style ids on the engine")
    sp.add_argument("--engine", default=av.DEFAULT_ENGINE)
    sp.set_defaults(func=cmd_voices)

    sp = sub.add_parser("build", help="generate the dojo audio, manifest.json, index.json and CREDITS.md")
    sp.add_argument("--engine", default=av.DEFAULT_ENGINE)
    sp.add_argument("--out", default=str(DEFAULT_OUT))
    sp.add_argument("--pairs", default=str(DEFAULT_PAIRS))
    sp.add_argument("--voices", default=None, help="comma-separated voice ids (default: all six)")
    sp.add_argument("--limit", type=int, default=0)
    sp.add_argument("--workers", type=int, default=2)
    sp.add_argument("--speed", type=float, default=av.DEFAULT_SPEED)
    sp.add_argument("--pause", type=float, default=None)
    sp.set_defaults(func=cmd_build)

    sp = sub.add_parser("index", help="rewrite index.json and CREDITS.md from manifest.json")
    sp.add_argument("--out", default=str(DEFAULT_OUT))
    sp.set_defaults(func=cmd_index)
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except KeyboardInterrupt:
        print("interrupted (re-run to resume)", file=sys.stderr)
        return 130
    except (RuntimeError, FileNotFoundError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
