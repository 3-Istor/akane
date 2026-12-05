"""Le monde d'Akane (Labo flag `monde`): zones, inhabitants and quests written as JSON in backend/content/monde/,
read at runtime and checked by the content sync, so a broken file stops the release.

zones/<id>.json  {id, name_jp/fr/en, district, legend {char: material}, ground [rows], props [{id, art, x, y, solid?,
                  flip?, name_jp/fr/en?}], npcs [{npc, x, y, facing, quest?}], places [{id, x, y, name_*}], exits [],
                  spawn {x, y, facing}, ambience {wind, particles}}
pnj/<id>.json    {id, name_*, art, register, tics, idle [{when, line}]}
quetes/<id>.json {id, kind, starter, title_*, giver, zone, steps [talk {lines} | choose {prompt, options}]}
art.json         written by tools/art/monde/build.py: each drawing's size, anchor, seasons, sway and lights.

A line is {who, seg: [{t, r?, g?, ge?, s?}], fr, en} (the story segments). `{name}` in a segment or a translation is
the player's public name, filled in by the browser. Design: docs/superpowers/specs/2026-12-05-monde.md.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, ValidationError, field_validator, model_validator

from app.content.schema import ContentError, Segment, _check_slug, _errors_of, _Strict

MONDE_DIR = Path(__file__).resolve().parents[2] / "content" / "monde"
MATERIALS = {"herbe", "gravier", "paves", "marches", "eau", "planches", "bois"}
WALKABLE = {"herbe", "gravier", "paves", "marches", "planches"}
DAYPARTS = {"matin", "jour", "soir", "nuit"}
SEASONS = {"printemps", "ete", "automne", "hiver"}
FACINGS = Literal["n", "s", "e", "w"]
MAX_SIDE = 80


def _half(v: float) -> float:
    if v * 2 != int(v * 2):
        raise ValueError("a position is a whole or half tile")
    return v


class Line(_Strict):
    who: str
    seg: list[Segment] = Field(min_length=1)
    fr: str = Field(min_length=1, max_length=200)
    en: str = Field(min_length=1, max_length=200)
    pose: str | None = None


class When(_Strict):
    daypart_in: list[Literal["matin", "jour", "soir", "nuit"]] | None = None
    season_in: list[Literal["printemps", "ete", "automne", "hiver"]] | None = None


class Idle(_Strict):
    when: When = Field(default_factory=When)
    line: Line


class Npc(_Strict):
    id: str
    name_jp: str
    name_fr: str
    name_en: str
    art: str
    speech: Literal["familier", "poli", "bref"] = Field(alias="register")  # "register" shadows a pydantic name
    tics: list[str] = Field(default_factory=list)
    idle: list[Idle] = Field(min_length=1)

    _id = field_validator("id")(_check_slug)


class Option(_Strict):
    id: str
    seg: list[Segment] = Field(min_length=1)
    fr: str = Field(min_length=1, max_length=200)
    en: str = Field(min_length=1, max_length=200)
    ok: bool
    reply: list[Line] = Field(min_length=1)

    _id = field_validator("id")(_check_slug)


class Step(_Strict):
    id: str
    type: Literal["talk", "choose"]
    npc: str
    lines: list[Line] | None = None
    prompt: list[Line] | None = None
    options: list[Option] | None = None

    _id = field_validator("id")(_check_slug)

    @model_validator(mode="after")
    def _shape(self):
        if self.type == "talk" and (not self.lines or self.prompt or self.options):
            raise ValueError(f"talk step {self.id!r}: lines only")
        if self.type == "choose":
            if not self.prompt or not self.options or self.lines:
                raise ValueError(f"choose step {self.id!r}: prompt and options")
            if not 2 <= len(self.options) <= 4:
                raise ValueError(f"choose step {self.id!r}: 2 to 4 options")
            if not any(o.ok for o in self.options):
                raise ValueError(f"choose step {self.id!r}: no right option")
            if len({o.id for o in self.options}) != len(self.options):
                raise ValueError(f"choose step {self.id!r}: duplicate option id")
        return self


class Quest(_Strict):
    id: str
    kind: Literal["main", "daily", "side"]
    starter: bool = False
    title_jp: str
    title_fr: str
    title_en: str
    giver: str
    zone: str
    steps: list[Step] = Field(min_length=1)

    _id = field_validator("id")(_check_slug)

    def step(self, step_id: str) -> Step | None:
        return next((s for s in self.steps if s.id == step_id), None)


class Prop(_Strict):
    id: str
    art: str
    x: float
    y: float
    solid: bool | list[tuple[int, int]] = True
    flip: bool = False
    name_jp: str | None = None
    name_fr: str | None = None
    name_en: str | None = None

    _id = field_validator("id")(_check_slug)
    _x = field_validator("x", "y")(_half)

    def solid_tiles(self) -> list[tuple[int, int]]:
        if self.solid is True:
            return [(int(self.x), int(self.y))]
        if self.solid is False:
            return []
        return [tuple(t) for t in self.solid]


class NpcAt(_Strict):
    npc: str
    x: int
    y: int
    facing: FACINGS = "s"
    quest: str | None = None


class Place(_Strict):
    id: str
    x: int
    y: int
    name_jp: str
    name_fr: str
    name_en: str


class Spawn(_Strict):
    x: int
    y: int
    facing: FACINGS = "n"


class Ambience(_Strict):
    wind: float = Field(default=0.4, ge=0, le=1)
    particles: Literal["season", "none"] = "season"


class Zone(_Strict):
    id: str
    name_jp: str
    name_fr: str
    name_en: str
    district: str | None = None
    legend: dict[str, str]
    ground: list[str] = Field(min_length=1, max_length=MAX_SIDE)
    props: list[Prop] = Field(default_factory=list)
    npcs: list[NpcAt] = Field(default_factory=list)
    places: list[Place] = Field(default_factory=list)
    exits: list[dict] = Field(default_factory=list, max_length=0)  # PR 2: the village
    spawn: Spawn
    ambience: Ambience = Field(default_factory=Ambience)

    _id = field_validator("id")(_check_slug)

    @property
    def width(self) -> int:
        return len(self.ground[0])

    @property
    def height(self) -> int:
        return len(self.ground)

    def material(self, x: int, y: int) -> str | None:
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.legend.get(self.ground[y][x])
        return None

    def blocked(self) -> set[tuple[int, int]]:
        """Tiles nobody can stand on: props' footprints and inhabitants."""
        out = {t for p in self.props for t in p.solid_tiles()}
        out |= {(n.x, n.y) for n in self.npcs}
        return out

    def walkable(self, x: int, y: int) -> bool:
        return self.material(x, y) in WALKABLE and (x, y) not in self.blocked()


class Monde(_Strict):
    zones: dict[str, Zone]
    npcs: dict[str, Npc]
    quests: dict[str, Quest]
    art: dict[str, dict]
    version: str


def check_zone(zone: Zone, art: dict[str, dict], npcs: set[str], quests: set[str]) -> list[str]:
    where = f"monde zone [{zone.id}]"
    errors: list[str] = []
    widths = {len(r) for r in zone.ground}
    if len(widths) != 1:
        errors.append(f"{where}: ground rows have different lengths {sorted(widths)}")
        return errors
    if zone.width > MAX_SIDE:
        errors.append(f"{where}: wider than {MAX_SIDE}")
    for ch, mat in zone.legend.items():
        if len(ch) != 1 or mat not in MATERIALS:
            errors.append(f"{where}: legend {ch!r}: {mat!r} (one character, one of {sorted(MATERIALS)})")
    unknown = {c for r in zone.ground for c in r} - set(zone.legend)
    if unknown:
        errors.append(f"{where}: characters not in the legend {sorted(unknown)}")
        return errors
    ids: set[str] = set()
    for p in zone.props:
        if p.id in ids:
            errors.append(f"{where}: duplicate prop {p.id!r}")
        ids.add(p.id)
        if p.art not in art:
            errors.append(f"{where}: prop {p.id!r}: unknown art {p.art!r}")
        if not (0 <= p.x < zone.width and 0 <= p.y < zone.height):
            errors.append(f"{where}: prop {p.id!r} out of the zone")
        for x, y in p.solid_tiles():
            if not (0 <= x < zone.width and 0 <= y < zone.height):
                errors.append(f"{where}: prop {p.id!r}: solid tile ({x}, {y}) out of the zone")
        names = (p.name_jp, p.name_fr, p.name_en)
        if any(names) and not all(names):
            errors.append(f"{where}: prop {p.id!r}: a name in jp, fr and en, or none")
    for n in zone.npcs:
        if n.npc not in npcs:
            errors.append(f"{where}: unknown inhabitant {n.npc!r}")
        if zone.material(n.x, n.y) not in WALKABLE:
            errors.append(f"{where}: {n.npc!r} does not stand on walkable ground")
        if n.quest is not None and n.quest not in quests:
            errors.append(f"{where}: {n.npc!r}: unknown quest {n.quest!r}")
    if not zone.walkable(zone.spawn.x, zone.spawn.y):
        errors.append(f"{where}: the spawn ({zone.spawn.x}, {zone.spawn.y}) is not walkable")
    for pl in zone.places:
        if not zone.walkable(pl.x, pl.y):
            errors.append(f"{where}: place {pl.id!r} is not walkable")
    return errors


def _read(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ContentError(f"monde: cannot read {path}: {e}") from e


def _model(cls, data, label):
    try:
        return cls.model_validate(data)
    except ValidationError as e:
        raise ContentError(f"monde {label}: {_errors_of(e)}") from e


def _segments(world_lines) -> list:
    out = []
    for line in world_lines:
        out += list(line.seg)
    return out


def _all_segments(npcs: dict, quests: dict) -> list:
    segs = []
    for n in npcs.values():
        segs += _segments(i.line for i in n.idle)
    for q in quests.values():
        for s in q.steps:
            segs += _segments(s.lines or [])
            segs += _segments(s.prompt or [])
            for o in s.options or []:
                segs += list(o.seg)
                segs += _segments(o.reply)
    return segs


def load(directory: Path = MONDE_DIR, word_slugs: set[str] | None = None) -> Monde:
    directory = Path(directory)
    art = _read(directory / "art.json")
    zones, npcs, quests = {}, {}, {}
    for kind, cls, out in (("zones", Zone, zones), ("pnj", Npc, npcs), ("quetes", Quest, quests)):
        for path in sorted((directory / kind).glob("*.json")):
            item = _model(cls, _read(path), f"{kind}/{path.name}")
            if item.id in out:
                raise ContentError(f"monde {kind}: duplicate id {item.id!r}")
            if item.id != path.stem:
                raise ContentError(f"monde {kind}/{path.name}: id {item.id!r} differs from the file name")
            out[item.id] = item
    errors: list[str] = []
    for z in zones.values():
        errors += check_zone(z, art, set(npcs), set(quests))
    for n in npcs.values():
        if n.art not in art:
            errors.append(f"monde pnj [{n.id}]: unknown art {n.art!r}")
    for q in quests.values():
        if q.giver not in npcs:
            errors.append(f"monde quest [{q.id}]: unknown giver {q.giver!r}")
        if q.zone not in zones:
            errors.append(f"monde quest [{q.id}]: unknown zone {q.zone!r}")
        seen: set[str] = set()
        for s in q.steps:
            if s.id in seen:
                errors.append(f"monde quest [{q.id}]: duplicate step {s.id!r}")
            seen.add(s.id)
            if s.npc not in npcs:
                errors.append(f"monde quest [{q.id}/{s.id}]: unknown inhabitant {s.npc!r}")
    if word_slugs is not None:
        for seg in _all_segments(npcs, quests):
            if seg.s and seg.s not in word_slugs:
                errors.append(f"monde: segment {seg.t!r}: unknown word {seg.s!r}")
    if errors:
        raise ContentError("\n".join(errors))
    import hashlib

    digest = hashlib.sha256()
    for path in sorted(directory.rglob("*.json")):
        digest.update(path.read_bytes())
    return Monde(zones=zones, npcs=npcs, quests=quests, art=art, version=digest.hexdigest()[:12])


@lru_cache(maxsize=1)
def content() -> Monde:
    return load()
