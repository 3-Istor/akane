import { describe, expect, it } from 'vitest'
import { birdSpots, birdStep } from './birds.js'
import { TILE, buildGrid } from './map.js'
import { groundResolution, seeded } from './motion.js'

const row = '.'.repeat(40)
const zone = {
  legend: { '.': 'herbe', '#': 'paves' },
  ground: Array.from({ length: 40 }, (_, y) => (y === 20 ? '#'.repeat(40) : row)),
  props: [],
  npcs: [{ npc: 'kon', x: 5, y: 5 }],
  exits: [{ x: 0, y: 0 }],
  spawn: { x: 30, y: 30 },
}

describe('birds', () => {
  it('sit on grass, away from inhabitants, exits and the spawn, six at most', () => {
    const grid = buildGrid(zone)
    const birds = birdSpots(zone, grid, seeded(3))
    expect(birds.length).toBe(6)
    for (const b of birds) {
      const [x, y] = [Math.floor(b.home.x / TILE), Math.floor(b.home.y / TILE)]
      expect(y).not.toBe(20)
      for (const p of [[5, 5], [0, 0], [30, 30]]) expect(Math.max(Math.abs(p[0] - x), Math.abs(p[1] - y))).toBeGreaterThan(2)
    }
    expect(birdSpots({ ...zone, ground: zone.ground.slice(0, 2) }, buildGrid({ ...zone, ground: zone.ground.slice(0, 2) }), seeded(3))).toEqual([])
  })

  it('fly off when the avatar comes close and come back once it has gone', () => {
    const [b] = birdSpots(zone, buildGrid(zone), seeded(5))
    const rnd = seeded(9)
    expect(birdStep(b, 16, { x: b.x + 400, y: b.y }, rnd)).toBe(false)
    expect(birdStep(b, 16, { x: b.x + 20, y: b.y }, rnd)).toBe(true)
    expect(b.dir).toBe(-1) // away from the avatar
    for (let t = 0; t < 1500; t += 16) birdStep(b, 16, { x: b.home.x + 20, y: b.home.y }, rnd)
    expect(b.state).toBe('away')
    for (let t = 0; t < 20000; t += 100) birdStep(b, 100, { x: b.home.x + 20, y: b.home.y }, rnd)
    expect(b.state).toBe('away') // the avatar still stands there
    for (let t = 0; t < 20000; t += 100) birdStep(b, 100, { x: b.home.x + 500, y: b.home.y }, rnd)
    expect(['idle', 'hop', 'peck']).toContain(b.state)
    expect(b.alpha).toBe(1)
  })
})

describe('groundResolution', () => {
  it('caps the village ground at 6 Mpx, and 3 Mpx and 2048 px a side on a small phone', () => {
    const big = groundResolution(3, 1280, 1792, { deviceMemory: 8 })
    expect(1280 * big * 1792 * big).toBeLessThanOrEqual(6e6 + 1)
    const small = groundResolution(3, 1280, 1792, { deviceMemory: 4 })
    expect(1792 * small).toBeLessThanOrEqual(2048)
    expect(1280 * small * 1792 * small).toBeLessThanOrEqual(3e6 + 1)
    expect(groundResolution(2, 400, 300, {})).toBe(2)
  })
})
