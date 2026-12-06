// Le monde, ma maison: the layout's rules as the editor shows them while one drags (green or red ghost, the
// reason in words), the same as backend/app/services/house.py, which alone decides (PUT /api/monde/house, the
// `place` step). Pure functions, tested in house.test.js.
// A piece: {id, item, x, y, rot} (x, y: its top left tile; rot: quarter turns clockwise, 0 facing south).
// An item (GET /api/monde/content `items`): {place: floor | wall | table, size: [w, h], rotates, top, holds,
// under, small}. A room zone: {ground, legend, walkable, exits, spawn, npcs, room: {window, keep_free}}.

const FRONT = [
  [0, 1],
  [-1, 0],
  [0, -1],
  [1, 0],
]
export const WALL = 'mur'

export function dims(item, rot = 0) {
  const [w, h] = item?.size ?? [1, 1]
  return rot % 2 ? [h, w] : [w, h]
}

export function tilesOf(piece, item) {
  const [w, h] = dims(item, piece.rot ?? 0)
  const out = []
  for (let dy = 0; dy < h; dy += 1) for (let dx = 0; dx < w; dx += 1) out.push([piece.x + dx, piece.y + dy])
  return out
}

const key = ([x, y]) => `${x},${y}`
const material = (zone, x, y) => (y >= 0 && y < zone.ground.length && x >= 0 && x < zone.ground[0].length ? zone.legend[zone.ground[y][x]] : null)
const isFloor = (zone, x, y) => (zone.walkable ?? []).includes(material(zone, x, y))

// Tiles where nothing stands: the doorway, the exits, the spawn, the inhabitants (all of them, those of a quest too).
function forbidden(zone) {
  const out = new Set((zone.room?.keep_free ?? []).map(key))
  for (const e of zone.exits ?? []) out.add(key([e.x, e.y]))
  out.add(key([zone.spawn.x, zone.spawn.y]))
  for (const n of zone.npcs ?? []) out.add(key([n.x, n.y]))
  return out
}

const inside = (small, big) => small.every((t) => big.some((b) => b[0] === t[0] && b[1] === t[1]))

// {ok: true, support: {id: hostId}, tucked: {id: hostId}} or {ok: false, code, piece}. Codes as the server's: out,
// surface, window, doorway, overlap, support, turn.
export function check(zone, items, pieces) {
  const bad = (code, piece) => ({ ok: false, code, piece: piece?.id ?? null })
  const no = forbidden(zone)
  const window = new Set((zone.room?.window ?? []).map(key))
  const tiles = new Map(pieces.map((p) => [p.id, tilesOf(p, items[p.item])]))
  for (const p of pieces) {
    const item = items[p.item]
    if (!item || item.place === 'none') return bad('surface', p)
    if ((p.rot ?? 0) && !item.rotates) return bad('turn', p)
    const ts = tiles.get(p.id)
    if (ts.some(([x, y]) => material(zone, x, y) === null)) return bad('out', p)
    if (item.place === 'wall') {
      if (ts.some(([x, y]) => material(zone, x, y) !== WALL)) return bad('surface', p)
      if (ts.some((t) => window.has(key(t)))) return bad('window', p)
    } else if (item.place === 'floor') {
      if (!ts.every(([x, y]) => isFloor(zone, x, y))) return bad('surface', p)
      if (ts.some((t) => no.has(key(t)))) return bad('doorway', p)
    }
  }
  const floor = pieces.filter((p) => items[p.item].place === 'floor')
  const tucked = {}
  const standing = []
  for (const p of floor) {
    const host = items[p.item].small && floor.find((o) => o.id !== p.id && items[o.item].under && inside(tiles.get(p.id), tiles.get(o.id)))
    if (host) tucked[p.id] = host.id
    else standing.push(p)
  }
  const overlap = (list) => {
    const taken = new Set()
    for (const p of list) {
      for (const t of tiles.get(p.id)) {
        if (taken.has(key(t))) return p
        taken.add(key(t))
      }
    }
    return null
  }
  const clash = overlap(standing) ?? overlap(floor.filter((p) => tucked[p.id])) ?? overlap(pieces.filter((p) => items[p.item].place === 'wall'))
  if (clash) return bad('overlap', clash)
  const hosts = standing.filter((p) => items[p.item].top || items[p.item].holds)
  const support = {}
  for (const p of pieces) {
    if (items[p.item].place !== 'table') continue
    const host = hosts.find((o) => inside(tiles.get(p.id), tiles.get(o.id)))
    if (!host) return bad('support', p)
    support[p.id] = host.id
  }
  const onTables = overlap(pieces.filter((p) => items[p.item].place === 'table'))
  if (onTables) return bad('overlap', onTables)
  return { ok: true, support, tucked }
}

// The row of tiles just outside a piece on one of its sides (front, back, left, right as it faces).
export function strip(piece, item, side) {
  const [fx, fy] = FRONT[(piece.rot ?? 0) % 4]
  const [dx, dy] = { front: [fx, fy], back: [-fx, -fy], left: [fy, -fx], right: [-fy, fx] }[side]
  const own = tilesOf(piece, item)
  const ownKeys = new Set(own.map(key))
  return own.map(([x, y]) => [x + dx, y + dy]).filter((t) => !ownKeys.has(key(t)))
}

// Is `target` where `rel` (mae, ushiro, yoko, ue, shita, naka) says from `ref`, in a checked layout?
export function relation(rel, target, ref, items, checked) {
  if (!checked?.ok || target.id === ref.id) return false
  const ti = items[target.item]
  const ri = items[ref.item]
  if (rel === 'ue') return Boolean(ri.top) && checked.support[target.id] === ref.id
  if (rel === 'naka') return Boolean(ri.holds) && checked.support[target.id] === ref.id
  if (rel === 'shita') return checked.tucked[target.id] === ref.id
  if (ti.place !== 'floor' || ri.place !== 'floor' || checked.tucked[target.id]) return false
  const sides = { mae: ['front'], ushiro: ['back'], yoko: ['left', 'right'] }[rel] ?? []
  const mine = new Set(tilesOf(target, ti).map(key))
  return sides.some((side) => strip(ref, ri, side).some((t) => mine.has(key(t))))
}

// The pieces placed in the room, and those in the bag, from GET /api/monde's `house.pieces`.
export const placed = (pieces = []) => pieces.filter((p) => p.x !== null && p.x !== undefined)
export const loose = (pieces = []) => pieces.filter((p) => p.x === null || p.x === undefined)

// The layout as the server takes it.
export const payload = (pieces) => placed(pieces).map(({ id, x, y, rot }) => ({ id, x, y, rot: rot ?? 0 }))

// Where to show a piece taken from the bag first: the free spot nearest to `near` (the room's middle by default),
// on its surface; null when there is none.
export function freeSpot(zone, items, pieces, piece, near = null) {
  const h = zone.ground.length
  const w = zone.ground[0].length
  const [cx, cy] = near ?? [Math.floor(w / 2), Math.floor(h / 2)]
  const spots = []
  for (let y = 0; y < h; y += 1) for (let x = 0; x < w; x += 1) spots.push([x, y])
  spots.sort((a, b) => Math.abs(a[0] - cx) + Math.abs(a[1] - cy) - (Math.abs(b[0] - cx) + Math.abs(b[1] - cy)) || a[1] - b[1] || a[0] - b[0])
  const others = pieces.filter((p) => p.id !== piece.id && p.x !== null && p.x !== undefined)
  for (const [x, y] of spots) {
    const next = { ...piece, x, y }
    if (check(zone, items, [...others, next]).ok) return [x, y]
  }
  return null
}

// A piece moved by a drag so the finger holds the tile it grabbed: the top left tile under (tx, ty) minus the grab.
export const dragTo = (piece, [tx, ty], [gx, gy] = [0, 0]) => ({ ...piece, x: tx - gx, y: ty - gy })

// The next quarter turn of a piece that turns.
export const turned = (piece, item) => (item?.rotates ? { ...piece, rot: ((piece.rot ?? 0) + 1) % 4 } : piece)

// The piece whose drawing is under a tile, the topmost first (table objects, then floor pieces, then the wall).
export function pieceAt(items, pieces, [x, y]) {
  const order = { table: 0, floor: 1, wall: 2 }
  const hits = placed(pieces).filter((p) => tilesOf(p, items[p.item]).some((t) => t[0] === x && t[1] === y))
  return hits.sort((a, b) => (order[items[a.item]?.place] ?? 3) - (order[items[b.item]?.place] ?? 3))[0] ?? null
}
