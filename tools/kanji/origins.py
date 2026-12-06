"""Fetch the raw etymologies of Akane's kanji and words from Wiktionary, through the Wiktextract JSON of kaikki.org.

Offline tool, never run by the app. Standard library only.

Source: the English Wiktionary (https://en.wiktionary.org, CC BY-SA 4.0), extracted by Wiktextract and published at
https://kaikki.org. For each kanji of `backend/content/kanji/kanji.json` it reads the Chinese entry of the character
("Glyph origin": pictogram, ideogram, compound ideogram 會意, phono-semantic compound 形聲), the Japanese entry (the
kyūjitai form of a shinjitai, or the origin of a kokuji such as 働) and, when the Chinese entry is a redirect or
missing, the Chinese entry of the traditional form. For each word of `backend/content/words/` written with a kanji it
reads the etymologies of its Japanese entry.

Downloads are cached in `tools/kanji/.origins-cache/` (git-ignored): a rerun reads the cache and fetches only what
is missing, one request at a time with a pause between two (`--delay`). The raw extracts, with the Wiktionary page of
each, are written to `tools/kanji/origins-raw.json`: what `backend/content/kanji/origins.json` is written from, by
hand (see tools/kanji/README.md).

    python3 -I tools/kanji/origins.py              # fetch what is missing, write origins-raw.json
    python3 -I tools/kanji/origins.py --offline    # rewrite origins-raw.json from the cache only
    python3 -I tools/kanji/origins.py --show 先     # print what the cache holds for a kanji or a word
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KANJI_JSON = ROOT / "backend" / "content" / "kanji" / "kanji.json"
WORDS_DIR = ROOT / "backend" / "content" / "words"
CACHE = Path(__file__).resolve().parent / ".origins-cache"
OUT = Path(__file__).resolve().parent / "origins-raw.json"
BASE = "https://kaikki.org/dictionary"
USER_AGENT = "akane-origins/1.0 (offline etymology extract; one request at a time)"
MAX_TEXT = 900  # characters kept of each raw text: the glyph origin comes first, the rest is Old Chinese lore


def is_kanji(ch: str) -> bool:
    return "一" <= ch <= "鿿" or "㐀" <= ch <= "䶿"


def kaikki_url(lang: str, word: str) -> str:
    parts = [word[0], word[:2], word]
    return f"{BASE}/{lang}/meaning/" + "/".join(urllib.parse.quote(p) for p in parts) + ".jsonl"


def wiktionary_url(word: str, lang: str) -> str:
    return f"https://en.wiktionary.org/wiki/{urllib.parse.quote(word)}#{lang}"


class Fetcher:
    def __init__(self, delay: float, offline: bool):
        self.delay = delay
        self.offline = offline
        self.fetched = 0

    def get(self, lang: str, word: str) -> list[dict]:
        """The entries of `word` in `lang`, [] when kaikki has none. Cached on disk (a miss is cached too)."""
        key = hashlib.sha1(f"{lang}/{word}".encode()).hexdigest()[:16]
        path = CACHE / lang / f"{key}.jsonl"
        if not path.exists():
            if self.offline:
                return []
            url = kaikki_url(lang, word)
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            body = b""
            for attempt in range(3):
                try:
                    with urllib.request.urlopen(req, timeout=30) as r:
                        body = r.read()
                    break
                except urllib.error.HTTPError as e:
                    if e.code == 404:
                        break
                    time.sleep(5 * (attempt + 1))
                except (urllib.error.URLError, TimeoutError):
                    time.sleep(5 * (attempt + 1))
            else:
                raise SystemExit(f"could not fetch {url}; rerun later, the cache keeps what was fetched")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(body)
            self.fetched += 1
            time.sleep(self.delay)
        out = []
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("{"):
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
        return out


def _texts(entries: list[dict], pos: str | None = None) -> list[str]:
    seen, out = set(), []
    for e in entries:
        if pos and e.get("pos") != pos:
            continue
        t = (e.get("etymology_text") or "").strip()
        if t and t not in seen:
            seen.add(t)
            out.append(t[:MAX_TEXT])
    return out


def _kyujitai(ja: list[dict]) -> str | None:
    for e in ja:
        for f in e.get("forms") or []:
            if "kyūjitai" in (f.get("tags") or []) and f.get("form"):
                return f["form"]
    return None


def _variant(ch: str, ja: list[dict], zh: list[dict], tr: list[dict]) -> str | None:
    for e in ja:
        for f in e.get("forms") or []:
            if "kyūjitai" in (f.get("tags") or []) and f.get("form") and f["form"] != ch:
                return f["form"]
    for e in zh:
        for r in e.get("redirects") or []:
            if r != ch and len(r) == 1:
                return r
    for t in _texts(ja) + _texts(tr):
        m = re.match(r"(?:Simplified|Shinjitai form|Variant) (?:from|of) (\S)", t)
        if m and m.group(1) != ch:
            return m.group(1)
    return None


def kanji_origin(f: Fetcher, ch: str) -> dict:
    zh, ja = f.get("Chinese", ch), f.get("Japanese", ch)
    rec: dict = {"src": wiktionary_url(ch, "Chinese")}
    zh_texts = _texts(zh)
    # The Translingual entry only helps to find the traditional form of a character the others do not explain.
    tr = f.get("Translingual", ch) if not zh_texts and not _variant(ch, ja, zh, []) else []
    variant = _variant(ch, ja, zh, tr)
    if variant:
        rec["variant"] = variant
        if not zh_texts:
            zh_texts = _texts(f.get("Chinese", variant))
            rec["src"] = wiktionary_url(variant, "Chinese")
        elif _kyujitai(ja) == variant:
            # A shinjitai (駅): its own Chinese entry may only say it is Japanese; the old form (驛) tells the story.
            old = _texts(f.get("Chinese", variant))
            if old:
                rec["zh_variant"] = old[:1]
                rec["variant_src"] = wiktionary_url(variant, "Chinese")
    if zh_texts:
        rec["zh"] = zh_texts[:1]
    ja_char = _texts(ja, "character")
    if ja_char:
        rec["ja"] = ja_char[:1]
        rec["ja_src"] = wiktionary_url(ch, "Japanese")
    tr_texts = _texts(tr)
    if tr_texts:
        rec["tr"] = tr_texts[:1]
    return rec


def word_origin(f: Fetcher, jp: str) -> dict:
    entries = f.get("Japanese", jp)
    rec: dict = {"src": wiktionary_url(jp, "Japanese")}
    texts = _texts(entries)
    if texts:
        rec["ja"] = texts[:3]
    return rec


def load_targets() -> tuple[list[str], list[dict]]:
    kanji = list(json.loads(KANJI_JSON.read_text(encoding="utf-8"))["kanji"])
    words = []
    for p in sorted(WORDS_DIR.glob("*.json")):
        words += json.loads(p.read_text(encoding="utf-8"))
    words = [w for w in words if any(is_kanji(c) for c in w["jp"])]
    return kanji, words


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--delay", type=float, default=0.4, help="seconds between two downloads (default 0.4)")
    ap.add_argument("--offline", action="store_true", help="use the cache only")
    ap.add_argument("--show", help="print the raw record of a kanji or a word")
    args = ap.parse_args(argv)
    f = Fetcher(args.delay, args.offline or bool(args.show))
    if args.show:
        rec = kanji_origin(f, args.show) if len(args.show) == 1 else word_origin(f, args.show)
        print(json.dumps(rec, ensure_ascii=False, indent=1))
        return 0
    kanji, words = load_targets()
    out: dict = {
        "source": "Wiktionary (en), CC BY-SA 4.0, via Wiktextract / kaikki.org",
        "kanji": {},
        "words": {},
    }
    for i, ch in enumerate(kanji, 1):
        out["kanji"][ch] = kanji_origin(f, ch)
        if i % 50 == 0:
            print(f"kanji {i}/{len(kanji)} ({f.fetched} fetched)", file=sys.stderr, flush=True)
    for i, w in enumerate(words, 1):
        rec = word_origin(f, w["jp"])
        if rec.get("ja"):  # a word Wiktionary says nothing about is left out
            out["words"][w["slug"]] = {"jp": w["jp"], **rec}
        if i % 50 == 0:
            print(f"words {i}/{len(words)} ({f.fetched} fetched)", file=sys.stderr, flush=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=0, sort_keys=False) + "\n", encoding="utf-8")
    nk = sum(1 for r in out["kanji"].values() if r.get("zh") or r.get("ja"))
    nw = len(out["words"])
    print(f"{OUT.relative_to(ROOT)}: {nk}/{len(kanji)} kanji and {nw}/{len(words)} words with a text", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
