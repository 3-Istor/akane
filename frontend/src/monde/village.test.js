import { describe, expect, it } from 'vitest'
import { areaAt, clockHolds, closedAreas, dailyOpen, emoteSecretsNear, garlandLit, garlands, inHours, meltScale, parisClock, placeSecretsNear, secretsOf, zoneNow } from './village.js'

const at = (iso) => new Date(iso)

describe('the clock of Paris', () => {
  it('reads the hour of Paris, not the device', () => {
    expect(parisClock(at('2026-12-07T11:05:00Z'))).toMatchObject({ hhmm: '12:05', mmdd: '12-07', weekday: 'lun', month: 12, hour: 12 })
    expect(parisClock(at('2026-07-01T22:30:00Z'))).toMatchObject({ hhmm: '00:30', mmdd: '07-02' })
  })
  it('wraps hours over midnight', () => {
    expect(inHours('23:10', ['20:00', '04:00'])).toBe(true)
    expect(inHours('04:00', ['20:00', '04:00'])).toBe(false)
    expect(inHours('12:14', ['12:00', '12:15'])).toBe(true)
    expect(inHours('12:15', ['12:00', '12:15'])).toBe(false)
  })
  it('holds an inhabitant to his hours and a prop to its season and weather', () => {
    const noon = { now: at('2026-12-07T11:05:00Z') }
    expect(clockHolds({ hours: ['12:00', '12:15'] }, noon)).toBe(true)
    expect(clockHolds({ hours: ['12:15', '12:00'] }, noon)).toBe(false)
    expect(clockHolds({ season_in: ['hiver'] }, noon)).toBe(true)
    expect(clockHolds({ weather_in: ['pluie'] }, { ...noon, weather: 'clair' })).toBe(false)
    expect(clockHolds({ weekday_in: ['lun'] }, noon)).toBe(true)
    expect(clockHolds({ full_moon: true }, { ...noon, fullMoon: false })).toBe(false)
    expect(clockHolds(undefined, noon)).toBe(true)
  })
})

const ZONE = {
  id: 'village',
  areas: [{ id: 'kissaten', x: 25, y: 28, w: 6, h: 4, opens_at: 50 }],
  props: [
    { id: 'brume-kissaten', fog: 'kissaten', x: 24, y: 29 },
    { id: 'neko', x: 25, y: 30, when: { weather_in: ['pluie'] } },
    { id: 'yukidaruma', x: 25, y: 17, when: { season_in: ['hiver'] }, melt: ['12-01', '02-28'] },
    { id: 'guirlande', x: 2, y: 22, district: 'marche' },
  ],
  npcs: [
    { npc: 'yuki', x: 30, y: 30 },
    { npc: 'rai', x: 11, y: 26, when: { hours: ['12:15', '12:00'] } },
    { npc: 'rai', x: 21, y: 16, when: { hours: ['12:00', '12:15'] } },
  ],
  places: [{ id: 'riviere', x: 14, y: 46 }],
}

describe('the mist', () => {
  it('keeps closed areas, their sign and who stands in them', () => {
    const closed = { kissaten: { open: false, left: 29 } }
    expect(closedAreas(ZONE, closed)).toEqual([{ ...ZONE.areas[0], left: 29 }])
    expect(areaAt(closedAreas(ZONE, closed), 27, 31)?.id).toBe('kissaten')
    expect(areaAt(closedAreas(ZONE, closed), 24, 29)).toBeNull()
    const z = zoneNow(ZONE, closed, { now: at('2026-12-07T11:05:00Z'), weather: 'pluie' })
    expect(z.fog.map((a) => a.id)).toEqual(['kissaten'])
    expect(z.npcs.map((n) => `${n.npc}@${n.x}`)).toEqual(['rai@21']) // Yuki under the mist, Rai on the square at noon
    expect(z.props.map((p) => p.id)).toEqual(['brume-kissaten', 'neko', 'yukidaruma', 'guirlande'])
    const open = zoneNow(ZONE, { kissaten: { open: true, left: 0 } }, { now: at('2026-07-07T09:00:00Z'), weather: 'clair' })
    expect(open.fog).toEqual([])
    expect(open.props.map((p) => p.id)).toEqual(['guirlande']) // no sign, no cat in the sun, no snowman in July
    expect(open.npcs.map((n) => `${n.npc}@${n.x}`)).toEqual(['yuki@30', 'rai@11'])
  })
  it('melts the snowman day by day', () => {
    expect(meltScale(['12-01', '02-28'], at('2026-12-01T10:00:00Z'))).toBe(1)
    const mid = meltScale(['12-01', '02-28'], at('2027-01-14T10:00:00Z'))
    expect(mid).toBeLessThan(0.8)
    expect(mid).toBeGreaterThan(0.7)
    expect(meltScale(['12-01', '02-28'], at('2027-02-28T10:00:00Z'))).toBeCloseTo(0.55)
  })
})

describe('the garlands', () => {
  it('light a lantern per share of retained words, never more than true', () => {
    expect(garlandLit({ counts: { total: 60, R: 0 } }, 5)).toBe(0)
    expect(garlandLit({ counts: { total: 60, R: 3 } }, 5)).toBe(1)
    expect(garlandLit({ counts: { total: 60, R: 30 } }, 5)).toBe(2)
    expect(garlandLit({ counts: { total: 60, R: 60 } }, 7)).toBe(7)
    expect(garlands(ZONE, { districts: [{ id: 'marche', counts: { total: 70, R: 35 } }] }, () => 7)).toEqual({ guirlande: 3 })
  })
})

describe('the secrets', () => {
  const content = {
    secrets: [
      { id: 'chagama', zone: 'village', prop: 'chagama', radius: 2, taps: 3 },
      { id: 'rai-midi', zone: 'village', npc: 'rai', radius: 2, taps: 1 },
      { id: 'hotaru', zone: 'village', place: 'riviere', radius: 4, taps: 1 },
      { id: 'shika-ojigi', zone: 'village', npc: 'yuki', radius: 2, taps: 1, emote: 'bow' },
    ],
    quests: { 'd-tsuru-origami': { id: 'd-tsuru-origami', giver: 'tsuru' } },
    npcs: { tsuru: { name_jp: 'ツル' } },
  }
  it('finds what hides in a touched thing, a place near, an emote', () => {
    expect(secretsOf(content, 'village', { kind: 'prop', id: 'chagama' }).map((s) => s.id)).toEqual(['chagama'])
    expect(secretsOf(content, 'village', { kind: 'npc', npc: 'rai' }).map((s) => s.id)).toEqual(['rai-midi'])
    expect(secretsOf(content, 'sanctuaire', { kind: 'npc', npc: 'rai' })).toEqual([])
    expect(placeSecretsNear(content, ZONE, [16, 49]).map((s) => s.id)).toEqual(['hotaru'])
    expect(placeSecretsNear(content, ZONE, [19, 4])).toEqual([])
    expect(emoteSecretsNear(content, ZONE, 'bow', [29, 30]).map((s) => s.id)).toEqual(['shika-ojigi'])
    expect(emoteSecretsNear(content, ZONE, 'wave', [29, 30])).toEqual([])
  })
  it('says the request of the day still to do', () => {
    expect(dailyOpen({ daily: [{ quest: 'd-tsuru-origami', done: false }] }, content)?.npc?.name_jp).toBe('ツル')
    expect(dailyOpen({ daily: [{ quest: 'd-tsuru-origami', done: true }] }, content)).toBeNull()
  })
})
