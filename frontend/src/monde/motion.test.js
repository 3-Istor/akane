import { describe, expect, it } from 'vitest'
import { LISIERE_DIM, clampCamera, dimColor, follow, hop, light, lisiereRect, lisiereWanted, makeFpsWatch, outsideZone, particles, seeded, turn, zoomFor } from './motion.js'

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
    // The roof and the footing count: a sheet of 420 px shrinks the room so they stay above it.
    expect(roomZoom(390, 844, 420, 320, 256)).toBeCloseTo((844 - 420 - 72 - 8) / (256 + 76))
    // A very tall sheet never makes it smaller than 80 % of the width: the camera pans instead.
    expect(roomZoom(390, 844, 600, 320, 256)).toBeCloseTo(0.8 * (382 / 320))
  })
  it('centres the room in the free part, or pans to the focus', async () => {
    const { roomCamera, roomZoom } = await import('./motion.js')
    // No sheet: the diorama (roof -60 to footing 272) is centred between the header (72) and the bottom (844).
    const z = roomZoom(390, 844, 0, 320, 256)
    const c = roomCamera(390, 844, 0, z, 320, 256)
    const screenOf = (wy) => 844 / 2 + (wy - c.y) * z
    expect((screenOf(-60) + screenOf(272)) / 2).toBeCloseTo((72 + 844) / 2)
    // A tall sheet: the focus row (y = 230, the genkan) stays in the free part, the roof goes under the header.
    const inset = 600
    const zt = roomZoom(390, 844, inset, 320, 256)
    const ct = roomCamera(390, 844, inset, zt, 320, 256, 230)
    const at = (wy) => 844 / 2 + (wy - ct.y) * zt
    expect(at(230)).toBeGreaterThan(72)
    expect(at(230)).toBeLessThan(844 - inset)
    // Never past the footing: the free part's bottom shows the footing's bottom, not the void below it.
    expect(at(272)).toBeCloseTo(844 - inset)
    // A focus near the roof shows the roof at the top of the free part.
    const cr = roomCamera(390, 844, inset, zt, 320, 256, 0)
    expect(844 / 2 + (-60 - cr.y) * zt).toBeCloseTo(72)
  })
  it('lets the steam rise and fade', async () => {
    const { steam } = await import('./motion.js')
    expect(steam(0).alpha).toBeCloseTo(0)
    expect(steam(1200).y).toBeCloseTo(-7)
    expect(steam(1200).alpha).toBeCloseTo(0.55)
  })
})

describe('la lisière', () => {
  it('is drawn on a screen in landscape only, never in a room', () => {
    expect(lisiereWanted(1440, 900)).toBe(true)
    expect(lisiereWanted(1024, 768)).toBe(true)
    expect(lisiereWanted(390, 844)).toBe(false)
    expect(lisiereWanted(1440, 900, true)).toBe(false)
  })
  it('dims the light of the hour channel by channel', () => {
    expect(dimColor(0xffffff, 0.5)).toBe(0x808080)
    expect(dimColor(0x7a86b4, 1)).toBe(0x7a86b4)
    expect(dimColor(light('jour').scene, LISIERE_DIM)).toBeLessThan(0xffffff)
  })
  it('covers the view with a margin', () => {
    expect(lisiereRect(100, 200, 400, 300, 10)).toEqual({ x: -110, y: 40, w: 420, h: 320 })
  })
  it('knows a point outside the zone', () => {
    expect(outsideZone(-1, 5, 512, 960)).toBe(true)
    expect(outsideZone(512, 5, 512, 960)).toBe(true)
    expect(outsideZone(10, 959, 512, 960)).toBe(false)
  })
})
