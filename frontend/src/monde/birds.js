// Le monde: a few sparrows (すずめ) pecking on the grass by day, so a quiet zone never feels empty. Decoration only:
// they are not tapped, named or counted. They hop and peck, fly off when the avatar comes close and come back once
// it has gone. Pure logic here (tested in birds.test.js); engine.js draws them. None at night or under reduced motion.
import { TILE, isWalkable } from './map.js'

export const BIRD_DAYPARTS = ['matin', 'jour']
const GROUND = new Set(['herbe', 'terre'])
const FLEE_PX = 58 // the avatar this close: off they go
const BACK_PX = 4 * TILE // and back once it is this far from their spot
const HOP_MS = 220
const PECK_MS = 280

// Where the flocks sit: grass or earth, walkable, never next to an inhabitant, an exit or the spawn. About one bird
// per 120 such tiles, 6 at most, in pairs spread over the zone.
export function birdSpots(zone, grid, rnd, max = 6) {
  const near = (x, y, list, d) => list.some((p) => Math.abs(p.x - x) <= d && Math.abs(p.y - y) <= d)
  const avoid = [...(zone.npcs ?? []), ...(zone.exits ?? []), zone.spawn].filter(Boolean)
  const free = []
  for (let y = 0; y < grid.h; y += 1) {
    for (let x = 0; x < grid.w; x += 1) {
      if (!GROUND.has(zone.legend[zone.ground[y][x]]) || !isWalkable(grid, x, y) || near(x, y, avoid, 2)) continue
      free.push({ x, y })
    }
  }
  const count = Math.min(max, Math.floor(free.length / 120))
  const out = []
  const homes = []
  while (out.length < count && free.length) {
    // Flocks spread over the zone: the farthest of a few random spots from the flocks already there.
    let home = null
    let best = -1
    for (let i = 0; i < 12; i += 1) {
      const t = free[Math.floor(rnd() * free.length)]
      const d = homes.length ? Math.min(...homes.map((h) => Math.hypot(h.x - t.x, h.y - t.y))) : 0
      if (d > best) [home, best] = [t, d]
    }
    homes.push(home)
    const flock = free.filter((t) => Math.abs(t.x - home.x) <= 2 && Math.abs(t.y - home.y) <= 2 && !near(t.x, t.y, out, 0))
    const size = Math.min(count - out.length, 2, flock.length)
    for (let i = 0; i < size; i += 1) out.push(flock.splice(Math.floor(rnd() * flock.length), 1)[0])
    for (const t of out) free.splice(free.indexOf(t), free.includes(t) ? 1 : 0)
  }
  return out.map((t) => ({
    home: { x: t.x * TILE + TILE / 2 + (rnd() - 0.5) * 14, y: t.y * TILE + TILE / 2 + (rnd() - 0.5) * 10 },
    x: 0, y: 0, lift: 0, dir: rnd() < 0.5 ? -1 : 1, state: 'idle', t: 0, wait: 400 + rnd() * 2400, from: null, to: null, vx: 0, vy: 0, alpha: 1,
  })).map((b) => ({ ...b, x: b.home.x, y: b.home.y }))
}

// One bird, `dt` ms later; `me` the avatar's feet {x, y}. Returns true while it flies (a fast move: full frame rate).
export function birdStep(b, dt, me, rnd) {
  const dist = Math.hypot(me.x - b.x, me.y - b.y)
  if (b.state !== 'fly' && b.state !== 'away' && dist < FLEE_PX) {
    b.state = 'fly'
    b.t = 0
    b.dir = me.x > b.x ? -1 : 1
    b.vx = b.dir * (110 + rnd() * 60)
    b.vy = -(130 + rnd() * 50)
  }
  b.t += dt
  if (b.state === 'fly') {
    b.x += (b.vx * dt) / 1000
    b.y += (b.vy * dt) / 1000
    b.lift = Math.min(60, b.lift + (90 * dt) / 1000)
    b.alpha = Math.max(0, 1 - b.t / 1400)
    if (b.t >= 1400) {
      b.state = 'away'
      b.t = 0
      b.wait = 8000 + rnd() * 8000
    }
    return true
  }
  if (b.state === 'away') {
    if (b.t >= b.wait && Math.hypot(me.x - b.home.x, me.y - b.home.y) > BACK_PX) {
      b.state = 'land'
      b.t = 0
      b.x = b.home.x
      b.y = b.home.y
      b.lift = 0
    }
    return false
  }
  if (b.state === 'land') {
    b.alpha = Math.min(1, b.t / 500)
    if (b.t >= 500) Object.assign(b, { state: 'idle', t: 0, wait: 600 + rnd() * 1800, alpha: 1 })
    return false
  }
  if (b.state === 'hop') {
    const k = Math.min(1, b.t / HOP_MS)
    b.x = b.from.x + (b.to.x - b.from.x) * k
    b.y = b.from.y + (b.to.y - b.from.y) * k
    b.lift = 5 * Math.sin(Math.PI * k)
    if (k >= 1) Object.assign(b, { state: 'idle', t: 0, wait: 300 + rnd() * 2200, lift: 0 })
    return false
  }
  if (b.state === 'peck') {
    if (b.t >= PECK_MS) Object.assign(b, { state: 'idle', t: 0, wait: 200 + rnd() * 1800 })
    return false
  }
  // idle: wait, then peck (most often) or hop a little around its spot.
  if (b.t >= b.wait) {
    b.t = 0
    if (rnd() < 0.6) {
      b.state = 'peck'
    } else {
      const to = { x: b.home.x + (rnd() - 0.5) * 36, y: b.home.y + (rnd() - 0.5) * 20 }
      b.dir = to.x < b.x ? -1 : 1
      Object.assign(b, { state: 'hop', from: { x: b.x, y: b.y }, to })
    }
  }
  return false
}

// The head's tilt while pecking (radians, toward the ground in front).
export const peckTilt = (b) => (b.state === 'peck' ? 0.45 * Math.sin(Math.PI * Math.min(1, b.t / PECK_MS)) : 0)
