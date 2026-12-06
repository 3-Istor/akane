import { describe, expect, it } from 'vitest'
import { HOUSE_STRINGS } from './houseStrings.js'
import { presentNpcs } from './quest.js'
import { listenUrl } from '../components/monde/Steps.jsx'
import { drawerOf, whyText } from '../components/monde/House.jsx'

describe('the house', () => {
  it('has the same strings in French and English', () => {
    expect(Object.keys(HOUSE_STRINGS.en).sort()).toEqual(Object.keys(HOUSE_STRINGS.fr).sort())
    for (const text of [...Object.values(HOUSE_STRINGS.fr), ...Object.values(HOUSE_STRINGS.en)]) expect(text).not.toContain(String.fromCharCode(0x2014))
  })

  it('shows Gen-san at your house only during chapter 3, and away from his spot then', () => {
    const npcs = [{ npc: 'gensan', during: 'pilote-3-isu' }, { npc: 'kon' }]
    const village = [{ npc: 'gensan', away_during: 'pilote-3-isu' }]
    expect(presentNpcs(npcs, { 'pilote-3-isu': { status: 'hidden' } }).map((n) => n.npc)).toEqual(['kon'])
    expect(presentNpcs(npcs, { 'pilote-3-isu': { status: 'open' } }).map((n) => n.npc)).toEqual(['gensan', 'kon'])
    expect(presentNpcs(npcs, { 'pilote-3-isu': { status: 'done' } }).map((n) => n.npc)).toEqual(['kon'])
    expect(presentNpcs(village, { 'pilote-3-isu': { status: 'active' } })).toEqual([])
    expect(presentNpcs(village, { 'pilote-3-isu': { status: 'done' } })).toHaveLength(1)
  })

  it('groups the bag by object and says why a ghost is red', () => {
    const items = { tsukue: { id: 'tsukue', place: 'floor' }, yunomi: { id: 'yunomi', place: 'table' }, sakana: { id: 'x', place: 'none' } }
    const pieces = [{ id: 1, item: 'yunomi', x: null }, { id: 2, item: 'yunomi', x: null }, { id: 3, item: 'tsukue', x: 2, y: 2 }, { id: 4, item: 'sakana', x: null }]
    expect(drawerOf(pieces, items)).toEqual([{ item: items.yunomi, ids: [1, 2] }])
    const t = (key) => key
    expect(whyText(t, { ok: false, code: 'surface' }, items.yunomi)).toBe('house.why.surface.table')
    expect(whyText(t, { ok: false, code: 'overlap' }, items.yunomi)).toBe('house.why.overlap')
    expect(whyText(t, { ok: true }, items.yunomi)).toBe('house.ok')
  })

  it('plays Suzu by an opaque name, only when its file is listed', () => {
    const step = { sound: 'abc123', whisper: 'さかな' }
    expect(listenUrl(step, new Set(['ecoute/abc123']))).toBe('/audio/monde/ecoute/abc123.m4a')
    expect(listenUrl(step, new Set())).toBeNull()
    expect(JSON.stringify(step)).not.toContain('sakana')
  })
})
