"""Les épisodes (Labo flag `episodes`): the lore told as small paper theatre plays, one arc per real season, written
as JSON in backend/content/episodes/, read at runtime and checked by the content sync, so a broken file stops the
release. Design: docs/superpowers/specs/2026-12-06-episodes-design.md; texts and characters: bible-lore.md.

arcs.json    [{id, season, title_jp, title_reading, title_fr, title_en, line_fr, line_en, episodes: [ids in order]}]
<id>.json    {id, arc, starter, opens, quest, title_jp, title_reading, title_fr, title_en, summary_fr, summary_en,
              words, new_words, scenes: [{id, caption_fr, caption_en, decor, cast, beats}]}

A scene's decor: the sky of `time`, a ground of `ground`, a `weather`, and props drawn by the world
(backend/content/monde/art.json, frontend/public/monde/<art>[-<season>].svg) at `x` per cent of the stage's width and
depth `z` (0 back, 1 middle, 2 front), lit or not, named (a word one can touch) or not. A beat is a `line` (the world's
line format, voiced with the world's keys) and/or `stage` moves played before it, or a `choose` (judged by the
server). The inhabitants are the world's (backend/content/monde/pnj/). Run

    cd backend && .venv/bin/python -m app.content.episodes [--lines]

for the checks, the warnings (register) and every line to have reviewed.
"""
from __future__ import annotations

import hashlib
import json
import sys
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, ValidationError, field_validator, model_validator

from app.content import monde
from app.content.monde import NAME, Line, is_punct
from app.content.schema import ContentError, Segment, _check_reading, _check_slug, _errors_of, _Strict

CONTENT = Path(__file__).resolve().parents[2] / "content"
EPISODES_DIR = CONTENT / "episodes"
MAX_NEW_WORDS = 2
SEASONS = ("printemps", "ete", "automne", "hiver")
SEASON_START = {"printemps": 3, "ete": 6, "automne": 9, "hiver": 12}  # the month a season begins (Paris)
POSES = ("joie", "triste", "surpris")
SIDES = Literal["w", "e"]


class Name(_Strict):
    """What a prop is called when one touches it: a word of Akane (`seg` with its `s`)."""
    seg: list[Segment] = Field(min_length=1)
    fr: str = Field(min_length=1, max_length=80)
    en: str = Field(min_length=1, max_length=80)


class Prop(_Strict):
    id: str
    art: str
    x: float = Field(ge=-10, le=110)
    z: int = Field(default=0, ge=0, le=2)
    scale: float = Field(default=1.0, ge=0.3, le=3.0)
    flip: bool = False
    lit: bool = True  # its lights glow at dusk and night (a prop without lights ignores it)
    name: Name | None = None

    _id = field_validator("id")(_check_slug)


class Decor(_Strict):
    time: Literal["matin", "jour", "soir", "nuit"]
    season: Literal["printemps", "ete", "automne", "hiver"]
    weather: Literal["clair", "neige"] = "clair"
    ground: Literal["neige", "herbe", "terre", "paves"] = "terre"
    props: list[Prop] = Field(default_factory=list, max_length=16)


class Actor(_Strict):
    who: str
    x: float = Field(ge=0, le=100)
    facing: SIDES = "e"


class Move(_Strict):
    """A move of the stage, played before the beat's line: an inhabitant enters (from a side), walks to `x`, turns,
    leaves (to a side); or a prop's lights go on or off."""
    who: str | None = None
    enter: SIDES | None = None
    exit: SIDES | None = None
    x: float | None = Field(default=None, ge=0, le=100)
    facing: SIDES | None = None
    prop: str | None = None
    lit: bool | None = None

    @model_validator(mode="after")
    def _one(self):
        if (self.who is None) == (self.prop is None):
            raise ValueError("a move names an inhabitant (who) or a prop (prop), one of them")
        if self.prop is not None and (self.lit is None or any(v is not None for v in (self.enter, self.exit, self.x, self.facing))):
            raise ValueError(f"a move of prop {self.prop!r} only sets lit")
        if self.who is not None:
            if self.lit is not None:
                raise ValueError(f"a move of {self.who!r} has no lit")
            if self.enter and self.exit:
                raise ValueError(f"a move of {self.who!r} enters or exits, not both")
            if self.enter and self.x is None:
                raise ValueError(f"{self.who!r} enters: say where it stops (x)")
            if not (self.enter or self.exit or self.x is not None or self.facing):
                raise ValueError(f"a move of {self.who!r} does nothing")
        return self


class Option(_Strict):
    id: str
    seg: list[Segment] = Field(min_length=1)
    fr: str = Field(min_length=1, max_length=200)
    en: str = Field(min_length=1, max_length=200)
    ok: bool = False
    reply: list[Line] = Field(min_length=1, max_length=3)

    _id = field_validator("id")(_check_slug)


class Choose(_Strict):
    prompt: Line | None = None
    options: list[Option] = Field(min_length=2, max_length=3)

    @model_validator(mode="after")
    def _right(self):
        if not any(o.ok for o in self.options):
            raise ValueError("a choice needs a right option")
        if len({o.id for o in self.options}) != len(self.options):
            raise ValueError("duplicate option id")
        return self


class Beat(_Strict):
    id: str | None = None
    stage: list[Move] = Field(default_factory=list)
    line: Line | None = None
    choose: Choose | None = None

    @model_validator(mode="after")
    def _shape(self):
        if self.line is not None and self.choose is not None:
            raise ValueError("a beat is a line or a choice, not both")
        if self.line is None and self.choose is None and not self.stage:
            raise ValueError("an empty beat")
        if self.choose is not None and not self.id:
            raise ValueError("a choice needs an id (its answers are posted to it)")
        if self.id is not None:
            _check_slug(self.id)
        if self.line is not None and self.line.pose is not None and self.line.pose not in POSES:
            raise ValueError(f"pose {self.line.pose!r}: one of {POSES}")
        return self


class Scene(_Strict):
    id: str
    caption_fr: str = Field(min_length=1, max_length=160)
    caption_en: str = Field(min_length=1, max_length=160)
    decor: Decor
    cast: list[Actor] = Field(default_factory=list)
    beats: list[Beat] = Field(min_length=1)

    _id = field_validator("id")(_check_slug)


class Episode(_Strict):
    id: str
    arc: str
    starter: bool = False  # the first of its arc: open without the words' coverage (everything is glossed)
    opens: str | None = None  # "MM-DD": not begun before this day of its season (the New Year's episode)
    quest: str | None = None  # the world's quest that carries the arc on (backend/content/monde/quetes/)
    title_jp: str
    title_reading: str
    title_fr: str
    title_en: str
    summary_fr: str = Field(min_length=1, max_length=300)
    summary_en: str = Field(min_length=1, max_length=300)
    words: list[str] = Field(default_factory=list)
    new_words: list[str] = Field(default_factory=list)
    scenes: list[Scene] = Field(min_length=1, max_length=5)

    _id = field_validator("id")(_check_slug)
    _reading = field_validator("title_reading")(_check_reading)

    @field_validator("opens")
    @classmethod
    def _opens(cls, v):
        if v is not None:
            from datetime import date

            try:
                date(2024, int(v[:2]), int(v[3:]))
            except (ValueError, IndexError) as e:
                raise ValueError(f"opens: MM-DD, not {v!r}") from e
            if len(v) != 5 or v[2] != "-":
                raise ValueError(f"opens: MM-DD, not {v!r}")
        return v

    def beats(self):
        """(scene, beat) in playing order."""
        return [(s, b) for s in self.scenes for b in s.beats]

    def choice(self, beat_id: str) -> Choose | None:
        return next((b.choose for _, b in self.beats() if b.id == beat_id and b.choose), None)

    def lines(self) -> list[Line]:
        out = []
        for _, b in self.beats():
            if b.line:
                out.append(b.line)
            if b.choose:
                out += ([b.choose.prompt] if b.choose.prompt else []) + [r for o in b.choose.options for r in o.reply]
        return out

    def segments(self) -> list[Segment]:
        out = [s for line in self.lines() for s in line.seg]
        out += [s for _, b in self.beats() if b.choose for o in b.choose.options for s in o.seg]
        out += [s for sc in self.scenes for p in sc.decor.props if p.name for s in p.name.seg]
        return out

    def known_words(self) -> list[str]:
        return [w for w in self.words if not w.endswith("*")]


class Arc(_Strict):
    id: str
    season: Literal["printemps", "ete", "automne", "hiver"]
    title_jp: str
    title_reading: str
    title_fr: str
    title_en: str
    line_fr: str = Field(min_length=1, max_length=200)
    line_en: str = Field(min_length=1, max_length=200)
    episodes: list[str] = Field(min_length=1, max_length=6)

    _id = field_validator("id")(_check_slug)
    _reading = field_validator("title_reading")(_check_reading)


class Library(_Strict):
    arcs: list[Arc]
    episodes: dict[str, Episode]
    version: str

    def arc(self, arc_id: str) -> Arc | None:
        return next((a for a in self.arcs if a.id == arc_id), None)

    def previous(self, ep: Episode) -> Episode | None:
        arc = self.arc(ep.arc)
        i = arc.episodes.index(ep.id)
        return self.episodes[arc.episodes[i - 1]] if i > 0 else None

    def number(self, ep: Episode) -> int:
        return self.arc(ep.arc).episodes.index(ep.id) + 1


# ---------------------------------------------------------------- checks


def check_episode(ep: Episode, earlier_new: set[str], npcs: dict, art: dict, quests: set[str] | None,
                  vocab: dict | None, pack: set[str] | None) -> list[str]:
    """The checks of one episode. `earlier_new`: the new words of the arc's earlier episodes (met, glossed: they may
    come back); `npcs`: the world's inhabitants; `art`: the world's art.json; `quests`: the world's quest ids."""
    where = f"episode [{ep.id}]"
    errors: list[str] = []
    if len(ep.new_words) > MAX_NEW_WORDS:
        errors.append(f"{where}: {len(ep.new_words)} new_words, {MAX_NEW_WORDS} at most")
    if pack is not None:
        for w in ep.new_words:
            if w not in pack:
                errors.append(f"{where}: new word {w!r} is not in the `monde` pack (backend/content/packs/monde.json)")
    if ep.quest is not None and quests is not None and ep.quest not in quests:
        errors.append(f"{where}: unknown quest {ep.quest!r} of the world")
    if vocab is not None:
        for w in ep.known_words():
            if w not in vocab:
                errors.append(f"{where}: words names an unknown word {w!r}")
            elif pack is not None and w in pack and w not in earlier_new:
                errors.append(f"{where}: {w!r} is a word of the `monde` pack: it goes in new_words")
        declared = set(ep.known_words()) | set(ep.new_words) | earlier_new
        for seg in ep.segments():
            if seg.s and seg.s not in vocab:
                errors.append(f"{where}: segment {seg.t!r}: unknown word {seg.s!r}")
            elif seg.s and seg.s not in declared:
                errors.append(f"{where}: segment {seg.t!r}: word {seg.s!r} not declared in words or new_words")
    for seg in ep.segments():
        if not seg.s and not seg.g and not is_punct(seg.t) and NAME not in seg.t:
            errors.append(f"{where}: segment {seg.t!r} is neither a word (s) nor glossed (g): an undeclared word")
    beat_ids: set[str] = set()
    for sc in ep.scenes:
        sw = f"{where} scene [{sc.id}]"
        prop_ids: set[str] = set()
        for p in sc.decor.props:
            if p.id in prop_ids:
                errors.append(f"{sw}: duplicate prop {p.id!r}")
            prop_ids.add(p.id)
            meta = art.get(p.art)
            if meta is None or p.art.startswith(("obj:", "room:")) or "parts" in meta:
                errors.append(f"{sw}: prop {p.id!r}: unknown decor art {p.art!r} (backend/content/monde/art.json)")
        on_stage: set[str] = set()
        for a in sc.cast:
            if a.who not in npcs:
                errors.append(f"{sw}: unknown inhabitant {a.who!r}")
            if a.who in on_stage:
                errors.append(f"{sw}: {a.who!r} is twice in the cast")
            on_stage.add(a.who)
        for i, b in enumerate(sc.beats):
            bw = f"{sw} beat {b.id or i}"
            if b.id:
                if b.id in beat_ids:
                    errors.append(f"{where}: duplicate beat id {b.id!r}")
                beat_ids.add(b.id)
            for m in b.stage:
                if m.prop is not None:
                    if m.prop not in prop_ids:
                        errors.append(f"{bw}: unknown prop {m.prop!r} in this scene")
                    continue
                if m.who not in npcs:
                    errors.append(f"{bw}: unknown inhabitant {m.who!r}")
                elif m.enter:
                    if m.who in on_stage:
                        errors.append(f"{bw}: {m.who!r} enters but is already on stage")
                    on_stage.add(m.who)
                elif m.who not in on_stage:
                    errors.append(f"{bw}: {m.who!r} is not on stage (enter first)")
                elif m.exit:
                    on_stage.discard(m.who)
            lines = [b.line] if b.line else []
            if b.choose:
                lines += ([b.choose.prompt] if b.choose.prompt else []) + [r for o in b.choose.options for r in o.reply]
            for line in lines:
                if line.who not in npcs:
                    errors.append(f"{bw}: a line of an unknown inhabitant {line.who!r}")
                elif line.who not in on_stage:
                    errors.append(f"{bw}: {line.who!r} speaks but is not on stage")
    return errors


POLITE = monde.POLITE
SET_PHRASES = monde.SET_PHRASES


def warnings(lib: Library, npcs: dict) -> list[str]:
    """A line out of its speaker's register (bible-lore.md section 10), never blocking: a familiar or curt
    inhabitant saying です・ます outside a quote or a set phrase, a polite one without them in a long line."""
    import re

    out = []
    for ep in lib.episodes.values():
        for line in ep.lines():
            npc = npcs.get(line.who)
            if npc is None:
                continue
            text = "".join(s.t for s in line.seg)
            plain = re.sub(r"「[^」]*」", "", text)
            for phrase in SET_PHRASES:
                plain = plain.replace(phrase, "")
            polite = any(p in plain for p in POLITE)
            if npc.speech in ("familier", "bref") and polite:
                out.append(f"episode [{ep.id}]: {npc.id} ({npc.speech}) says something polite: {text}")
            courteous = polite or any(p in text for p in ("どうぞ", "ください", "ございます"))
            if npc.speech == "poli" and not courteous and len(plain) > 12:
                out.append(f"episode [{ep.id}]: {npc.id} (poli) says a long line without です・ます: {text}")
    return out


# ---------------------------------------------------------------- loading


def _read(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ContentError(f"episodes: cannot read {path}: {e}") from e


def _model(cls, data, label):
    try:
        return cls.model_validate(data)
    except ValidationError as e:
        raise ContentError(f"episodes {label}: {_errors_of(e)}") from e


def load(directory: Path = EPISODES_DIR, world: monde.Monde | None = None, word_slugs=None,
         pack_slugs: set[str] | None = None) -> Library:
    """Read and check every arc and episode. `world`: the world (its inhabitants, art and quests); `word_slugs`
    (a set or a dict slug -> (jp, reading)) and `pack_slugs` (the `monde` pack's): without them (at runtime) the word
    checks are skipped, the sync did them at the release."""
    directory = Path(directory)
    world = world or monde.content()
    vocab = None
    if word_slugs is not None:
        vocab = word_slugs if isinstance(word_slugs, dict) else {s: ("", "") for s in word_slugs}
    arcs = [_model(Arc, a, f"arcs.json[{i}]") for i, a in enumerate(_read(directory / "arcs.json"))]
    episodes: dict[str, Episode] = {}
    for path in sorted(directory.glob("*.json")):
        if path.name == "arcs.json" or path.name.startswith("_"):
            continue
        ep = _model(Episode, _read(path), path.name)
        if ep.id != path.stem:
            raise ContentError(f"episodes {path.name}: id {ep.id!r} differs from the file name")
        episodes[ep.id] = ep
    errors: list[str] = []
    seen_arcs: set[str] = set()
    listed: dict[str, str] = {}
    for arc in arcs:
        if arc.id in seen_arcs:
            errors.append(f"episodes arcs.json: duplicate arc {arc.id!r}")
        seen_arcs.add(arc.id)
        for e in arc.episodes:
            if e not in episodes:
                errors.append(f"episodes arc [{arc.id}]: unknown episode {e!r}")
            elif e in listed:
                errors.append(f"episodes arc [{arc.id}]: {e!r} is already in arc {listed[e]!r}")
            else:
                listed[e] = arc.id
                if episodes[e].arc != arc.id:
                    errors.append(f"episode [{e}]: its arc is {episodes[e].arc!r}, listed in {arc.id!r}")
    for e in episodes:
        if e not in listed:
            errors.append(f"episode [{e}]: in no arc of arcs.json")
    quests = set(world.quests)
    for arc in arcs:
        earlier: set[str] = set()
        for i, e in enumerate(arc.episodes):
            ep = episodes.get(e)
            if ep is None:
                continue
            if ep.starter and i != 0:
                errors.append(f"episode [{e}]: only the first of an arc is a starter")
            errors += check_episode(ep, earlier, world.npcs, world.art, quests, vocab, pack_slugs)
            earlier |= set(ep.new_words)
    if errors:
        raise ContentError("\n".join(errors))
    digest = hashlib.sha256()
    for path in sorted(directory.glob("*.json")):
        digest.update(path.read_bytes())
    return Library(arcs=arcs, episodes=episodes, version=digest.hexdigest()[:12])


@lru_cache(maxsize=1)
def content() -> Library:
    return load()


def main(argv=None) -> int:
    """The checks with the warnings, then (--lines) every line to have reviewed."""
    from app.content.monde_check import vocab as vocab_of
    from app.content.packs import load_packs
    from app.content.schema import load_words

    argv = sys.argv[1:] if argv is None else argv
    words = load_words(CONTENT / "words")
    packs = load_packs(CONTENT / "packs", {w.slug for w in words}, {w.freq_rank for w in words})
    known, pack = vocab_of(words, packs)
    try:
        world = monde.load(CONTENT / "monde", known, pack)
        lib = load(EPISODES_DIR, world, known, pack)
    except ContentError as e:
        print("episodes-check: errors\n  " + str(e).replace("\n", "\n  "))
        return 1
    warns = warnings(lib, world.npcs)
    for w in warns:
        print(f"warning: {w}")
    n = sum(len(ep.lines()) for ep in lib.episodes.values())
    print(f"episodes-check: ok, {len(lib.arcs)} arcs, {len(lib.episodes)} episodes, {n} lines, {len(warns)} warnings")
    if "--lines" in argv:
        for ep in lib.episodes.values():
            for line in ep.lines():
                print(f"{ep.id}\t{line.who}\t{''.join(s.t for s in line.seg)}\t{line.fr}")
            for _, b in ep.beats():
                if b.choose:
                    for o in b.choose.options:
                        print(f"{ep.id}\t(choix {'juste' if o.ok else 'faux'})\t{''.join(s.t for s in o.seg)}\t{o.fr}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
