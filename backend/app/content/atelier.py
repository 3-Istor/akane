"""L'atelier des composants: backend/content/kanji/atelier.json and atelier-notes.json, read at runtime.

- atelier.json, built by tools/kanji/build_atelier.py (never edited by hand): the path, the components of the kanji of
  Akane's words in at least three of them, most kanji first, in paliers of ten, each with its kanji and the kanji
  where it is the sound element.
- atelier-notes.json, written by hand: the components set aside (single strokes, shapes) with the reason, and per
  component its full form (`from`, 水 for 氵), a short origin when the picture is genuinely telling, honest traps
  (`sound`: there for its sound; `drift`: the meaning drifted or it is a mere shape; `lookalike`: a component it is
  mistaken for), the kanji whose meaning follows it (`clear`) or does not (`opaque`), and an original memory trick
  on its shape and keyword (`trick_fr`/`trick_en`, shown as an "astuce", never as its history).
- atelier-stories.json, written by hand: per kanji of the lessons, one short original story tying its components'
  keywords (meanings.json) to its meaning (the component analysis method), shown as an "astuce".

Validated by the content sync (a stale atelier.json stops a release); design:
docs/superpowers/specs/2026-12-06-atelier-composants-design.md.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from app.content import kanji as kanji_content
from app.content.schema import EM_DASH, ContentError

DIR = kanji_content.KANJI_DIR
PATH_FILE = DIR / "atelier.json"
NOTES_FILE = DIR / "atelier-notes.json"
STORIES_FILE = DIR / "atelier-stories.json"
MAX_STORY = 220
TRAP_KINDS = ("sound", "drift", "lookalike")
MAX_TEXT = 280
NOTE_KEYS = {"from", "origin_fr", "origin_en", "trick_fr", "trick_en", "traps", "clear", "opaque"}


@dataclass
class Atelier:
    paliers: list[list[str]]
    components: dict[str, dict]  # c -> {kanji, phon}
    notes: dict[str, dict]
    aside: dict[str, dict]
    stories: dict[str, dict]  # kanji -> {fr, en}

    def palier_of(self, c: str) -> int | None:
        for n, p in enumerate(self.paliers):
            if c in p:
                return n + 1
        return None

    @property
    def order(self) -> list[str]:
        return [c for p in self.paliers for c in p]


def expected(kanji: dict, aside: set[str], min_kanji: int, size: int) -> dict:
    """What tools/kanji/build_atelier.py writes, computed again (the same rule, kept here so the app needs no tool)."""
    order = {c: n for n, c in enumerate(kanji)}
    found: dict[str, dict] = {}
    for ch, k in kanji.items():
        for comp in k.get("components", []):
            e = found.setdefault(comp["c"], {"kanji": [], "phon": []})
            if ch not in e["kanji"]:
                e["kanji"].append(ch)
                if comp.get("phon"):
                    e["phon"].append(ch)
    kept = [c for c, e in found.items() if len(e["kanji"]) >= min_kanji and c not in aside]
    kept.sort(key=lambda c: (-len(found[c]["kanji"]), order[found[c]["kanji"][0]], c))
    return {
        "min_kanji": min_kanji, "palier_size": size,
        "paliers": [{"n": i // size + 1, "components": kept[i:i + size]} for i in range(0, len(kept), size)],
        "components": {c: found[c] for c in kept},
    }


def _text(errors: list[str], label: str, entry: dict, field: str, required: bool = False) -> None:
    fr, en = entry.get(f"{field}_fr"), entry.get(f"{field}_en")
    if fr is None and en is None and not required:
        return
    for lang, text in (("fr", fr), ("en", en)):
        if not isinstance(text, str) or not text.strip() or len(text) > MAX_TEXT:
            errors.append(f"{label}: {field}_{lang} of 1 to {MAX_TEXT} characters (both languages or none)")
        elif EM_DASH in text:
            errors.append(f"{label}: em dash in {field}_{lang}")


def validate(path: dict, notes: dict, kc: kanji_content.KanjiContent, stories: dict | None = None) -> Atelier:
    errors: list[str] = []
    aside = notes.get("aside", {})
    comps = notes.get("components", {})
    if not isinstance(aside, dict) or not isinstance(comps, dict):
        raise ContentError("atelier: notes need `aside` and `components` objects")
    for c, why in aside.items():
        _text(errors, f"atelier aside [{c}]", {"why_fr": why.get("fr"), "why_en": why.get("en")}, "why", True)
    want = expected(kc.kanji, set(aside), path.get("min_kanji", 3), path.get("palier_size", 10))
    if path != want:
        errors.append("atelier: atelier.json is stale, run python3 tools/kanji/build_atelier.py")
    known = want["components"]
    for c, note in comps.items():
        label = f"atelier [{c}]"
        if c not in known:
            errors.append(f"{label}: not a component of the path")
            continue
        if set(note) - NOTE_KEYS:
            errors.append(f"{label}: unknown keys {sorted(set(note) - NOTE_KEYS)}")
        if "from" in note and (not isinstance(note["from"], str) or len(note["from"]) != 1):
            errors.append(f"{label}: `from` is one character")
        _text(errors, label, note, "origin")
        _text(errors, label, note, "trick")
        for n, trap in enumerate(note.get("traps", [])):
            tl = f"{label} trap {n}"
            if trap.get("kind") not in TRAP_KINDS:
                errors.append(f"{tl}: kind among {', '.join(TRAP_KINDS)}")
            if "with" in trap and (not isinstance(trap["with"], str) or len(trap["with"]) != 1):
                errors.append(f"{tl}: `with` is one character")
            _text(errors, tl, {"t_fr": trap.get("fr"), "t_en": trap.get("en")}, "t", True)
        clear, opaque = note.get("clear", []), note.get("opaque", [])
        for ch in clear + opaque:
            if ch not in known[c]["kanji"]:
                errors.append(f"{label}: {ch} is not one of its kanji")
        if set(clear) & set(opaque):
            errors.append(f"{label}: a kanji both clear and opaque")
        if not note.get("origin_fr") and not note.get("traps") and not note.get("trick_fr"):
            errors.append(f"{label}: a note needs an origin, a trick or a trap")
    path_kanji = {ch for e in known.values() for ch in e["kanji"]}
    told = (stories or {}).get("kanji", {})
    for ch, story in told.items():
        label = f"atelier story [{ch}]"
        if ch not in path_kanji:
            errors.append(f"{label}: not a kanji of the path")
        if set(story) != {"fr", "en"}:
            errors.append(f"{label}: exactly `fr` and `en`")
            continue
        for lang in ("fr", "en"):
            text = story[lang]
            if not isinstance(text, str) or not text.strip() or len(text) > MAX_STORY:
                errors.append(f"{label}: {lang} of 1 to {MAX_STORY} characters")
            elif EM_DASH in text:
                errors.append(f"{label}: em dash in {lang}")
            elif ch not in text and not any(p["c"] in text for p in kc.kanji.get(ch, {}).get("components", [])):
                errors.append(f"{label}: {lang} names none of its parts")
    if errors:
        raise ContentError("\n".join(errors))
    return Atelier(paliers=[p["components"] for p in want["paliers"]], components=known, notes=comps, aside=aside,
                   stories=told)


def load(path_file: Path = PATH_FILE, notes_file: Path = NOTES_FILE,
         kc: kanji_content.KanjiContent | None = None, stories_file: Path | None = None) -> Atelier:
    stories_file = stories_file or Path(path_file).with_name(STORIES_FILE.name)
    try:
        path = json.loads(Path(path_file).read_text(encoding="utf-8"))
        notes = json.loads(Path(notes_file).read_text(encoding="utf-8"))
        stories = json.loads(stories_file.read_text(encoding="utf-8")) if stories_file.exists() else {}
    except (OSError, ValueError) as e:
        raise ContentError(f"atelier: cannot read {path_file}, {notes_file} or {stories_file}: {e}") from e
    return validate(path, notes, kc or kanji_content.content(), stories)


@lru_cache(maxsize=1)
def content() -> Atelier:
    return load()
