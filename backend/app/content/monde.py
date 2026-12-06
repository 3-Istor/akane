"""Le monde d'Akane (Labo flag `monde`): zones, inhabitants, objects, signs and quests written as JSON in
backend/content/monde/, read at runtime and checked by the content sync, so a broken file stops the release.
`make monde-check` runs the same checks with the warnings (register, a word written without its slug).

zones/<id>.json  {id, name_jp/fr/en, district, legend {char: material}, ground [rows], props [{id, art, x, y, solid?,
                  flip?, name_*?, sign?, stall?}], npcs [{npc, x, y, facing, quest?}], places [{id, x, y, name_*}],
                  exits [{x, y, to {zone, x, y, facing}}], spawn {x, y, facing}, ambience {wind, particles}}
pnj/<id>.json    {id, name_*, art, register, voice, tics, idle [{when, line}]}
objets.json      [{id, word, seg, fr, en, art, place, size, stack}]: the objects, each a word
panneaux.json    [{id, title, arrows [{id, dir, seg, fr, en}]}]: the signs one reads
quetes/<id>.json {id, kind, starter, title_*, giver, zone, requires, words, new_words, steps, rewards}
                 (a file whose name starts with "_" is a model, never loaded)
art.json         written by tools/art/monde/build.py: each drawing's size, anchor, seasons, sway and lights.

A line is {who, seg: [{t, r?, g?, ge?, s?}], fr, en} (the story segments). `{name}` in a segment or a translation is
the player's public name, filled in by the browser. Steps: talk, choose, pick, give, read, listen, build, go; every
one but `go` and `build` is judged by the server (`build` too, with the tokens the browser judged). Design:
docs/superpowers/specs/2026-12-05-monde.md (sections 7 and 13), how to write: docs/monde/guide-auteur.md.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, ValidationError, field_validator, model_validator

from app.content.schema import ContentError, Segment, _check_slug, _errors_of, _Strict, has_kanji

MONDE_DIR = Path(__file__).resolve().parents[2] / "content" / "monde"
MATERIALS = {"herbe", "gravier", "paves", "marches", "eau", "planches", "bois", "terre", "rails", "tatami", "mur"}
WALKABLE = {"herbe", "gravier", "paves", "marches", "planches", "terre", "tatami"}
WALL = "mur"  # a house's back wall: nobody walks there, wall objects hang there
RELATIONS = ("mae", "ushiro", "yoko", "ue", "shita", "naka")  # まえ, うしろ, よこ, うえ, した, なか (a `place` step)
# The `listen` step's audio is a copy of the word's audio under an opaque name (tools/voice/monde_voices.py writes
# it): the name never says the word, so the network tab never gives the answer away. The salt stays on the server
# side (the browser only ever sees the key), the same in monde_voices.py.
LISTEN_SALT = "akane-ecoute-2026"
DAYPARTS = ("matin", "jour", "soir", "nuit")
SEASONS = ("printemps", "ete", "automne", "hiver")
FACINGS = Literal["n", "s", "e", "w"]
MAX_SIDE = 80
MAX_NEW_WORDS = 2
PUNCT = set("。、？！?!.,…「」『』・ 　〜ー~")
NAME = "{name}"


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


class WordState(_Strict):
    slug: str
    at_least: Literal["learning", "review"] = "learning"


class When(_Strict):
    """Conditions, all of them true (an empty one is always true). Used by `requires` (a quest, an exit), `when`
    (an idle line) and `ok_if` (an option right only then, e.g. the greeting of the real hour, Paris time)."""
    session_done: bool | None = None
    quests_done: list[str] | None = None
    retained_at_least: int | None = Field(default=None, ge=0)
    daypart_in: list[Literal["matin", "jour", "soir", "nuit"]] | None = None
    season_in: list[Literal["printemps", "ete", "automne", "hiver"]] | None = None
    date_between: tuple[str, str] | None = None  # "MM-DD", both included; may wrap over the new year
    flag: str | None = None
    not_flag: str | None = None
    has_item: str | None = None
    word_state: WordState | None = None
    # PR 5: the hour (Paris, "HH:MM", start included, end excluded, may wrap over midnight), the day of the week, the
    # village's weather of the day (services/monde.py `weather`) and the full moon (within a day of it).
    hours: tuple[str, str] | None = None
    weekday_in: list[Literal["lun", "mar", "mer", "jeu", "ven", "sam", "dim"]] | None = None
    weather_in: list[Literal["clair", "pluie", "neige"]] | None = None
    full_moon: bool | None = None

    @field_validator("hours")
    @classmethod
    def _hours(cls, v):
        if v is None:
            return v
        for h in v:
            if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", h):
                raise ValueError(f"hours: HH:MM, not {h!r}")
        if v[0] == v[1]:
            raise ValueError("hours: an empty span")
        return v

    @field_validator("date_between")
    @classmethod
    def _dates(cls, v):
        if v is None:
            return v
        for d in v:
            if not re.fullmatch(r"\d\d-\d\d", d):
                raise ValueError(f"date_between: MM-DD, not {d!r}")
            month, day = int(d[:2]), int(d[3:])
            try:
                date(2024, month, day)  # a leap year: 02-29 is a date
            except ValueError as e:
                raise ValueError(f"date_between: no such day {d!r}") from e
        return v

    def only_time(self) -> bool:
        """True when the only conditions are the hour and the season (what a check can try every case of)."""
        return all(getattr(self, k) is None for k in type(self).model_fields if k not in ("daypart_in", "season_in"))

    def only_clock(self) -> bool:
        """True when it reads nothing but the clock and the sky (the browser can tell it: an inhabitant's hours)."""
        return all(getattr(self, k) is None for k in type(self).model_fields if k not in CLOCK_KEYS)


CLOCK_KEYS = ("daypart_in", "season_in", "date_between", "hours", "weekday_in", "weather_in", "full_moon")


class Idle(_Strict):
    when: When = Field(default_factory=When)
    line: Line


class Voice(_Strict):
    speaker: Literal["metan", "zundamon", "tsumugi", "takehiro", "kotarou", "akashi"]  # tools/voice/dojo_voices.py
    style: str = "ノーマル"
    speed: float = Field(default=1.0, ge=0.5, le=2.0)
    pitch: float = Field(default=0.0, ge=-0.15, le=0.15)
    intonation: float = Field(default=1.0, ge=0.0, le=2.0)


class Npc(_Strict):
    id: str
    name_jp: str
    name_fr: str
    name_en: str
    art: str
    speech: Literal["familier", "poli", "bref"] = Field(alias="register")  # "register" shadows a pydantic name
    voice: Voice | None = None
    tics: list[str] = Field(default_factory=list)
    idle: list[Idle] = Field(min_length=1)

    _id = field_validator("id")(_check_slug)


class Item(_Strict):
    """An object of the world: always a word of Akane or of the `monde` pack (`word`), named by `seg`.

    In the house (PR 3): `place` is the surface it goes on (`floor`, `wall`, `table`: on a piece whose top takes
    objects, or in a piece that holds them; `none`: never placed), `size` its footprint in tiles [w, h] facing south,
    `rotates` whether it turns (4 ways), `top` a floor piece whose top takes table objects (うえ), `holds` a piece
    things go in (なか), `under` a floor piece with room under it for one `small` floor object (した). `seal`: the
    achievement whose seal gives it (once, to whoever has the seal)."""
    id: str
    word: str
    seg: list[Segment] = Field(min_length=1)
    fr: str = Field(min_length=1, max_length=80)
    en: str = Field(min_length=1, max_length=80)
    art: str | None = None  # frontend/public/monde/objets/<art>.svg; none yet: the furoshiki bundle
    place: Literal["floor", "wall", "table", "none"] = "none"
    size: tuple[int, int] = (1, 1)
    stack: bool = False
    rotates: bool = False
    top: bool = False
    holds: bool = False
    under: bool = False
    small: bool = False
    seal: str | None = None

    _id = field_validator("id")(_check_slug)

    @model_validator(mode="after")
    def _house(self):
        w, h = self.size
        if not (1 <= w <= 4 and 1 <= h <= 3):
            raise ValueError(f"object {self.id!r}: size from [1, 1] to [4, 3]")
        if (self.top or self.holds or self.under or self.small) and self.place != "floor":
            raise ValueError(f"object {self.id!r}: top, holds, under and small are for floor pieces")
        if self.top and self.holds:
            raise ValueError(f"object {self.id!r}: a top or a piece that holds things, not both")
        if self.small and (self.under or self.size != (1, 1)):
            raise ValueError(f"object {self.id!r}: a small piece is one tile and has nothing under it")
        if self.rotates and self.place != "floor":
            raise ValueError(f"object {self.id!r}: only floor pieces turn")
        return self


class Arrow(_Strict):
    id: str
    dir: Literal["n", "s", "e", "w", "ne", "nw", "se", "sw"]
    seg: list[Segment] = Field(min_length=1)
    fr: str
    en: str

    _id = field_validator("id")(_check_slug)


class Sign(_Strict):
    id: str
    title: list[Segment] | None = None
    arrows: list[Arrow] = Field(min_length=2, max_length=4)

    _id = field_validator("id")(_check_slug)


class Grant(_Strict):
    item: str
    n: int = Field(default=1, ge=1, le=12)
    at: tuple[int, int, int] | None = None  # (x, y, rot): put straight into the house of the quest's zone if it fits


class Option(_Strict):
    id: str
    seg: list[Segment] = Field(min_length=1)
    fr: str = Field(min_length=1, max_length=200)
    en: str = Field(min_length=1, max_length=200)
    ok: bool = False
    ok_if: When | None = None
    reply: list[Line] = Field(min_length=1)
    reply_ko: list[Line] | None = None  # an `ok_if` option chosen when its condition is false
    gives: list[Grant] = Field(default_factory=list)  # granted when this option is the right one chosen

    _id = field_validator("id")(_check_slug)


class ReadOption(_Strict):
    """A `read` answer: one arrow of the sign, right or not, and what is said then."""
    id: str
    ok: bool = False
    reply: list[Line] = Field(min_length=1)


class Stock(_Strict):
    obj: str
    n: int = Field(ge=1, le=12)


class Want(_Strict):
    obj: str
    count: int = Field(default=1, ge=1, le=12)


class Wrong(_Strict):
    obj: list[Line] | None = None  # a wrong object among the chosen ones
    count: list[Line] | None = None  # the right object, not the right number


class Token(_Strict):
    t: str
    r: str | None = None
    alt: list[str] = Field(default_factory=list)


STEP_TYPES = ("talk", "choose", "pick", "give", "read", "listen", "build", "go", "place")


class Step(_Strict):
    id: str
    type: Literal["talk", "choose", "pick", "give", "read", "listen", "build", "go", "place"]
    npc: str | None = None  # whom one talks to for this step (none for `go`)
    prop: str | None = None  # a prop of the quest's zone that opens it too (the stall, the sign)
    lines: list[Line] | None = None  # talk
    prompt: list[Line] | None = None
    options: list[Option] | None = None  # choose
    sign: str | None = None  # read
    answers: list[ReadOption] | None = None  # read
    board: list[Stock] | None = None  # pick, listen
    want: Want | None = None  # pick, listen
    obj: str | None = None  # give
    count: int = Field(default=1, ge=1, le=12)  # give
    word: str | None = None  # listen: the word Suzu says (its audio, else written in kana)
    build: list[list[Token]] | None = None  # build: accepted answers, the first is the model
    distractors: list[str] = Field(default_factory=list)  # build
    zone: str | None = None  # go
    place: str | None = None  # go
    wrong: Wrong | list[Line] | None = None
    after: list[Line] | None = None  # pick, give, listen, build, go: said once it is right
    gives: list[Grant] = Field(default_factory=list)  # granted when the step is first right
    objs: list[str] = Field(default_factory=list)  # place: the objects that may be put (any of them)
    rel: Literal["mae", "ushiro", "yoko", "ue", "shita", "naka"] | None = None  # place: where, relative to `ref`
    ref: str | None = None  # place: the object it is relative to (the desk)
    taste: bool = False  # choose: a matter of taste, every option is right and none says "Juste"

    _id = field_validator("id")(_check_slug)

    @model_validator(mode="after")
    def _shape(self):
        need = {
            "talk": {"lines"}, "choose": {"prompt", "options"}, "pick": {"board", "want"}, "give": {"obj"},
            "read": {"sign", "answers"}, "listen": {"board", "want", "word"}, "build": {"build"},
            "go": {"zone"}, "place": {"objs", "rel", "ref"},
        }[self.type]
        allowed = need | {
            "talk": set(), "choose": set(), "pick": {"prompt", "wrong", "after"}, "give": {"prompt", "wrong", "after"},
            "read": {"prompt"}, "listen": {"prompt", "wrong", "after"},
            "build": {"prompt", "distractors", "wrong", "after"}, "go": {"place", "prompt", "after"},
            "place": {"prompt", "wrong", "after"},
        }[self.type]
        fields = {"lines", "prompt", "options", "sign", "answers", "board", "want", "obj", "word", "build", "zone",
                  "place", "wrong", "after", "objs", "rel", "ref"}
        for f in fields:
            value = getattr(self, f)
            present = value is not None and value != []
            if f in need and not present:
                raise ValueError(f"{self.type} step {self.id!r}: needs {f!r}")
            if present and f not in allowed:
                raise ValueError(f"{self.type} step {self.id!r}: no {f!r} in a {self.type}")
        if self.type != "go" and not self.npc:
            raise ValueError(f"{self.type} step {self.id!r}: needs the inhabitant one talks to (npc)")
        if self.type == "choose":
            if not 2 <= len(self.options) <= 4:
                raise ValueError(f"choose step {self.id!r}: 2 to 4 options")
            if not any(o.ok or o.ok_if for o in self.options):
                raise ValueError(f"choose step {self.id!r}: no right option")
            if len({o.id for o in self.options}) != len(self.options):
                raise ValueError(f"choose step {self.id!r}: duplicate option id")
            for o in self.options:
                if o.ok and o.ok_if:
                    raise ValueError(f"choose step {self.id!r}: option {o.id!r} is `ok` or `ok_if`, not both")
                if o.reply_ko and not o.ok_if:
                    raise ValueError(f"choose step {self.id!r}: option {o.id!r}: reply_ko goes with ok_if")
        if self.type == "read" and not any(a.ok for a in self.answers):
            raise ValueError(f"read step {self.id!r}: no right arrow")
        if self.type in ("pick", "give", "listen") and isinstance(self.wrong, list):
            raise ValueError(f"{self.type} step {self.id!r}: wrong is {{obj, count}}")
        if self.type in ("build", "place") and isinstance(self.wrong, Wrong):
            raise ValueError(f"{self.type} step {self.id!r}: wrong is a list of lines")
        if self.taste and (self.type != "choose" or not all(o.ok for o in self.options)):
            raise ValueError(f"step {self.id!r}: taste is for a choose step whose options are all right")
        if self.type != "choose" and any(o.gives for o in self.options or []):
            raise ValueError(f"step {self.id!r}: options give objects only in a choose step")
        return self


class Reward(_Strict):
    item: str | None = None
    n: int = Field(default=1, ge=1, le=12)
    flag: str | None = None
    story: str | None = None
    letter: str | None = None
    secret: str | None = None

    @model_validator(mode="after")
    def _one(self):
        if sum(x is not None for x in (self.item, self.flag, self.story, self.letter, self.secret)) != 1:
            raise ValueError("a reward is one of item, flag, story, letter, secret")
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
    requires: When = Field(default_factory=When)
    words: list[str] = Field(default_factory=list)  # the words a learner must know (90 %); "x*": a glossed form
    new_words: list[str] = Field(default_factory=list)  # from the `monde` pack, always glossed
    steps: list[Step] = Field(min_length=1)
    rewards: list[Reward] = Field(default_factory=list)

    _id = field_validator("id")(_check_slug)

    def step(self, step_id: str) -> Step | None:
        return next((s for s in self.steps if s.id == step_id), None)

    def known_words(self) -> list[str]:
        """The words to know (forms marked with a star are glossed, never counted)."""
        return [w for w in self.words if not w.endswith("*")]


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
    sign: str | None = None  # a sign of panneaux.json, read with its arrows
    stall: list[Stock] | None = None  # what the stall shows (decor; a `pick` step brings its own board)
    door: tuple[int, int] | None = None  # a house one enters: the exit tile a touch on it walks to
    # PR 5: shown only while this holds (the clock and the sky only: the snowman in winter, the rain cat); a garland
    # lit by a district's retained words (GET /api/map); the mist's sign of an area, shown while it is closed; the
    # snowman shrinking between two dates ("MM-DD"); a stone fox that turns toward you at night.
    when: When | None = None
    district: str | None = None
    fog: str | None = None
    melt: tuple[str, str] | None = None
    watch: bool = False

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
    during: str | None = None  # there only while this quest is offered or begun (Gen-san at your house)
    away_during: str | None = None  # away while this quest is begun (Gen-san is at your house then)
    when: When | None = None  # there only at these hours (Rai on the square at noon, Kuma at dawn): clock keys only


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


class ExitTo(_Strict):
    zone: str
    x: int
    y: int
    facing: FACINGS = "s"


class Exit(_Strict):
    x: int
    y: int
    to: ExitTo
    requires: When = Field(default_factory=When)


class Area(_Strict):
    """A part of a zone under the mist (霧) until the learner has retained `opens_at` words (bible-lore.md section 7):
    nobody walks there, nobody there can be talked to, and its sign says 「もう すこし」. A rectangle of tiles."""
    id: str
    x: int
    y: int
    w: int = Field(ge=1)
    h: int = Field(ge=1)
    opens_at: int = Field(ge=1, le=5000)
    name_jp: str
    name_fr: str
    name_en: str
    district: str | None = None

    _id = field_validator("id")(_check_slug)

    def holds(self, x: float, y: float) -> bool:
        return self.x <= x < self.x + self.w and self.y <= y < self.y + self.h


class Room(_Strict):
    """A house one decorates (PR 3): the floor is the walkable tiles, the wall the `mur` tiles; `window` are wall
    tiles nothing hangs on, `keep_free` floor tiles nothing stands on (the doorway)."""
    window: list[tuple[int, int]] = Field(default_factory=list)
    keep_free: list[tuple[int, int]] = Field(default_factory=list)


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
    exits: list[Exit] = Field(default_factory=list)
    spawn: Spawn
    ambience: Ambience = Field(default_factory=Ambience)
    room: Room | None = None
    atlas: str | None = None  # drawn from a WebP atlas (frontend/public/monde/<atlas>@<n>x.json), not SVG files
    areas: list[Area] = Field(default_factory=list)  # PR 5: the mist, lifted by retained words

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
        """Tiles nobody can stand on: props' footprints and inhabitants (those always there; one who comes only
        during a quest blocks nothing for the checks)."""
        # A prop that comes and goes (`when`) or the mist's sign (`fog`, gone once the area opens) blocks nothing here.
        out = {t for p in self.props if p.when is None and p.fog is None for t in p.solid_tiles()}
        out |= {(n.x, n.y) for n in self.npcs if not n.during and not n.when}
        return out

    def walkable(self, x: int, y: int) -> bool:
        return self.material(x, y) in WALKABLE and (x, y) not in self.blocked()

    def place(self, place_id: str) -> Place | None:
        return next((p for p in self.places if p.id == place_id), None)

    def area_at(self, x: float, y: float) -> "Area | None":
        """The area under the mist this tile belongs to (open or not), or None."""
        return next((a for a in self.areas if a.holds(x, y)), None)

    def area(self, area_id: str) -> "Area | None":
        return next((a for a in self.areas if a.id == area_id), None)

    def npc_spots(self, npc: str) -> list["NpcAt"]:
        return [n for n in self.npcs if n.npc == npc]

    def prop(self, prop_id: str) -> Prop | None:
        return next((p for p in self.props if p.id == prop_id), None)


EMOTES = ("wave", "bow", "heart", "laugh", "surprise", "sleepy")  # monde/emotes.js, services/presence.py


class Saying(_Strict):
    when: When = Field(default_factory=When)
    line: Line


class Secret(_Strict):
    """One of the 20 small secrets of the bible (bible-lore.md section 9), in secrets.json: where it hides (a prop, an
    inhabitant or a place of a zone, within `radius` tiles), when (`when`, checked by the server on Paris time), an
    emote made just before (Shika bows back), how many taps the app waits for (the tanuki teapot winks at the third),
    what is said then (the first `say` whose `when` holds), the word or the fact it teaches. `dynamic`: the line is
    followed by something of the learner's own (Suzu at midnight says the last word retained today)."""
    id: str
    title_jp: str
    title_fr: str
    title_en: str
    zone: str
    prop: str | None = None
    npc: str | None = None
    place: str | None = None
    radius: int = Field(default=2, ge=1, le=6)
    when: When = Field(default_factory=When)
    emote: Literal["wave", "bow", "heart", "laugh", "surprise", "sleepy"] | None = None
    taps: int = Field(default=1, ge=1, le=5)
    say: list[Saying] = Field(min_length=1)
    word: str | None = None
    fact_fr: str = Field(min_length=1, max_length=240)
    fact_en: str = Field(min_length=1, max_length=240)
    dynamic: Literal["last_retained"] | None = None

    _id = field_validator("id")(_check_slug)

    @model_validator(mode="after")
    def _one_target(self):
        if sum(x is not None for x in (self.prop, self.npc, self.place)) != 1:
            raise ValueError(f"secret {self.id!r}: one of prop, npc, place")
        return self


class Monde(_Strict):
    zones: dict[str, Zone]
    npcs: dict[str, Npc]
    quests: dict[str, Quest]
    items: dict[str, Item]
    signs: dict[str, Sign]
    art: dict[str, dict]
    version: str
    secrets: dict[str, Secret] = Field(default_factory=dict)


# ---------------------------------------------------------------- what a line says (voices, checks)

def spoken(line: Line) -> str:
    """The text a voice says for a line: its segments, without spaces; "" when it names the player (no voice can
    know a name in advance). tools/voice/monde_voices.py and the app share this rule and `audio_key`."""
    text = "".join(s.t for s in line.seg)
    if NAME in text:
        return ""
    return text.replace(" ", "").replace("　", "")


def audio_key(npc: str, voice: Voice | None, text: str) -> str:
    """The file of a line's audio: frontend/public/audio/monde/<npc>/<key>.m4a. Hash of the text and the voice, so
    a changed line or voice gets a new file and an unchanged one keeps its own."""
    v = voice or Voice(speaker="metan")
    raw = f"{v.speaker}|{v.style}|{v.speed:.2f}|{v.pitch:.2f}|{v.intonation:.2f}|{text}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:12]


def listen_key(quest: str, step: str, word: str) -> str:
    """The opaque name of a `listen` step's audio: frontend/public/audio/monde/ecoute/<key>.m4a, a copy of the word's
    audio made by tools/voice/monde_voices.py. Salted on the server side: nothing the browser sees leads back to
    the word."""
    return hashlib.sha1(f"{LISTEN_SALT}|{quest}|{step}|{word}".encode("utf-8")).hexdigest()[:16]


def is_punct(text: str) -> bool:
    return all(c in PUNCT for c in text)


# ---------------------------------------------------------------- checks

TILE = 32  # frontend/src/monde/map.js
TALL = 60  # a drawing this tall turns see-through over the avatar (engine.js), never over an inhabitant
NPC_W, NPC_H = 40, 48  # an inhabitant's drawing (art.json)


def _hidden_behind(zone: Zone, x: int, y: int, art: dict[str, dict]) -> str | None:
    """A tall prop drawn over an inhabitant standing at (x, y): its feet above the prop's base and more than a third
    of its body under the drawing. Inhabitants stand still, and only the avatar makes a prop see-through."""
    cx, feet = x * TILE + TILE / 2, y * TILE + TILE
    for p in zone.props:
        meta = art.get(p.art)
        if not meta or meta["h"] < TALL:
            continue
        wx, wy = p.x * TILE + TILE / 2, p.y * TILE + TILE
        left = wx - (meta["w"] - meta["anchor"][0] if p.flip else meta["anchor"][0])
        top = wy - meta["anchor"][1]
        if not (feet < wy - 6 and feet > top + 10):
            continue
        overlap_x = max(0.0, min(cx + NPC_W / 2, left + meta["w"]) - max(cx - NPC_W / 2, left))
        overlap_y = max(0.0, min(feet, wy) - max(feet - NPC_H, top))
        if overlap_x * overlap_y > NPC_W * NPC_H / 3:
            return p.id
    return None


def _check_areas(zone: Zone, districts: set[str] | None) -> list[str]:
    """The mist (PR 5): areas in the zone, apart from one another, never over the spawn nor an exit; a prop's `fog`
    names an area of the zone and stands outside it; `when` of props and inhabitants reads the clock only; an
    inhabitant stands at most once at a time (two spots: each with its hours)."""
    where = f"monde zone [{zone.id}]"
    errors = []
    seen = set()
    for a in zone.areas:
        if a.id in seen:
            errors.append(f"{where}: duplicate area {a.id!r}")
        seen.add(a.id)
        if a.x < 0 or a.y < 0 or a.x + a.w > zone.width or a.y + a.h > zone.height:
            errors.append(f"{where}: area {a.id!r} out of the zone")
        if districts is not None and a.district and a.district not in districts:
            errors.append(f"{where}: area {a.id!r}: unknown district {a.district!r}")
        for b in zone.areas:
            if b.id < a.id and not (a.x + a.w <= b.x or b.x + b.w <= a.x or a.y + a.h <= b.y or b.y + b.h <= a.y):
                errors.append(f"{where}: areas {b.id!r} and {a.id!r} overlap")
        if a.holds(zone.spawn.x, zone.spawn.y):
            errors.append(f"{where}: the spawn is under the mist of {a.id!r}")
        for e in zone.exits:
            if a.holds(e.x, e.y):
                errors.append(f"{where}: an exit ({e.x}, {e.y}) is under the mist of {a.id!r}")
    for p in zone.props:
        if p.fog is not None:
            area = zone.area(p.fog)
            if area is None:
                errors.append(f"{where}: prop {p.id!r}: unknown area {p.fog!r}")
            elif area.holds(p.x, p.y):
                errors.append(f"{where}: prop {p.id!r}: the mist's sign stands outside its area {p.fog!r}")
        if p.when is not None and not p.when.only_clock():
            errors.append(f"{where}: prop {p.id!r}: `when` reads the clock and the sky only")
        if districts is not None and p.district and p.district not in districts:
            errors.append(f"{where}: prop {p.id!r}: unknown district {p.district!r}")
        if p.melt is not None:
            for d in p.melt:
                if not re.fullmatch(r"\d\d-\d\d", d):
                    errors.append(f"{where}: prop {p.id!r}: melt dates are MM-DD")
    by_npc: dict[str, list[NpcAt]] = {}
    for n in zone.npcs:
        by_npc.setdefault(n.npc, []).append(n)
        if n.when is not None and not n.when.only_clock():
            errors.append(f"{where}: {n.npc!r}: `when` reads the clock and the sky only")
    for npc, spots in by_npc.items():
        if len(spots) > 1 and sum(1 for n in spots if n.when is None and not n.during) > 1:
            errors.append(f"{where}: {npc!r} stands in two places at once (give each spot its hours)")
    return errors


def check_zone(zone: Zone, art: dict[str, dict], npcs: set[str], quests: set[str], signs: set[str] = frozenset(),
               items: set[str] = frozenset(), districts: set[str] | None = None) -> list[str]:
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
        if p.sign and p.sign not in signs:
            errors.append(f"{where}: prop {p.id!r}: unknown sign {p.sign!r}")
        for s in p.stall or []:
            if s.obj not in items:
                errors.append(f"{where}: prop {p.id!r}: unknown object {s.obj!r} on the stall")
    for n in zone.npcs:
        if n.npc not in npcs:
            errors.append(f"{where}: unknown inhabitant {n.npc!r}")
        if zone.material(n.x, n.y) not in WALKABLE:
            errors.append(f"{where}: {n.npc!r} does not stand on walkable ground")
        if n.quest is not None and n.quest not in quests:
            errors.append(f"{where}: {n.npc!r}: unknown quest {n.quest!r}")
        solid = next((p.id for p in zone.props if (n.x, n.y) in p.solid_tiles()), None)
        if solid:
            errors.append(f"{where}: {n.npc!r} stands on the footprint of {solid!r}")
        hider = _hidden_behind(zone, n.x, n.y, art)
        if hider:
            errors.append(f"{where}: {n.npc!r} at ({n.x}, {n.y}) is hidden behind {hider!r}: move one of them")
    if not zone.walkable(zone.spawn.x, zone.spawn.y):
        errors.append(f"{where}: the spawn ({zone.spawn.x}, {zone.spawn.y}) is not walkable")
    for pl in zone.places:
        if not zone.walkable(pl.x, pl.y):
            errors.append(f"{where}: place {pl.id!r} is not walkable")
    for e in zone.exits:
        if not zone.walkable(e.x, e.y):
            errors.append(f"{where}: exit ({e.x}, {e.y}) is not walkable")
    exits = {(e.x, e.y) for e in zone.exits}
    for p in zone.props:
        if p.door is not None and tuple(p.door) not in exits:
            errors.append(f"{where}: prop {p.id!r}: its door {list(p.door)} is not an exit of the zone")
    for n in zone.npcs:
        for q in (n.during, n.away_during):
            if q is not None and q not in quests:
                errors.append(f"{where}: {n.npc!r}: unknown quest {q!r}")
    errors += _check_areas(zone, districts)
    if zone.room is not None:
        for x, y in zone.room.window:
            if zone.material(x, y) != WALL:
                errors.append(f"{where}: window tile ({x}, {y}) is not a wall tile")
        for x, y in zone.room.keep_free:
            if not zone.walkable(x, y):
                errors.append(f"{where}: keep_free tile ({x}, {y}) is not floor")
        if not any(zone.material(x, y) == WALL for y in range(zone.height) for x in range(zone.width)):
            errors.append(f"{where}: a room needs a wall (material {WALL!r})")
    elif any(zone.material(x, y) in ("tatami", WALL) for y in range(zone.height) for x in range(zone.width)):
        errors.append(f"{where}: tatami and wall are for a room (a zone with \"room\")")
    return errors


def _check_exits(zones: dict[str, Zone]) -> list[str]:
    errors = []
    for z in zones.values():
        for e in z.exits:
            target = zones.get(e.to.zone)
            if target is None:
                errors.append(f"monde zone [{z.id}]: exit to an unknown zone {e.to.zone!r}")
            elif not target.walkable(e.to.x, e.to.y):
                errors.append(f"monde zone [{z.id}]: exit to {e.to.zone!r} ({e.to.x}, {e.to.y}), not walkable there")
            elif any((x.x, x.y) == (e.to.x, e.to.y) for x in target.exits):
                errors.append(f"monde zone [{z.id}]: exit lands on an exit of {e.to.zone!r} (one would bounce back)")
    return errors


def _reachable(zones: dict[str, Zone], start: str = "sanctuaire") -> set[str]:
    seen, todo = set(), [start] if start in zones else list(zones)[:1]
    while todo:
        z = todo.pop()
        if z in seen or z not in zones:
            continue
        seen.add(z)
        todo += [e.to.zone for e in zones[z].exits]
    return seen


def _every_time():
    return [(d, s) for d in DAYPARTS for s in SEASONS]


def _time_ok(when: When, daypart: str, season: str) -> bool:
    return (not when.daypart_in or daypart in when.daypart_in) and (not when.season_in or season in when.season_in)


def _check_when(when: When, where: str, quests: dict, items: dict, flags_given: set[str], vocab: dict | None) -> list[str]:
    """A condition that can never be true is an error ("condition impossible")."""
    errors = []
    if when.daypart_in is not None and not when.daypart_in:
        errors.append(f"{where}: daypart_in is empty (never true)")
    if when.season_in is not None and not when.season_in:
        errors.append(f"{where}: season_in is empty (never true)")
    for q in when.quests_done or []:
        if q not in quests:
            errors.append(f"{where}: quests_done names an unknown quest {q!r}")
    if when.flag and when.flag not in flags_given:
        errors.append(f"{where}: flag {when.flag!r} is never given by a reward (never true)")
    if when.flag and when.not_flag and when.flag == when.not_flag:
        errors.append(f"{where}: flag and not_flag {when.flag!r} (never true)")
    if when.has_item and when.has_item not in items:
        errors.append(f"{where}: has_item names an unknown object {when.has_item!r}")
    if when.word_state and vocab is not None and when.word_state.slug not in vocab:
        errors.append(f"{where}: word_state names an unknown word {when.word_state.slug!r}")
    if when.retained_at_least is not None and when.retained_at_least > 5000:
        errors.append(f"{where}: retained_at_least {when.retained_at_least} (never true)")
    return errors


def _requires_closure(quest: Quest, quests: dict[str, Quest], seen=None) -> set[str]:
    seen = set() if seen is None else seen
    for q in quest.requires.quests_done or []:
        if q in seen or q not in quests:
            continue
        seen.add(q)
        _requires_closure(quests[q], quests, seen)
    return seen


def _lines_of_step(s: Step) -> list[Line]:
    out = list(s.lines or []) + list(s.prompt or []) + list(s.after or [])
    for o in s.options or []:
        out += list(o.reply) + list(o.reply_ko or [])
    for a in s.answers or []:
        out += list(a.reply)
    if isinstance(s.wrong, Wrong):
        out += list(s.wrong.obj or []) + list(s.wrong.count or [])
    elif s.wrong:
        out += list(s.wrong)
    return out


def quest_lines(q: Quest) -> list[Line]:
    out = []
    for s in q.steps:
        out += _lines_of_step(s)
    return out


def quest_segments(q: Quest) -> list[Segment]:
    segs = [seg for line in quest_lines(q) for seg in line.seg]
    for s in q.steps:
        for o in s.options or []:
            segs += list(o.seg)
    return segs


def all_lines(world: "Monde") -> list[tuple[str, Line]]:
    """Every line of the world with where it is, for the voices and the review list."""
    out = []
    for n in world.npcs.values():
        out += [(f"pnj/{n.id}", i.line) for i in n.idle]
    for sec in world.secrets.values():
        out += [(f"secret/{sec.id}", s.line) for s in sec.say]
    for q in world.quests.values():
        for s in q.steps:
            out += [(f"{q.id}/{s.id}", line) for line in _lines_of_step(s)]
    return out


def check_quest(q: Quest, world: dict, vocab: dict | None, pack: set[str] | None, flags_given: set[str],
                items_given: dict[str, int]) -> list[str]:
    """The checks of one quest. `vocab`: every word slug (Akane's and the packs'), `pack`: the `monde` pack's."""
    zones, npcs, quests, items, signs = (world[k] for k in ("zones", "npcs", "quests", "items", "signs"))
    where = f"monde quest [{q.id}]"
    errors: list[str] = []
    if q.giver not in npcs:
        errors.append(f"{where}: unknown giver {q.giver!r}")
    if q.zone not in zones:
        errors.append(f"{where}: unknown zone {q.zone!r}")
        return errors
    errors += _check_when(q.requires, f"{where} requires", quests, items, flags_given, vocab)
    if q.id in _requires_closure(q, quests):
        errors.append(f"{where}: requires itself (through quests_done)")
    if len(q.new_words) > MAX_NEW_WORDS:
        errors.append(f"{where}: {len(q.new_words)} new_words, {MAX_NEW_WORDS} at most")
    if pack is not None:
        for w in q.new_words:
            if w not in pack:
                errors.append(f"{where}: new word {w!r} is not in the `monde` pack (backend/content/packs/monde.json)")
    if vocab is not None:
        for w in q.known_words():
            if w not in vocab:
                errors.append(f"{where}: words names an unknown word {w!r}")
            elif pack is not None and w in pack:
                errors.append(f"{where}: {w!r} is a word of the `monde` pack: it goes in new_words")
        # A new word of an earlier quest (one this quest requires) has been met, glossed: it may come back.
        met = {w for prev in _requires_closure(q, quests) for w in quests[prev].new_words}
        declared = set(q.known_words()) | set(q.new_words) | met
        for seg in quest_segments(q):
            if not seg.s:
                continue
            if seg.s not in vocab:
                errors.append(f"{where}: segment {seg.t!r}: unknown word {seg.s!r}")
            elif seg.s not in declared:
                kind = "new word" if pack is not None and seg.s in pack else "word"
                errors.append(f"{where}: segment {seg.t!r}: {kind} {seg.s!r} not declared in "
                              f"{'new_words' if kind == 'new word' else 'words'}")
    for seg in quest_segments(q):
        if not seg.s and not seg.g and not is_punct(seg.t) and NAME not in seg.t:
            errors.append(f"{where}: segment {seg.t!r} is neither a word (s) nor glossed (g): an undeclared word")
    # Where the player stands for each step: the inventory one can have, the zones one can be in.
    have: dict[str, int] = dict(items_given)
    for r in q.requires.has_item and [q.requires.has_item] or []:
        have[r] = max(have.get(r, 0), 1)
    seen_steps: set[str] = set()
    reachable = _reachable(zones)
    for s in q.steps:
        sw = f"{where} step [{s.id}]"
        if s.id in seen_steps:
            errors.append(f"{where}: duplicate step {s.id!r}")
        seen_steps.add(s.id)
        if s.npc is not None:
            if s.npc not in npcs:
                errors.append(f"{sw}: unknown inhabitant {s.npc!r}")
            elif not any(n.npc == s.npc for z in zones.values() for n in z.npcs):
                errors.append(f"{sw}: {s.npc!r} stands in no zone: a step without exit")
        if s.prop is not None and zones[q.zone].prop(s.prop) is None:
            errors.append(f"{sw}: unknown prop {s.prop!r} in zone {q.zone!r}")
        for line in _lines_of_step(s):
            if line.who not in npcs:
                errors.append(f"{sw}: a line of an unknown inhabitant {line.who!r}")
        for g in s.gives + [g for o in s.options or [] for g in o.gives]:
            if g.item not in items:
                errors.append(f"{sw}: gives an unknown object {g.item!r}")
            elif g.at is not None:
                if zones[q.zone].room is None:
                    errors.append(f"{sw}: gives {g.item!r} at a place, but zone {q.zone!r} is not a room")
                elif items[g.item].place == "none":
                    errors.append(f"{sw}: gives {g.item!r} at a place, but it is never placed")
        if s.type == "choose":
            for d, se in _every_time():
                if not any(o.ok or (o.ok_if and o.ok_if.only_time() and _time_ok(o.ok_if, d, se)) for o in s.options):
                    errors.append(f"{sw}: no right option in the {d} ({se}): a step without exit")
                    break
            for o in s.options:
                if o.ok_if:
                    errors += _check_when(o.ok_if, f"{sw} option {o.id!r}", quests, items, flags_given, vocab)
                for g in o.gives:  # one option or another: what any of them gives may be met later
                    have[g.item] = have.get(g.item, 0) + g.n
        elif s.type in ("pick", "listen"):
            board = {b.obj: b.n for b in s.board}
            for b in s.board:
                if b.obj not in items:
                    errors.append(f"{sw}: unknown object {b.obj!r} on the board")
            if s.want.obj not in board:
                errors.append(f"{sw}: the object wanted {s.want.obj!r} is not on the board: a step without exit")
            elif board[s.want.obj] < s.want.count:
                errors.append(f"{sw}: {s.want.count} {s.want.obj!r} wanted, {board[s.want.obj]} on the board: "
                              "a step without exit")
            if s.type == "listen" and vocab is not None and s.word not in vocab:
                errors.append(f"{sw}: unknown word {s.word!r}")
            if s.type == "pick":
                have[s.want.obj] = have.get(s.want.obj, 0) + s.want.count
        elif s.type == "give":
            if s.obj not in items:
                errors.append(f"{sw}: unknown object {s.obj!r}")
            elif have.get(s.obj, 0) < s.count:
                errors.append(f"{sw}: gives {s.count} {s.obj!r}, but nothing before brings as many: "
                              "a step without exit")
            else:
                have[s.obj] -= s.count
        elif s.type == "read":
            sign = signs.get(s.sign)
            if sign is None:
                errors.append(f"{sw}: unknown sign {s.sign!r}")
            else:
                arrows = {a.id for a in sign.arrows}
                for a in s.answers:
                    if a.id not in arrows:
                        errors.append(f"{sw}: answer {a.id!r} is not an arrow of the sign {s.sign!r}")
                if not any(a.ok and a.id in arrows for a in s.answers):
                    errors.append(f"{sw}: no right arrow: a step without exit")
            if s.prop is None or (zones[q.zone].prop(s.prop) and zones[q.zone].prop(s.prop).sign != s.sign):
                errors.append(f"{sw}: a read step names its sign's prop (prop with \"sign\": {s.sign!r})")
        elif s.type == "build":
            for answer in s.build:
                if not [t for t in answer if not is_punct(t.t)]:
                    errors.append(f"{sw}: an empty answer")
        elif s.type == "place":
            if zones[q.zone].room is None:
                errors.append(f"{sw}: a place step is played in a room, and zone {q.zone!r} is not one")
            for o in s.objs + [s.ref]:
                if o not in items:
                    errors.append(f"{sw}: unknown object {o!r}")
                elif items[o].place == "none":
                    errors.append(f"{sw}: {o!r} is never placed in a house")
            if s.ref in items and all(o in items for o in s.objs):
                ref = items[s.ref]
                need = {"ue": ref.top, "naka": ref.holds, "shita": ref.under}.get(s.rel, ref.place == "floor")
                if not need:
                    errors.append(f"{sw}: {s.ref!r} cannot have something {s.rel} it: a step without exit")
                if s.rel in ("ue", "naka") and any(items[o].place != "table" for o in s.objs):
                    errors.append(f"{sw}: only table objects go {s.rel} something")
                if s.rel == "shita" and any(not items[o].small for o in s.objs):
                    errors.append(f"{sw}: only small floor objects go under something")
                if s.rel in ("mae", "ushiro", "yoko") and any(items[o].place != "floor" for o in s.objs):
                    errors.append(f"{sw}: only floor objects stand {s.rel} something")
                if not any(have.get(o, 0) for o in s.objs) or not have.get(s.ref, 0):
                    errors.append(f"{sw}: nothing before brings {s.ref!r} and one of {s.objs}: a step without exit")
        elif s.type == "go":
            if s.zone not in zones:
                errors.append(f"{sw}: unknown zone {s.zone!r}")
            else:
                if s.zone not in reachable:
                    errors.append(f"{sw}: zone {s.zone!r} cannot be reached from the shrine: a step without exit")
                if s.place and zones[s.zone].place(s.place) is None:
                    errors.append(f"{sw}: unknown place {s.place!r} in {s.zone!r}")
        for g in s.gives:
            have[g.item] = have.get(g.item, 0) + g.n
    for r in q.rewards:
        if r.item and r.item not in items:
            errors.append(f"{where}: rewards an unknown object {r.item!r}")
    # The mist (PR 5): a quest that needs someone, or a place, under the mist asks for the words that lift it.
    need = q.requires.retained_at_least or 0
    for s in q.steps:
        opens = None
        if s.npc is not None:
            spots = [(z, n) for z in zones.values() for n in z.npc_spots(s.npc)]
            under = [z.area_at(n.x, n.y) for z, n in spots]
            if spots and all(under):
                opens = min(a.opens_at for a in under)
        if s.type == "go" and s.place and s.zone in zones:
            pl = zones[s.zone].place(s.place)
            area = zones[s.zone].area_at(pl.x, pl.y) if pl else None
            if area:
                opens = max(opens or 0, area.opens_at)
        if opens and need < opens:
            errors.append(f"{where} step [{s.id}]: under the mist until {opens} words retained: "
                          f"requires retained_at_least {opens}")
    return errors


def check_secret(sec: Secret, world: dict, vocab: dict | None, flags_given: set[str]) -> list[str]:
    zones, npcs, quests, items = (world[k] for k in ("zones", "npcs", "quests", "items"))
    where = f"monde secret [{sec.id}]"
    errors = []
    zone = zones.get(sec.zone)
    if zone is None:
        return [f"{where}: unknown zone {sec.zone!r}"]
    if sec.prop is not None and zone.prop(sec.prop) is None:
        errors.append(f"{where}: unknown prop {sec.prop!r} in {sec.zone!r}")
    if sec.npc is not None and not zone.npc_spots(sec.npc):
        errors.append(f"{where}: {sec.npc!r} never stands in {sec.zone!r}")
    if sec.place is not None and zone.place(sec.place) is None:
        errors.append(f"{where}: unknown place {sec.place!r} in {sec.zone!r}")
    errors += _check_when(sec.when, f"{where} when", quests, items, flags_given, vocab)
    for s in sec.say:
        errors += _check_when(s.when, f"{where} say", quests, items, flags_given, vocab)
        if s.line.who not in npcs:
            errors.append(f"{where}: a line of an unknown inhabitant {s.line.who!r}")
    if not any(not s.when.model_dump(exclude_none=True) for s in sec.say):
        errors.append(f"{where}: the last `say` has no condition (something is always said)")
    if sec.word is not None and vocab is not None and sec.word not in vocab:
        errors.append(f"{where}: unknown word {sec.word!r}")
    if sec.word is None and sec.dynamic is None:
        errors.append(f"{where}: a secret teaches a word (word) or says one of the learner's (dynamic)")
    for seg in (x for s in sec.say for x in s.line.seg):
        if seg.s and vocab is not None and seg.s not in vocab:
            errors.append(f"{where}: segment {seg.t!r}: unknown word {seg.s!r}")
        if not seg.s and not seg.g and not is_punct(seg.t):
            errors.append(f"{where}: segment {seg.t!r} is neither a word (s) nor glossed (g)")
    return errors


# ---------------------------------------------------------------- warnings (make monde-check)

POLITE = ("です", "ます", "でした", "ました", "ません", "ましょう")
# Set phrases anyone says, whatever their register (at a stall, before eating, to call someone).
SET_PHRASES = ("いただきます", "すみません", "おねがいします", "ございます", "ください")


def warnings(world: "Monde", vocab: dict | None = None) -> list[str]:
    """What a human should look at, never blocking: a line out of its speaker's register (a polite inhabitant
    without です・ます, a familiar one with them, outside a quote), and a word of Akane written without its slug."""
    out = []
    by_text: dict[str, str] = {}
    for slug, (jp, reading) in (vocab or {}).items():
        for form in {jp, reading}:
            if len(form) >= 2:
                by_text.setdefault(form, slug)
    for where, line in all_lines(world):
        npc = world.npcs.get(line.who)
        text = "".join(s.t for s in line.seg)
        if npc is not None:
            plain = re.sub(r"「[^」]*」", "", text)
            for phrase in SET_PHRASES:
                plain = plain.replace(phrase, "")
            polite = any(p in plain for p in POLITE)
            if npc.speech in ("familier", "bref") and polite:
                out.append(f"{where}: {npc.id} ({npc.speech}) says something polite: {text}")
        for seg in line.seg:
            if not seg.s and seg.t in by_text:
                out.append(f"{where}: {seg.t!r} is the word {by_text[seg.t]!r}: give it its slug (s)")
    return out


# ---------------------------------------------------------------- loading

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


def _districts(directory: Path) -> set[str] | None:
    """The districts of the map (backend/content/quartiers.json, beside monde/): a garland or an area names one."""
    path = Path(directory).parent / "quartiers.json"
    if not path.exists():
        return None
    return {d["id"] for d in _read(path)["districts"]}


def load(directory: Path = MONDE_DIR, word_slugs=None, pack_slugs: set[str] | None = None) -> Monde:
    """Read and check the whole world. `word_slugs`: the words every `s` may name (a set of slugs, or a dict
    slug -> (jp, reading)), Akane's and the packs'; `pack_slugs`: the `monde` pack's. Without them (at runtime) the
    word checks are skipped: the sync did them at the release."""
    directory = Path(directory)
    vocab = None
    if word_slugs is not None:
        vocab = word_slugs if isinstance(word_slugs, dict) else {s: ("", "") for s in word_slugs}
    art = _read(directory / "art.json")
    zones, npcs, quests = {}, {}, {}
    for kind, cls, out in (("zones", Zone, zones), ("pnj", Npc, npcs), ("quetes", Quest, quests)):
        for path in sorted((directory / kind).glob("*.json")):
            if path.name.startswith("_"):
                continue  # a model to copy (quetes/_modele.json), never loaded
            item = _model(cls, _read(path), f"{kind}/{path.name}")
            if item.id in out:
                raise ContentError(f"monde {kind}: duplicate id {item.id!r}")
            if item.id != path.stem:
                raise ContentError(f"monde {kind}/{path.name}: id {item.id!r} differs from the file name")
            out[item.id] = item
    items: dict[str, Item] = {}
    if (directory / "objets.json").exists():
        for i, data in enumerate(_read(directory / "objets.json")):
            obj = _model(Item, data, f"objets.json[{i}]")
            if obj.id in items:
                raise ContentError(f"monde objets.json: duplicate id {obj.id!r}")
            items[obj.id] = obj
    signs: dict[str, Sign] = {}
    if (directory / "panneaux.json").exists():
        for i, data in enumerate(_read(directory / "panneaux.json")):
            sign = _model(Sign, data, f"panneaux.json[{i}]")
            if sign.id in signs:
                raise ContentError(f"monde panneaux.json: duplicate id {sign.id!r}")
            signs[sign.id] = sign
    secrets: dict[str, Secret] = {}
    if (directory / "secrets.json").exists():
        for i, data in enumerate(_read(directory / "secrets.json")):
            sec = _model(Secret, data, f"secrets.json[{i}]")
            if sec.id in secrets:
                raise ContentError(f"monde secrets.json: duplicate id {sec.id!r}")
            secrets[sec.id] = sec
    districts = _districts(directory)
    errors: list[str] = []
    for z in zones.values():
        errors += check_zone(z, art, set(npcs), set(quests), set(signs), set(items), districts)
    errors += _check_exits(zones)
    for z in zones.values():
        for e in z.exits:
            errors += _check_when(e.requires, f"monde zone [{z.id}] exit", quests, items, set(), vocab)
    for n in npcs.values():
        if n.art not in art:
            errors.append(f"monde pnj [{n.id}]: unknown art {n.art!r}")
        for line in (i.line for i in n.idle):
            if line.who != n.id:
                errors.append(f"monde pnj [{n.id}]: an idle line of {line.who!r}")
    seals: dict[str, str] = {}
    from app.services.achievements import BY_KEY as ACHIEVEMENTS  # the catalogue only, no database

    for obj in items.values():
        if vocab is not None and obj.word not in vocab:
            errors.append(f"monde objets.json [{obj.id}]: unknown word {obj.word!r}")
        if obj.seal is not None:
            if obj.seal not in ACHIEVEMENTS:
                errors.append(f"monde objets.json [{obj.id}]: unknown seal {obj.seal!r}")
            elif obj.seal in seals:
                errors.append(f"monde objets.json [{obj.id}]: the seal {obj.seal!r} already gives {seals[obj.seal]!r}")
            seals[obj.seal] = obj.id
    world = {"zones": zones, "npcs": npcs, "quests": quests, "items": items, "signs": signs}
    flags_given = {r.flag for q in quests.values() for r in q.rewards if r.flag}
    for q in quests.values():
        given: dict[str, int] = {}
        for prev in _requires_closure(q, quests):
            for r in quests[prev].rewards:
                if r.item:
                    given[r.item] = given.get(r.item, 0) + r.n
        errors += check_quest(q, world, vocab, pack_slugs, flags_given, given)
    for sec in secrets.values():
        errors += check_secret(sec, world, vocab, flags_given)
    if vocab is not None:
        segs = _segments(i.line for n in npcs.values() for i in n.idle)
        segs += [s for o in items.values() for s in o.seg]
        segs += [s for sg in signs.values() for a in sg.arrows for s in a.seg]
        for seg in segs:
            if seg.s and seg.s not in vocab:
                errors.append(f"monde: segment {seg.t!r}: unknown word {seg.s!r}")
    for seg in [s for sg in signs.values() for a in sg.arrows for s in a.seg]:
        if has_kanji(seg.t) and not seg.r:
            errors.append(f"monde panneaux: {seg.t!r} has kanji and no reading")
    if errors:
        raise ContentError("\n".join(errors))
    digest = hashlib.sha256()
    for path in sorted(directory.rglob("*.json")):
        digest.update(path.read_bytes())
    return Monde(zones=zones, npcs=npcs, quests=quests, items=items, signs=signs, art=art,
                 version=digest.hexdigest()[:12], secrets=secrets)


@lru_cache(maxsize=1)
def content() -> Monde:
    return load()
