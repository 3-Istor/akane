import { describe, expect, it } from 'vitest'
import { clampCamera, follow, hop, light, makeFpsWatch, particles, seeded, turn, zoomFor } from './motion.js'

describe('hop', () => {
  it('rises and lands once a tile', () => {
    expect(hop(0).y).toBeCloseTo(0)
    expect(hop(16).y).toBeCloseTo(-5)
    expect(hop(32).y).toBeCloseTo(0)
    expect(hop(16).shadow).toBeLessThan(1)
  })

  it('squashes a little on landing only', () => {
    expect(hop(8).sy).toBe(1)
    const landing = hop(30)
    expect(landing.sy).toBeLessThan(1)
    expect(landing.sx).toBeGreaterThan(1)
  })
})

describe('camera', () => {
  it('eases toward the target the same at 30 and 60 fps', () => {
    const at60 = follow(follow(0, 100, 1000 / 60), 100, 1000 / 60)
    const at30 = follow(0, 100, 1000 / 30)
    expect(at30).toBeCloseTo(at60, 5)
    expect(follow(0, 100, 16, true)).toBe(100)
  })

  it('stays inside the zone', () => {
    expect(clampCamera(10, 390, 512)).toBe(195)
    expect(clampCamera(500, 390, 512)).toBe(317)
    expect(clampCamera(100, 600, 512)).toBe(256)
  })

  it('zooms to about 11 tiles on a phone, the whole width when wide', () => {
    expect(zoomFor('proche', 390, 844, 512, 960)).toBeGreaterThan(1.05)
    expect(zoomFor('large', 390, 844, 512, 960)).toBeCloseTo(390 / 512)
    expect(zoomFor('proche', 2000, 1200, 512, 960)).toBe(2.2)
  })

  it('turns through zero like a card', () => {
    expect(turn(1, -1, 0.5)).toBe(0)
    expect(turn(1, -1, 2)).toBe(-1)
  })
})

describe('light and particles', () => {
  it('lights the lanterns in the evening and at night only', () => {
    expect(light('jour').halo).toBe(0)
    expect(light('matin').halo).toBe(0)
    expect(light('nuit').halo).toBeGreaterThan(light('soir').halo)
    expect(light('???')).toBe(light('jour'))
  })

  it('snows in winter, never under reduced motion, half in economy', () => {
    expect(particles('hiver', 'jour').kind).toBe('snow')
    expect(particles('ete', 'nuit').kind).toBe('firefly')
    expect(particles('hiver', 'jour', { reduced: true }).count).toBe(0)
    expect(particles('hiver', 'jour', { economy: true }).count).toBe(28)
    for (const s of ['printemps', 'ete', 'automne', 'hiver']) expect(particles(s, 'jour').count).toBeLessThanOrEqual(60)
  })
})

describe('economy watch', () => {
  it('switches after three seconds under 40 fps, not before', () => {
    const watch = makeFpsWatch()
    let on = false
    for (let i = 0; i < 60; i += 1) on = watch.frame(1000 / 30) || on // 2 s at 30 fps
    expect(on).toBe(false)
    for (let i = 0; i < 40; i += 1) on = watch.frame(1000 / 30) || on
    expect(on).toBe(true)
  })

  it('stays off at 60 fps', () => {
    const watch = makeFpsWatch()
    let on = false
    for (let i = 0; i < 600; i += 1) on = watch.frame(1000 / 60) || on
    expect(on).toBe(false)
    expect(watch.fps).toBeCloseTo(60, 0)
  })
})

it('seeded random is deterministic', () => {
  const a = seeded(42)
  const b = seeded(42)
  expect([a(), a()]).toEqual([b(), b()])
})

describe('the house', () => {
  it('takes the @2x atlas on small phones and @3x on sharp screens', async () => {
    const { atlasScale } = await import('./motion.js')
    expect(atlasScale(3, { deviceMemory: 8 })).toBe(3)
    expect(atlasScale(3, { deviceMemory: 4 })).toBe(2)
    expect(atlasScale(2, { deviceMemory: 8 })).toBe(2)
  })
  it('shows the whole room above the sheet', async () => {
    const { roomZoom } = await import('./motion.js')
    expect(roomZoom(390, 844, 0, 320, 256)).toBeCloseTo(382 / 320)
    expect(roomZoom(390, 844, 500, 320, 256)).toBeCloseTo((844 - 500 - 72) / 256)
  })
  it('lets the steam rise and fade', async () => {
    const { steam } = await import('./motion.js')
    expect(steam(0).alpha).toBeCloseTo(0)
    expect(steam(1200).y).toBeCloseTo(-7)
    expect(steam(1200).alpha).toBeCloseTo(0.55)
  })
})
