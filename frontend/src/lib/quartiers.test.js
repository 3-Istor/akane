import { describe, expect, it } from 'vitest'
import {
  addFound,
  BOX,
  breathSeconds,
  changes,
  districtLabel,
  hash,
  LAYOUT,
  lightingDelays,
  MAX_LIGHTING,
  mistLifted,
  misty,
  particlesFor,
  placeLanterns,
  readFound,
  readSeen,
  ringCapacity,
  snapshot,
  sortDistricts,
  tanukiAwake,
  writeSeen,
} from './quartiers.js'

function memoryStorage() {
  const data = new Map()
  return { getItem: (k) => (data.has(k) ? data.get(k) : null), setItem: (k, v) => data.set(k, String(v)) }
}

const lanterns = (n, tier, state = 'U') => Array.from({ length: n }, (_, i) => [`w${tier}-${i}`, tier, state, 0])

function district(id, list, extra = {}) {
  const counts = { total: list.length, U: 0, L: 0, A: 0, R: 0, E: 0, f: 0 }
  list.forEach((l) => (counts[l[2]] += 1))
  return { id, name_jp: '市場', name_fr: 'Le marché', lanterns: list, counts, tiers: [], ...extra }
}

describe('the layout', () => {
  it('has the twelve districts of the content, inside the map', () => {
    const ids = Object.keys(LAYOUT.districts)
    expect(ids).toHaveLength(12)
    for (const d of Object.values(LAYOUT.districts)) {
      expect(d.x - BOX.w).toBeGreaterThanOrEqual(0)
      expect(d.x + BOX.w).toBeLessThanOrEqual(LAYOUT.width)
      expect(d.y + BOX.h).toBeLessThanOrEqual(LAYOUT.height)
    }
  })
})

describe('placeLanterns', () => {
  it('puts every lantern on its ring, inside the district box, ring 1 nearest the centre', () => {
    const list = [...lanterns(22, 1), ...lanterns(22, 2), ...lanterns(20, 3)]
    const placed = placeLanterns(list)
    expect(placed).toHaveLength(64)
    const dist = (p) => Math.hypot((p.x - BOX.w) / LAYOUT.rings[2][0], (p.y - BOX.h) / LAYOUT.rings[2][1])
    const mean = (tier) => {
      const ps = placed.filter((p) => p.tier === tier)
      return ps.reduce((s, p) => s + dist(p), 0) / ps.length
    }
    expect(mean(1)).toBeLessThan(mean(2))
    expect(mean(2)).toBeLessThan(mean(3))
    for (const p of placed) {
      expect(p.x).toBeGreaterThan(0)
      expect(p.x).toBeLessThan(BOX.w * 2)
      expect(p.y).toBeGreaterThan(0)
      expect(p.y).toBeLessThan(BOX.h * 2)
    }
  })

  it('is stable: the same words stand at the same place', () => {
    const list = lanterns(10, 1)
    expect(placeLanterns(list)).toEqual(placeLanterns(list))
    expect(hash('gohan')).toBe(hash('gohan'))
  })

  it('opens a new row when a ring is full', () => {
    const cap = ringCapacity(...LAYOUT.rings[0])
    const placed = placeLanterns(lanterns(cap + 3, 1))
    expect(placed).toHaveLength(cap + 3)
  })
})

describe('since the last visit', () => {
  const map = (states) => ({ districts: [district('marche', Object.entries(states).map(([s, st]) => [s, 1, st, 0]))] })

  it('says nothing on a first visit', () => {
    expect(changes(null, map({ a: 'R' }))).toEqual({ lit: [], warmed: [], since: null })
  })

  it('lists the words newly retained and newly anchored', () => {
    const seen = snapshot(map({ a: 'A', b: 'R', c: 'L', d: 'U' }), '2026-12-01')
    const now = map({ a: 'R', b: 'R', c: 'A', d: 'L' })
    expect(changes(seen, now)).toEqual({ lit: [{ slug: 'a', district: 'marche' }], warmed: [{ slug: 'c', district: 'marche' }], since: '2026-12-01' })
  })

  it('keeps the snapshot on the device', () => {
    const storage = memoryStorage()
    writeSeen(map({ a: 'R' }), '2026-12-05', storage)
    expect(readSeen(storage)).toEqual({ day: '2026-12-05', states: { a: 'R' } })
    expect(readSeen(memoryStorage())).toBe(null)
  })

  it('lights at most twelve one after the other, 90 ms apart', () => {
    const lit = Array.from({ length: 20 }, (_, i) => ({ slug: `s${i}` }))
    const delays = lightingDelays(lit)
    expect(Object.keys(delays)).toHaveLength(MAX_LIGHTING)
    expect(delays.s0).toBe(0)
    expect(delays.s11).toBe(11 * 90)
    expect(delays.s12).toBeUndefined()
  })

  it('lifts the mist once, at the first word seen', () => {
    const before = district('marche', [['a', 1, 'U', 0]])
    const after = district('marche', [['a', 1, 'L', 0]])
    expect(misty(before)).toBe(true)
    expect(misty(after)).toBe(false)
    expect(mistLifted(snapshot({ districts: [before] }), after)).toBe(true)
    expect(mistLifted(snapshot({ districts: [after] }), after)).toBe(false)
  })
})

describe('labels and the list', () => {
  const t = (key, vars = {}) => `${key}:${JSON.stringify(vars)}`

  it('reads every number of a district aloud', () => {
    const d = district('marche', [['a', 1, 'R', 0]])
    d.counts.f = 2
    d.counts.E = 1
    const label = districtLabel(t, d)
    expect(label).toContain('Le marché')
    expect(label).toContain('map.label.retained:{"n":1,"total":1}')
    expect(label).toContain('map.label.fragile:{"n":2}')
    expect(label).toContain('map.label.faded:{"n":1}')
  })

  it('sorts by what needs reviving', () => {
    const a = district('a', [])
    const b = district('b', [])
    b.counts.E = 3
    expect(sortDistricts([a, b], 'revive').map((d) => d.id)).toEqual(['b', 'a'])
    expect(sortDistricts([a, b], 'map').map((d) => d.id)).toEqual(['a', 'b'])
  })
})

describe('small things', () => {
  it('wakes the tanuki once the market\'s first ring is all retained', () => {
    const map = (R) => ({ districts: [{ id: 'marche', tiers: [{ tier: 1, total: 3, R }] }] })
    expect(tanukiAwake(map(3))).toBe(true)
    expect(tanukiAwake(map(2))).toBe(false)
  })

  it('keeps the discoveries on the device, once each', () => {
    const storage = memoryStorage()
    addFound('camphor', storage)
    addFound('camphor', storage)
    expect(readFound(storage)).toEqual(['camphor'])
  })

  it('gives each season at most ten particles, and each district its own breath', () => {
    for (const s of ['hiver', 'printemps', 'ete', 'automne']) for (const p of ['matin', 'nuit']) expect(particlesFor(s, p).count).toBeLessThanOrEqual(10)
    const breaths = Array.from({ length: 12 }, (_, i) => breathSeconds(i))
    breaths.forEach((s) => {
      expect(s).toBeGreaterThanOrEqual(3.6)
      expect(s).toBeLessThanOrEqual(5.4)
    })
  })
})
