// Les quartiers du sanctuaire (docs/superpowers/specs/2026-12-05-quartiers.md): where each lantern stands on the
// map, what changed since the last visit, the labels read aloud. Pure functions, tested in quartiers.test.js.
// The map's geography comes from tools/art/quartiers.py (quartiers-layout.json), the same as the backdrop.
import LAYOUT from './quartiers-layout.json'

export { LAYOUT }

export const STATES = ['U', 'L', 'A', 'R']
export const FRAGILE = 1
export const FADED = 2
// Half the width and height of each district's box on the map (its rings fit inside).
export const BOX = { w: 60, h: 44 }
const SPACING = 5.4 // px between two lanterns on a ring
const SEEN_KEY = 'akane.map.seen'
const FOUND_KEY = 'akane.map.found'
export const MAX_LIGHTING = 12
export const LIGHT_GAP_MS = 90

// A small stable hash (FNV-1a): the same slug always gets the same small offset, so the rows look hand-placed.
export function hash(text) {
  let h = 2166136261
  for (let i = 0; i < text.length; i++) {
    h ^= text.charCodeAt(i)
    h = Math.imul(h, 16777619)
  }
  return h >>> 0
}

function perimeter(rx, ry) {
  // Ramanujan's approximation
  return Math.PI * (3 * (rx + ry) - Math.sqrt((3 * rx + ry) * (rx + 3 * ry)))
}

export function ringCapacity(rx, ry) {
  return Math.max(6, Math.floor(perimeter(rx, ry) / SPACING))
}

// Each lantern of a district on its ring (tier 1 nearest the motif), as [x, y] in the district's box (centre at
// BOX.w, BOX.h). A ring that overflows goes on in a new row just outside ("a new alley").
export function placeLanterns(lanterns, rings = LAYOUT.rings) {
  const out = []
  const byTier = [1, 2, 3].map((tier) => lanterns.filter((l) => l[1] === tier))
  let extra = 0
  byTier.forEach((row, i) => {
    let rest = row
    let [rx, ry] = rings[Math.min(i, rings.length - 1)]
    if (i === rings.length - 1) {
      rx += extra
      ry += extra * 0.7
    }
    while (rest.length) {
      const cap = ringCapacity(rx, ry)
      const part = rest.slice(0, cap)
      rest = rest.slice(cap)
      const start = Math.PI / 2 + i * 0.37 // from the bottom, each ring a little turned
      part.forEach((l, k) => {
        const a = start + (2 * Math.PI * k) / part.length
        const h = hash(l[0])
        const jx = ((h & 0xff) / 255 - 0.5) * 1.6
        const jy = (((h >> 8) & 0xff) / 255 - 0.5) * 1.6
        out.push({ slug: l[0], tier: l[1], state: l[2], flags: l[3], x: BOX.w + rx * Math.cos(a) + jx, y: BOX.h + ry * Math.sin(a) + jy })
      })
      if (rest.length) {
        rx += 8
        ry += 5.6
        if (i < rings.length - 1) extra += 8
      }
    }
  })
  return out
}

export const isFragile = (l) => (l.flags & FRAGILE) !== 0 && l.state !== 'U'
export const isFaded = (l) => (l.flags & FADED) !== 0

// ---------------------------------------------------------------- since the last visit

export function readSeen(storage = globalThis.localStorage) {
  try {
    const raw = JSON.parse(storage?.getItem(SEEN_KEY) ?? 'null')
    return raw && typeof raw.states === 'object' && raw.states ? raw : null
  } catch {
    return null
  }
}

export function snapshot(map, day) {
  const states = {}
  for (const d of map?.districts ?? []) for (const l of d.lanterns ?? []) states[l[0]] = l[2]
  return { day, states }
}

export function writeSeen(map, day, storage = globalThis.localStorage) {
  try {
    storage?.setItem(SEEN_KEY, JSON.stringify(snapshot(map, day)))
  } catch {
    // Private mode: the lanterns simply do not light up again next time.
  }
}

const RANK = { U: 0, L: 1, A: 2, R: 3 }

// What lit up since the last visit: words now retained that were not (lit), words now anchored that were only
// embers or unseen (warmed). Nothing on a first visit (no snapshot): the map is simply as it is.
export function changes(seen, map) {
  const lit = []
  const warmed = []
  if (!seen?.states) return { lit, warmed, since: null }
  for (const d of map?.districts ?? []) {
    for (const l of d.lanterns ?? []) {
      const before = seen.states[l[0]] ?? 'U'
      if (l[2] === 'R' && before !== 'R') lit.push({ slug: l[0], district: d.id })
      else if (l[2] === 'A' && RANK[before] < RANK.A) warmed.push({ slug: l[0], district: d.id })
    }
  }
  return { lit, warmed, since: seen.day ?? null }
}

// The lanterns that play their lighting: the first MAX_LIGHTING one after the other, LIGHT_GAP_MS apart; the
// others are simply lit.
export function lightingDelays(lit) {
  const delays = {}
  lit.slice(0, MAX_LIGHTING).forEach((l, i) => {
    delays[l.slug] = i * LIGHT_GAP_MS
  })
  return delays
}

// A district never seen is in the mist; the mist lifts (once) at the first word seen.
export const misty = (d) => (d?.counts?.total ?? 0) > 0 && d.counts.U === d.counts.total

export function mistLifted(seen, d) {
  if (!seen?.states || misty(d)) return false
  return (d.lanterns ?? []).every((l) => (seen.states[l[0]] ?? 'U') === 'U')
}

// ---------------------------------------------------------------- the map's secrets ("Mes découvertes")

export function readFound(storage = globalThis.localStorage) {
  try {
    const raw = JSON.parse(storage?.getItem(FOUND_KEY) ?? '[]')
    return Array.isArray(raw) ? raw.filter((x) => typeof x === 'string') : []
  } catch {
    return []
  }
}

export function addFound(id, storage = globalThis.localStorage) {
  const found = readFound(storage)
  if (found.includes(id)) return found
  const next = [...found, id]
  try {
    storage?.setItem(FOUND_KEY, JSON.stringify(next))
  } catch {
    // kept for this visit only
  }
  return next
}

// The market's lantern hides Obaachan's sleeping tanuki once its whole first ring is retained.
export function tanukiAwake(map) {
  const market = map?.districts?.find((d) => d.id === 'marche')
  const ring = market?.tiers?.find((x) => x.tier === 1)
  return Boolean(ring && ring.total > 0 && ring.R === ring.total)
}

// ---------------------------------------------------------------- words, labels, the list

// The district's label for a screen reader: "Le marché, cuisine et boissons : 18 retenus sur 65, 4 fragiles, 2 à raviver".
export function districtLabel(t, d) {
  const c = d.counts
  const parts = [t('map.label.retained', { n: c.R, total: c.total })]
  if (c.A) parts.push(t('map.label.anchored', { n: c.A }))
  if (c.L) parts.push(t('map.label.learning', { n: c.L }))
  if (c.f) parts.push(t('map.label.fragile', { n: c.f }))
  if (c.E) parts.push(t('map.label.faded', { n: c.E }))
  return `${d.name_fr} (${d.name_jp}) : ${parts.join(', ')}`
}

export const LIST_SORTS = ['map', 'revive', 'retained']

export function sortDistricts(districts, by = 'map') {
  const list = [...(districts ?? [])]
  if (by === 'revive') list.sort((a, b) => b.counts.E + b.counts.f - (a.counts.E + a.counts.f))
  else if (by === 'retained') list.sort((a, b) => b.counts.R / (b.counts.total || 1) - a.counts.R / (a.counts.total || 1))
  return list
}

// Kon's place beside a district (from the layout), in map units.
export function konSpot(id) {
  const d = LAYOUT.districts[id]
  return d ? { x: d.kon[0], y: d.kon[1] } : { x: LAYOUT.shrine[0], y: LAYOUT.shrine[1] + 50 }
}

// The few particles of the season (at most 10): snow, petals, fireflies on a summer evening, maple leaves.
export function particlesFor(season, part) {
  if (season === 'hiver') return { kind: 'snow', count: 10 }
  if (season === 'printemps') return { kind: 'petal', count: 8 }
  if (season === 'ete') return part === 'soir' || part === 'nuit' ? { kind: 'firefly', count: 9 } : { kind: 'none', count: 0 }
  return { kind: 'leaf', count: 7 }
}

// Breathing of each district's retained lanterns: its own duration (3.6 s to 5.4 s), so nothing beats together.
export function breathSeconds(index) {
  return 3.6 + ((index * 7) % 10) * 0.2
}
