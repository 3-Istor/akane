import { describe, expect, it } from 'vitest'
import { mix, waterNear } from './ambience.js'

describe('the ambience of the village', () => {
  it('mixes its layers by hour, season and weather', () => {
    expect(mix({ daypart: 'matin', season: 'printemps' }).birds).toBeGreaterThan(0)
    expect(mix({ daypart: 'nuit', season: 'printemps' }).birds).toBe(0)
    expect(mix({ daypart: 'jour', season: 'ete' }).cicadas).toBeGreaterThan(0)
    expect(mix({ daypart: 'jour', season: 'ete', weather: 'pluie' }).cicadas).toBe(0)
    expect(mix({ daypart: 'soir', season: 'automne' }).crickets).toBeGreaterThan(0)
    expect(mix({ daypart: 'jour', season: 'automne' }).crickets).toBe(0)
    expect(mix({ weather: 'pluie' }).rain).toBeGreaterThan(0)
    expect(mix({ water: 1 }).river).toBe(1)
    expect(mix({ indoor: true, water: 1, daypart: 'matin', season: 'ete' })).toMatchObject({ river: 0, birds: 0, cicadas: 0 })
  })
  it('hears the river only near the water', () => {
    const zone = { legend: { '.': 'herbe', '~': 'eau' }, ground: ['..........', '..........', '~~~~~~~~~~', '..........'] }
    expect(waterNear(zone, [3, 1])).toBe(1)
    expect(waterNear(zone, [3, 0])).toBeLessThan(1)
    expect(waterNear({ legend: { '.': 'herbe' }, ground: ['....'] }, [1, 0])).toBe(0)
  })
})
