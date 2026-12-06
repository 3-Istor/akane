"""Le monde, ma maison (PR 3): the house one decorates, its layout's rules and the spatial relations of a `place`
step, judged here (the browser shows the same rules as it goes, monde/house.js, but only this file decides).

A room is a zone with `room` (backend/content/monde/zones/maison.json): its floor is the walkable tiles, its wall
the `mur` tiles (the back wall seen in three quarters). A piece is one row of world_items placed in the room, at the
top left tile of its footprint, turned `rot` quarter turns clockwise (0: facing south, toward the viewer; 1: west;
2: north; 3: east); its footprint is its `size` [w, h], swapped when it is turned a quarter.

Surfaces: a `wall` object hangs on wall tiles, never on the window; a `floor` piece stands on floor tiles, never on
the doorway (`keep_free`), an exit, the spawn or an inhabitant's tile, never over another floor piece, except a
`small` one tucked whole under a piece with room `under` it; a `table` object lies on one piece whose `top` takes
objects, or in one that `holds` them, never over another table object.

Relations (what Gen-san asks, 「つくえの まえに おいて」): まえ the piece touches the row of tiles just in front of the
reference (the side it faces), うしろ the row behind it, よこ the rows at its left or right, うえ it lies on the
reference's top, なか it lies in it, した it is tucked under it.
Design: docs/superpowers/specs/2026-12-05-monde.md, sections 6, 7.5 and 13 (PR 3).
"""
from __future__ import annotations

from dataclasses import dataclass

from app.content import monde as content

FRONT = {0: (0, 1), 1: (-1, 0), 2: (0, -1), 3: (1, 0)}  # the side a piece faces, per quarter turn
LIMIT = 80  # pieces in one room at most


class LayoutError(Exception):
    """A layout refused: `code` says why (out, surface, overlap, support, doorway, window, turn, owned, twice, many),
    `piece` which piece (its world_items id) when it is one."""

    def __init__(self, code: str, piece: int | None = None):
        super().__init__(f"{code}" + (f" (piece {piece})" if piece is not None else ""))
        self.code = code
        self.piece = piece


@dataclass(frozen=True)
class Piece:
    id: int
    item: content.Item
    x: int
    y: int
    rot: int = 0

    @property
    def w(self) -> int:
        return self.item.size[1] if self.rot % 2 else self.item.size[0]

    @property
    def h(self) -> int:
        return self.item.size[0] if self.rot % 2 else self.item.size[1]

    def tiles(self) -> set[tuple[int, int]]:
        return {(self.x + dx, self.y + dy) for dx in range(self.w) for dy in range(self.h)}


@dataclass
class Layout:
    """A checked layout: each table object's support (the piece it lies on or in) and the small pieces tucked under
    another (piece id -> the piece above it)."""
    pieces: dict[int, Piece]
    support: dict[int, int]
    tucked: dict[int, int]


def _floor(zone: content.Zone, x: int, y: int) -> bool:
    return zone.material(x, y) in content.WALKABLE


def check(zone: content.Zone, pieces: list[Piece], npcs: set[tuple[int, int]] | None = None) -> Layout:
    """The layout of a room as a whole, or LayoutError. Pure: the caller says which pieces are the learner's, and
    which inhabitants' tiles stay free (`npcs`; all of the zone's when not said: monde.house_npcs frees the tile of
    one who came only for a quest once it is done)."""
    room = zone.room
    if room is None:
        raise LayoutError("room")
    if len(pieces) > LIMIT:
        raise LayoutError("many")
    seen: set[int] = set()
    for p in pieces:
        if p.id in seen:
            raise LayoutError("twice", p.id)
        seen.add(p.id)
    forbidden = set(room.keep_free) | {(e.x, e.y) for e in zone.exits} | {(zone.spawn.x, zone.spawn.y)}
    forbidden |= {(n.x, n.y) for n in zone.npcs} if npcs is None else set(npcs)
    forbidden |= {t for pr in zone.props for t in pr.solid_tiles()}
    window = set(room.window)
    by_id = {p.id: p for p in pieces}
    floor = [p for p in pieces if p.item.place == "floor"]
    # Every piece in the room and on its surface, turned only if it turns.
    for p in pieces:
        if p.rot not in (0, 1, 2, 3) or (p.rot and not p.item.rotates):
            raise LayoutError("turn", p.id)
        if p.item.place == "none":
            raise LayoutError("surface", p.id)
        for x, y in p.tiles():
            if not (0 <= x < zone.width and 0 <= y < zone.height):
                raise LayoutError("out", p.id)
        if p.item.place == "wall":
            if any(zone.material(x, y) != content.WALL for x, y in p.tiles()):
                raise LayoutError("surface", p.id)
            if p.tiles() & window:
                raise LayoutError("window", p.id)
        elif p.item.place == "floor":
            if not all(_floor(zone, x, y) for x, y in p.tiles()):
                raise LayoutError("surface", p.id)
            if p.tiles() & forbidden:
                raise LayoutError("doorway", p.id)
    # Floor pieces: one per tile, but a small piece may hide whole under a piece with room under it.
    tucked: dict[int, int] = {}
    standing = []
    for p in floor:
        host = next((o for o in floor if o.id != p.id and p.item.small and o.item.under and p.tiles() <= o.tiles()),
                    None)
        if host is not None:
            tucked[p.id] = host.id
        else:
            standing.append(p)
    _no_overlap(standing)
    _no_overlap([by_id[i] for i in tucked])
    _no_overlap([p for p in pieces if p.item.place == "wall"])
    # Table objects: on one top (or in one piece that holds things), never two on a tile.
    support: dict[int, int] = {}
    hosts = [p for p in standing if p.item.top or p.item.holds]
    for p in pieces:
        if p.item.place != "table":
            continue
        host = next((o for o in hosts if p.tiles() <= o.tiles()), None)
        if host is None:
            raise LayoutError("support", p.id)
        support[p.id] = host.id
    _no_overlap([p for p in pieces if p.item.place == "table"])
    return Layout(pieces=by_id, support=support, tucked=tucked)


def _no_overlap(pieces: list[Piece]) -> None:
    taken: dict[tuple[int, int], int] = {}
    for p in pieces:
        for t in p.tiles():
            if t in taken:
                raise LayoutError("overlap", p.id)
            taken[t] = p.id


def strip(ref: Piece, side: str) -> set[tuple[int, int]]:
    """The row of tiles just outside `ref` on a side: `front`, `back`, `left` or `right` (its own left and right,
    as it faces). Turning the reference turns its sides."""
    fx, fy = FRONT[ref.rot % 4]
    dx, dy = {"front": (fx, fy), "back": (-fx, -fy), "left": (fy, -fx), "right": (-fy, fx)}[side]
    tiles = ref.tiles()
    return {(x + dx, y + dy) for x, y in tiles} - tiles


def relation(rel: str, target: Piece, ref: Piece, layout: Layout) -> bool:
    """Is `target` where `rel` says, relative to `ref`, in a checked layout?"""
    if target.id == ref.id:
        return False
    if rel == "ue":
        return ref.item.top and layout.support.get(target.id) == ref.id
    if rel == "naka":
        return ref.item.holds and layout.support.get(target.id) == ref.id
    if rel == "shita":
        return layout.tucked.get(target.id) == ref.id
    if target.item.place != "floor" or ref.item.place != "floor" or target.id in layout.tucked:
        return False
    sides = {"mae": ("front",), "ushiro": ("back",), "yoko": ("left", "right")}[rel]
    return any(target.tiles() & strip(ref, side) for side in sides)


def hint(rel: str, ref: Piece) -> dict:
    """Where the chalk arrow goes after a miss: from the reference toward the side the relation names (the row in
    front of the desk for まえ), as tiles of the room; for うえ, なか and した, the reference itself."""
    side = {"mae": "front", "ushiro": "back", "yoko": "left"}.get(rel)
    tiles = sorted(strip(ref, side)) if side else sorted(ref.tiles())
    return {"ref": ref.id, "rel": rel, "tiles": [list(t) for t in tiles]}
