// Le monde: the zone's grid as the engine walks it. Pure functions, tested in map.test.js.
// A zone comes from GET /api/monde/content: {ground: [rows], legend: {char: material}, walkable: [materials],
// props: [{solid: [[x, y]]}], npcs: [{x, y}]}. Tiles are 32 world px; (x, y) are tile columns and rows.

export const TILE = 32

// {w, h, walk: Uint8Array (1 = one can stand there)} for a zone.
export function buildGrid(zone) {
  const h = zone.ground.length
  const w = zone.ground[0]?.length ?? 0
  const walkable = new Set(zone.walkable ?? ['herbe', 'gravier', 'paves', 'marches', 'planches'])
  const walk = new Uint8Array(w * h)
  for (let y = 0; y < h; y += 1) {
    for (let x = 0; x < w; x += 1) {
      walk[y * w + x] = walkable.has(zone.legend[zone.ground[y][x]]) ? 1 : 0
    }
  }
  const block = (x, y) => {
    if (x >= 0 && y >= 0 && x < w && y < h) walk[y * w + x] = 0
  }
  for (const prop of zone.props ?? []) for (const [x, y] of prop.solid ?? []) block(x, y)
  for (const npc of zone.npcs ?? []) block(npc.x, npc.y)
  // The mist (PR 5): nobody walks in an area the retained words have not opened yet.
  for (const a of zone.fog ?? []) for (let y = a.y; y < a.y + a.h; y += 1) for (let x = a.x; x < a.x + a.w; x += 1) block(x, y)
  return { w, h, walk }
}

export function isWalkable(grid, x, y) {
  return x >= 0 && y >= 0 && x < grid.w && y < grid.h && grid.walk[y * grid.w + x] === 1
}

const DIRS = [
  [0, -1],
  [1, 0],
  [0, 1],
  [-1, 0],
]

// A* on the grid, 4 directions. [[x, y], ...] from start (included) to goal, or null when there is no way.
export function findPath(grid, start, goal) {
  const [sx, sy] = start
  const [gx, gy] = goal
  if (!isWalkable(grid, gx, gy)) return null
  if (sx === gx && sy === gy) return [[sx, sy]]
  const { w } = grid
  const key = (x, y) => y * w + x
  const g = new Map([[key(sx, sy), 0]])
  const came = new Map()
  const h = (x, y) => Math.abs(x - gx) + Math.abs(y - gy)
  // A small binary heap of [f, tie, x, y].
  const heap = []
  let tie = 0
  const push = (item) => {
    heap.push(item)
    let i = heap.length - 1
    while (i > 0) {
      const p = (i - 1) >> 1
      if (less(heap[p], heap[i])) break
      ;[heap[p], heap[i]] = [heap[i], heap[p]]
      i = p
    }
  }
  const less = (a, b) => a[0] < b[0] || (a[0] === b[0] && a[1] < b[1])
  const pop = () => {
    const top = heap[0]
    const last = heap.pop()
    if (heap.length) {
      heap[0] = last
      let i = 0
      for (;;) {
        const l = 2 * i + 1
        const r = l + 1
        let m = i
        if (l < heap.length && less(heap[l], heap[m])) m = l
        if (r < heap.length && less(heap[r], heap[m])) m = r
        if (m === i) break
        ;[heap[m], heap[i]] = [heap[i], heap[m]]
        i = m
      }
    }
    return top
  }
  push([h(sx, sy), tie++, sx, sy])
  const closed = new Set()
  while (heap.length) {
    const [, , x, y] = pop()
    const k = key(x, y)
    if (closed.has(k)) continue
    closed.add(k)
    if (x === gx && y === gy) {
      const out = [[x, y]]
      let c = k
      while (came.has(c)) {
        c = came.get(c)
        out.push([c % w, Math.floor(c / w)])
      }
      return out.reverse()
    }
    for (const [dx, dy] of DIRS) {
      const nx = x + dx
      const ny = y + dy
      // The start may be a blocked tile (an old position under a new prop): leaving it is allowed.
      if (!isWalkable(grid, nx, ny)) continue
      const nk = key(nx, ny)
      const cost = g.get(k) + 1
      if (cost < (g.get(nk) ?? Infinity)) {
        g.set(nk, cost)
        came.set(nk, k)
        push([cost + h(nx, ny), tie++, nx, ny])
      }
    }
  }
  return null
}

// Every tile the segment between two tile centres touches, corners included (a supercover line): the avatar
// walking straight there never cuts the corner of a blocked tile.
export function lineClear(grid, [x0, y0], [x1, y1]) {
  const dx = Math.abs(x1 - x0)
  const dy = Math.abs(y1 - y0)
  const sx = x1 > x0 ? 1 : -1
  const sy = y1 > y0 ? 1 : -1
  let x = x0
  let y = y0
  let ix = 0
  let iy = 0
  if (!isWalkable(grid, x, y)) return false
  while (ix < dx || iy < dy) {
    const a = (0.5 + ix) / dx
    const b = (0.5 + iy) / dy
    if (dx && dy && Math.abs(a - b) < 1e-9) {
      // Through a corner: both side tiles must be free too.
      if (!isWalkable(grid, x + sx, y) || !isWalkable(grid, x, y + sy)) return false
      x += sx
      y += sy
      ix += 1
      iy += 1
    } else if (dy === 0 || (dx && a < b)) {
      x += sx
      ix += 1
    } else {
      y += sy
      iy += 1
    }
    if (!isWalkable(grid, x, y)) return false
  }
  return true
}

// The 4-direction path smoothed into straight legs where the way is clear ("diagonales lissées").
export function smoothPath(grid, path) {
  if (!path || path.length <= 2) return path
  const out = [path[0]]
  let anchor = 0
  for (let i = 2; i < path.length; i += 1) {
    if (!lineClear(grid, path[anchor], path[i])) {
      out.push(path[i - 1])
      anchor = i - 1
    }
  }
  out.push(path[path.length - 1])
  return out
}

// The walkable tile nearest to (x, y), searching outwards up to `radius` (Manhattan), or null.
export function nearestWalkable(grid, x, y, radius = 3) {
  if (isWalkable(grid, x, y)) return [x, y]
  for (let r = 1; r <= radius; r += 1) {
    let best = null
    for (let dy = -r; dy <= r; dy += 1) {
      const rest = r - Math.abs(dy)
      for (const dx of rest === 0 ? [0] : [-rest, rest]) {
        if (isWalkable(grid, x + dx, y + dy) && best === null) best = [x + dx, y + dy]
      }
    }
    if (best) return best
  }
  return null
}

// Where to stand to talk to someone or look at something on tile(s) `targets`: the free neighbour closest to
// `from` by path length (south first on ties: one faces the thing). Returns {stand: [x, y], path} or null.
// With `side` (an inhabitant), a tile beside them wins over one in front or behind when it costs at most `side`
// more steps: two figures side by side face each other, while one just below stands over the other's feet.
export function approach(grid, from, targets, { side = 0 } = {}) {
  const order = [
    [0, 1],
    [-1, 0],
    [1, 0],
    [0, -1],
  ]
  let best = null
  for (const [tx, ty] of targets) {
    for (const [dx, dy] of order) {
      const stand = [tx + dx, ty + dy]
      if (!isWalkable(grid, ...stand)) continue
      const path = findPath(grid, from, stand)
      if (!path) continue
      const cost = path.length + (dy !== 0 ? side : 0)
      if (!best || cost < best.cost) best = { stand, path, face: [tx, ty], cost }
    }
  }
  if (!best) return null
  const { cost, ...found } = best
  return found
}

// The facing toward a tile: 'e' | 'w' | 'n' | 's'.
export function facingToward([fx, fy], [tx, ty]) {
  const dx = tx - fx
  const dy = ty - fy
  if (Math.abs(dx) >= Math.abs(dy) && dx !== 0) return dx > 0 ? 'e' : 'w'
  return dy < 0 ? 'n' : 's'
}

// Next to (4 neighbours or diagonal) a tile.
export function isNextTo([ax, ay], [bx, by]) {
  return Math.max(Math.abs(ax - bx), Math.abs(ay - by)) === 1
}

// World px of a tile's centre, and the tile under a world point.
export const tileCenter = ([x, y]) => [x * TILE + TILE / 2, y * TILE + TILE / 2]
export const tileAt = (wx, wy) => [Math.floor(wx / TILE), Math.floor(wy / TILE)]

// The arrow keys, WASD and ZQSD (French keyboards) as a tile step.
const KEYS = {
  ArrowUp: [0, -1],
  ArrowDown: [0, 1],
  ArrowLeft: [-1, 0],
  ArrowRight: [1, 0],
  w: [0, -1],
  z: [0, -1],
  s: [0, 1],
  a: [-1, 0],
  q: [-1, 0],
  d: [1, 0],
}
export const keyStep = (key) => KEYS[key] ?? KEYS[String(key).toLowerCase()] ?? null
