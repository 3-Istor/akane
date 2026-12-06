#!/usr/bin/env python3
"""Akane offline voice generation (dev tool, not part of the deployed app).

Talks to a VOICEVOX Engine or AivisSpeech Engine (same HTTP API) and writes
audio files plus a manifest.json. Standard library only. Uses ffmpeg, when
present, to convert WAV to AAC .m4a (64 kbit/s mono); otherwise keeps .wav.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_ENGINE = "http://127.0.0.1:50021"
DEFAULT_SPEED = 0.95
# The slow variant (build --slow): said slower by the engine itself, which sounds natural, unlike stretching
# the normal file in the browser; a little more silence after each file and between phrases.
SLOW_SPEED = 0.72
SLOW_PAUSE = 0.3
SLOW_PAUSE_SCALE = 1.4
SLOW_DIR = "slow"
DEFAULT_CONTENT = Path(__file__).resolve().parents[2] / "backend" / "content"
# Pronunciation overrides: exact fragments of the content and the kana the engine should read instead (readings.json).
DEFAULT_READINGS = Path(__file__).resolve().parent / "readings.json"
TERMINATORS = "。！？"
CLOSERS = "」』）)”’"

SAMPLE_LINES = [
    "たべる",
    "おちゃ",
    "かさ",
    "毎朝パンを食べます。",
    "雨の日は、ラーメンが一番ですね。",
    "江戸時代の職人は、とても忙しかったです。",
]


# ---------------------------------------------------------------- HTTP

def http(method: str, url: str, params: dict | None = None,
         body: bytes | None = None, headers: dict | None = None,
         timeout: float = 300) -> bytes:
    """Single HTTP entry point (monkeypatched in tests)."""
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    last: Exception | None = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except urllib.error.HTTPError as e:
            detail = e.read()[:300].decode("utf-8", "replace")
            raise RuntimeError(f"HTTP {e.code} on {method} {url}: {detail}") from e
        except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
            last = e
            time.sleep(1 + attempt)
    raise RuntimeError(f"cannot reach engine ({url}): {last}")


def get_json(engine: str, path: str):
    return json.loads(http("GET", engine.rstrip("/") + path))


def list_speakers(engine: str) -> list[dict]:
    return get_json(engine, "/speakers")


def engine_version(engine: str) -> str:
    try:
        return str(get_json(engine, "/version"))
    except Exception as e:  # version is informative only
        return f"unknown ({e})"


def speaker_name_for_style(speakers: list[dict], style_id: int) -> str | None:
    for sp in speakers:
        for st in sp.get("styles", []):
            if st.get("id") == style_id:
                return f'{sp.get("name")} ({st.get("name")})'
    return None


# ------------------------------------------------------------ synthesis

def tweak_query(query: dict, speed: float | None, pause: float | None,
                pause_scale: float | None = None) -> dict:
    """Apply learner-friendly settings to an audio_query result. pause_scale lengthens the pauses between phrases
    (pauseLengthScale), only on engines whose query has that field."""
    if speed is not None:
        query["speedScale"] = speed
    if pause is not None:
        query["postPhonemeLength"] = pause
    if pause_scale is not None and "pauseLengthScale" in query:
        query["pauseLengthScale"] = pause_scale
    return query


SMALL_KANA = set("ゃゅょぁぃぅぇぉャュョァィゥェォ")


def morae(kana: str) -> list[str]:
    """Split kana into morae: a small ゃ/ゅ/ょ (or small vowel) joins the kana before it."""
    out: list[str] = []
    for c in kana:
        if c in SMALL_KANA and out:
            out[-1] += c
        else:
            out.append(c)
    return out


def katakana(kana: str) -> str:
    return "".join(chr(ord(c) + 0x60) if "ぁ" <= c <= "ゖ" else c for c in kana)


def accent_kana(reading: str, accent: int) -> str:
    """VOICEVOX's AquesTalk-like kana for one accent phrase: katakana, with ' after the accented mora.

    accent is a dictionary number: 0 flat (written as a fall after the last mora, which a word said alone
    cannot tell apart), n: the pitch falls after mora n. はし, 1 -> ハ'シ (chopsticks); 2 -> ハシ' (bridge).
    """
    ms = morae(katakana(reading))
    if not 0 <= accent <= len(ms):
        raise ValueError(f"accent {accent} does not fit {reading}")
    n = accent or len(ms)
    return "".join(ms[:n]) + "'" + "".join(ms[n:])


def synthesize_wav(engine: str, style: int, text: str,
                   speed: float | None, pause: float | None, accent: int | None = None,
                   pause_scale: float | None = None) -> bytes:
    """With accent (a dictionary number), text is kana and is said with that pitch accent."""
    base = engine.rstrip("/")
    raw = http("POST", base + "/audio_query", params={"text": text, "speaker": style})
    query = json.loads(raw)
    if accent is not None:
        phrases = http("POST", base + "/accent_phrases",
                       params={"text": accent_kana(text, accent), "speaker": style, "is_kana": "true"})
        query["accent_phrases"] = json.loads(phrases)
    query = tweak_query(query, speed, pause, pause_scale)
    return http("POST", base + "/synthesis", params={"speaker": style},
                body=json.dumps(query).encode("utf-8"),
                headers={"Content-Type": "application/json"})


def encode_audio(wav: bytes, dest_noext: Path) -> Path:
    """Write audio next to dest_noext (no extension). Returns the final path."""
    dest_noext.parent.mkdir(parents=True, exist_ok=True)
    if shutil.which("ffmpeg"):
        final = dest_noext.with_suffix(".m4a")
        tmp_wav = None
        tmp_out = final.with_name(final.name + ".part.m4a")
        try:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                f.write(wav)
                tmp_wav = f.name
            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-i", tmp_wav,
                 "-ac", "1", "-c:a", "aac", "-b:a", "64k", str(tmp_out)],
                check=True, capture_output=True)
            os.replace(tmp_out, final)
        except subprocess.CalledProcessError as e:
            raise RuntimeError("ffmpeg failed: " + e.stderr.decode("utf-8", "replace")[-300:])
        finally:
            if tmp_wav:
                Path(tmp_wav).unlink(missing_ok=True)
            tmp_out.unlink(missing_ok=True)
        return final
    final = dest_noext.with_suffix(".wav")
    tmp = final.with_name(final.name + ".part")
    tmp.write_bytes(wav)
    os.replace(tmp, final)
    return final


# ------------------------------------------------------------- readings

SCOPES = ("monde",)  # an override with "scope": "monde" fixes only the world's lines (monde_voices.py)


def load_readings(path: Path | None, world: bool = False) -> list[dict]:
    """The overrides of readings.json ({"overrides": [{"text", "say", "note"?, "scope"?}]}), longest fragment first.
    Without `scope` an override applies to every text (the lessons' audio here and the world's lines); with
    "scope": "monde", only to the world's lines (`world=True`, monde_voices.py).

    Only the text sent to the engine changes; the content, the manifest's "text" and the app stay as they are.
    """
    if path is None or not Path(path).is_file():
        return []
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    out, seen = [], set()
    for o in data.get("overrides", []):
        text, say = o.get("text"), o.get("say")
        if not isinstance(text, str) or not text or not isinstance(say, str) or not say:
            raise RuntimeError(f"{path}: each override needs a non-empty text and say: {o}")
        if text in seen:
            raise RuntimeError(f"{path}: duplicate override {text}")
        if text == say:
            raise RuntimeError(f"{path}: override {text} changes nothing")
        scope = o.get("scope")
        if scope is not None and scope not in SCOPES:
            raise RuntimeError(f"{path}: unknown scope {scope!r} in {text}")
        seen.add(text)
        if scope is None or world:
            out.append({"text": text, "say": say})
    return sorted(out, key=lambda o: -len(o["text"]))


def apply_readings(text: str, overrides: list[dict]) -> tuple[str, list[str]]:
    """(text to send to the engine, fragments replaced). Left to right, longest fragment first at each position;
    a replaced span is never matched again."""
    if not overrides:
        return text, []
    out, used, i = [], [], 0
    while i < len(text):
        for o in overrides:
            if text.startswith(o["text"], i):
                out.append(o["say"])
                used.append(o["text"])
                i += len(o["text"])
                break
        else:
            out.append(text[i])
            i += 1
    return "".join(out), used


# -------------------------------------------------------------- content

def item_hash(text: str, style: int, speed: float | None, pause: float | None = None,
              pause_scale: float | None = None) -> str:
    s = f"{text}\x00{style}\x00{speed}"
    if pause is not None:
        s += f"\x00{pause}"
    if pause_scale is not None:
        s += f"\x00scale{pause_scale}"
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def split_story(segments: list[dict]) -> list[dict]:
    """Split a story into sentences.

    Returns [{text, seg_start, seg_end}] with inclusive segment indices.
    A sentence ends after 。！？ (with any directly following terminators or
    closing quotes) and at a "\\n". When a terminator sits inside a segment,
    neighbouring sentences may share that boundary segment index.
    """
    chars: list[tuple[str, int]] = []
    for idx, seg in enumerate(segments):
        for ch in seg.get("t", ""):
            chars.append((ch, idx))
    out: list[dict] = []
    cur: list[tuple[str, int]] = []

    def emit():
        nonlocal cur
        real = [(c, k) for c, k in cur if not c.isspace()]
        if real:
            out.append({"text": "".join(c for c, _ in cur).strip(),
                        "seg_start": real[0][1], "seg_end": real[-1][1]})
        cur = []

    i, n = 0, len(chars)
    while i < n:
        ch, idx = chars[i]
        i += 1
        if ch == "\n":
            emit()
            continue
        cur.append((ch, idx))
        if ch in TERMINATORS:
            while i < n and chars[i][0] in TERMINATORS + CLOSERS:
                cur.append(chars[i])
                i += 1
            emit()
    emit()
    return out


def load_json_dir(d: Path) -> list:
    items: list = []
    for f in sorted(d.glob("*.json")):
        data = json.loads(f.read_text(encoding="utf-8"))
        items.extend(data if isinstance(data, list) else [data])
    return items


def collect_jobs(content: Path, only: str | None, overrides: list[dict] | None = None) -> list[dict]:
    """Return jobs: {key, rel (path without extension), text (as displayed), spoken (sent to the engine,
    after the readings overrides), overrides (fragments replaced), extra}."""
    jobs: list[dict] = []
    seen: set[str] = set()

    def add(job: dict):
        if job["key"] in seen:
            print(f"warning: duplicate key {job['key']}, skipped", file=sys.stderr)
            return
        seen.add(job["key"])
        job["spoken"], job["overrides"] = apply_readings(job.get("spoken", job["text"]), overrides or [])
        jobs.append(job)

    if only in (None, "words"):
        for w in load_json_dir(content / "words"):
            if w.get("reading"):
                add({"key": f"words/{w['slug']}", "rel": f"words/{w['slug']}",
                     "text": w["reading"], "extra": {}})
    if only in (None, "examples"):
        for w in load_json_dir(content / "words"):
            if w.get("example_jp"):
                add({"key": f"examples/{w['slug']}", "rel": f"examples/{w['slug']}",
                     "text": w["example_jp"], "extra": {}})
    if only in (None, "stories"):
        for st in load_json_dir(content / "stories"):
            for n, sent in enumerate(split_story(st.get("segments", [])), 1):
                rel = f"stories/{st['slug']}/{n:02d}"
                add({"key": rel, "rel": rel, "text": sent["text"],
                     "extra": {"story": st["slug"], "index": n,
                               "seg_start": sent["seg_start"],
                               "seg_end": sent["seg_end"]}})
    if only in (None, "jlpt"):
        # JLPT listening scripts (backend/content/jlpt/listening): one file per item, lines read in a row.
        for it in load_json_dir(content / "jlpt" / "listening"):
            rel = f"jlpt/{it['id']}"
            add({"key": rel, "rel": rel, "text": "".join(it["script"]),
                 "extra": {"level": it.get("level"), "type": it.get("type")}})
    if only in (None, "kana"):
        # Le chemin des kana (backend/content/kana/kana.json): one short file per sound; a katakana shares its
        # hiragana's file (same `audio` name), a rule (っ, long vowels) has none. Sent in katakana: alone, は and へ
        # in hiragana are read as the particles ワ and エ.
        kana_file = content / "kana" / "kana.json"
        if kana_file.exists():
            lessons = json.loads(kana_file.read_text(encoding="utf-8"))["lessons"]
            for lesson in lessons:
                if lesson["script"] != "hira":
                    continue
                for k in lesson["kana"]:
                    if k.get("audio"):
                        rel = f"kana/{k['audio']}"
                        said = katakana(k["k"])
                        add({"key": rel, "rel": rel, "text": k["k"], "spoken": said,
                             "extra": {"kana": k["k"], "spoken": said}})
    return jobs


# ------------------------------------------------------------- manifest

def load_manifest(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def write_manifest(path: Path, manifest: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    os.replace(tmp, path)


def normal_speed(out: Path) -> float:
    """The speed of the normal files next to the slow ones (their manifest), else the default."""
    speed = load_manifest(out / "manifest.json").get("speed")
    return float(speed) if speed else DEFAULT_SPEED


def is_up_to_date(entry: dict | None, digest: str, out: Path) -> bool:
    return bool(entry) and entry.get("sha256") == digest and (out / entry["path"]).is_file()


# ------------------------------------------------------------- commands

def cmd_speakers(args) -> int:
    for sp in list_speakers(args.engine):
        for st in sp.get("styles", []):
            print(f"{sp['name']}\t{st['name']}\t{st['id']}")
    return 0


def cmd_samples(args) -> int:
    out = Path(args.out)
    styles = [int(x) for x in args.styles.split(",") if x.strip()]
    failed = 0
    for sid in styles:
        for n, text in enumerate(SAMPLE_LINES, 1):
            try:
                wav = synthesize_wav(args.engine, sid, text, args.speed, args.pause)
                p = encode_audio(wav, out / str(sid) / f"{n:02d}")
                print(f"style {sid}: {p}  {text}")
            except Exception as e:
                failed += 1
                print(f"ERROR style {sid} line {n}: {e}", file=sys.stderr)
    return 1 if failed else 0


def fmt_eta(seconds: float) -> str:
    seconds = int(max(0, seconds))
    h, r = divmod(seconds, 3600)
    return f"{h}h{r // 60:02d}m" if h else f"{r // 60}m{r % 60:02d}s"


def resolve_build(args) -> tuple[Path, float, float | None, float | None]:
    """(output folder, speed, pause, pause_scale) of a build; --slow writes into <out>/slow with slower defaults."""
    if args.slow:
        if args.only not in (None, "words", "stories"):
            raise RuntimeError("--slow builds only words and stories")
        speed = args.speed if args.speed is not None else SLOW_SPEED
        pause = args.pause if args.pause is not None else SLOW_PAUSE
        return Path(args.out) / SLOW_DIR, speed, pause, SLOW_PAUSE_SCALE
    return Path(args.out), args.speed if args.speed is not None else DEFAULT_SPEED, args.pause, None


def build_jobs(args, content: Path, overrides: list[dict]) -> list[dict]:
    if args.slow and args.only is None:
        jobs = collect_jobs(content, "words", overrides) + collect_jobs(content, "stories", overrides)
    else:
        jobs = collect_jobs(content, args.only, overrides)
    return jobs[:args.limit] if args.limit else jobs


def cmd_build(args) -> int:
    out, speed, pause, pause_scale = resolve_build(args)
    args.speed, args.pause = speed, pause
    content = Path(args.content)
    overrides = load_readings(args.readings)
    manifest_path = out / "manifest.json"
    old = load_manifest(manifest_path)
    old_files = old.get("files", {}) if old.get("style_id") == args.style else {}

    if args.dry_run:
        # What a build would (re)generate, without the engine: one key per line, with the text sent when an
        # override changes it.
        todo = [j for j in build_jobs(args, content, overrides)
                if not is_up_to_date(old_files.get(j["key"]),
                                     item_hash(j["spoken"], args.style, speed, pause, pause_scale), out)]
        for j in todo:
            print(j["key"] + (f"\t{j['spoken']}" if j["overrides"] else ""))
        print(f"{len(todo)} to generate in {out}", file=sys.stderr)
        return 0

    speakers = []
    try:
        speakers = list_speakers(args.engine)
    except Exception as e:
        print(f"warning: cannot list speakers: {e}", file=sys.stderr)
    manifest = {
        "engine": args.engine,
        "engine_version": engine_version(args.engine),
        "style_id": args.style,
        "speaker_name": speaker_name_for_style(speakers, args.style),
        "speed": args.speed,
        "pause": args.pause,
        "pause_scale": pause_scale,
        "slow": bool(args.slow),
        "created_at": old.get("created_at") if old_files else None,
        "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "files": dict(old_files),
    }
    manifest["created_at"] = manifest["created_at"] or manifest["updated_at"]

    jobs = build_jobs(args, content, overrides)
    todo, skipped = [], 0
    for j in jobs:
        # The hash covers the text sent to the engine: an override regenerates exactly the files it changes,
        # and a file no override touches keeps the hash it had before readings.json existed.
        j["sha256"] = item_hash(j["spoken"], args.style, args.speed, args.pause, pause_scale)
        if is_up_to_date(manifest["files"].get(j["key"]), j["sha256"], out):
            skipped += 1
        else:
            todo.append(j)
    print(f"{len(jobs)} items, {skipped} up to date, {len(todo)} to generate")

    def work(j):
        wav = synthesize_wav(args.engine, args.style, j["spoken"], args.speed, args.pause, pause_scale=pause_scale)
        return j, encode_audio(wav, out / j["rel"])

    done = failed = 0
    start = time.time()
    try:
        with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
            futures = {ex.submit(work, j): j for j in todo}
            for fut in as_completed(futures):
                j = futures[fut]
                try:
                    _, path = fut.result()
                    entry = {"key": j["key"], "path": path.relative_to(out).as_posix(),
                             "text": j["text"], "sha256": j["sha256"]}
                    if j["overrides"]:
                        entry["spoken"] = j["spoken"]
                    entry.update(j["extra"])
                    manifest["files"][j["key"]] = entry
                except Exception as e:
                    failed += 1
                    print(f"ERROR {j['key']}: {e}", file=sys.stderr)
                done += 1
                if done % 25 == 0 or done == len(todo):
                    eta = (time.time() - start) / done * (len(todo) - done)
                    print(f"[{done}/{len(todo)}] failed={failed} ETA {fmt_eta(eta)}")
                    write_manifest(manifest_path, manifest)
    finally:
        write_manifest(manifest_path, manifest)
    if args.slow:
        import make_index  # same folder

        index = make_index.write_slow_index(out, normal_speed(out.parent))
        print(f"wrote {index}")
    print(f"done: generated={done - failed} skipped={skipped} failed={failed}")
    return 1 if failed else 0


def cmd_readings(args) -> int:
    """Each override and the files it changes (normal and slow), so a rerun's scope is known before it starts.
    An override that matches nothing is an error (a typo, or content that changed)."""
    overrides = load_readings(args.readings)
    content = Path(args.content)
    jobs = collect_jobs(content, None, overrides)
    slow_kinds = ("words/", "stories/")
    unused = 0
    for o in sorted(overrides, key=lambda o: o["text"]):
        keys = [j["key"] for j in jobs if o["text"] in j["overrides"]]
        slow = [k for k in keys if k.startswith(slow_kinds)]
        print(f"{o['text']} -> {o['say']}  ({len(keys)} normal, {len(slow)} slow)")
        for k in keys:
            print(f"  {k}" + ("  (+ slow)" if k.startswith(slow_kinds) else ""))
        if not keys:
            unused += 1
            print("  ERROR: matches nothing", file=sys.stderr)
    return 1 if unused else 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Akane offline voice generation")
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp):
        sp.add_argument("--engine", default=DEFAULT_ENGINE,
                        help=f"engine URL (default {DEFAULT_ENGINE}; AivisSpeech: http://127.0.0.1:10101)")

    sp = sub.add_parser("speakers", help="list speakers and style ids")
    common(sp)
    sp.set_defaults(func=cmd_speakers)

    sp = sub.add_parser("samples", help="synthesize test lines for several styles")
    common(sp)
    sp.add_argument("--styles", required=True, help="comma-separated style ids")
    sp.add_argument("--out", required=True)
    sp.add_argument("--speed", type=float, default=DEFAULT_SPEED)
    sp.add_argument("--pause", type=float, default=None, help="postPhonemeLength (seconds)")
    sp.set_defaults(func=cmd_samples)

    sp = sub.add_parser("build", help="generate all audio and manifest.json")
    common(sp)
    sp.add_argument("--style", type=int, required=True)
    sp.add_argument("--out", required=True)
    sp.add_argument("--only", choices=["words", "examples", "stories", "jlpt", "kana"])
    sp.add_argument("--limit", type=int, default=0)
    sp.add_argument("--workers", type=int, default=2)
    sp.add_argument("--speed", type=float, default=None,
                    help=f"speedScale (default {DEFAULT_SPEED}, {SLOW_SPEED} with --slow)")
    sp.add_argument("--pause", type=float, default=None,
                    help=f"postPhonemeLength in seconds (default: the engine's, {SLOW_PAUSE} with --slow)")
    sp.add_argument("--slow", action="store_true",
                    help="slow variant of the words and story sentences, into OUT/slow, with slow/index.json")
    sp.add_argument("--content", default=str(DEFAULT_CONTENT))
    sp.add_argument("--readings", default=str(DEFAULT_READINGS),
                    help="pronunciation overrides (default tools/voice/readings.json)")
    sp.add_argument("--dry-run", action="store_true",
                    help="list the keys a build would generate (no engine needed), then stop")
    sp.set_defaults(func=cmd_build)

    sp = sub.add_parser("readings", help="list each pronunciation override and the files it changes")
    sp.add_argument("--content", default=str(DEFAULT_CONTENT))
    sp.add_argument("--readings", default=str(DEFAULT_READINGS))
    sp.set_defaults(func=cmd_readings)
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except KeyboardInterrupt:
        print("interrupted (re-run to resume)", file=sys.stderr)
        return 130
    except RuntimeError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
