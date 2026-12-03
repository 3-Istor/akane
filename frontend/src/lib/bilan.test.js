import { describe, expect, it } from 'vitest'
import en from '../i18n/en.js'
import fr from '../i18n/fr.js'
import { setLanguage } from '../i18n/index.js'
import { parsePath } from '../router.js'
import {
  adviceText,
  bars,
  FAMILY_ADVICE,
  familyName,
  filterCounts,
  filterWords,
  FILTERS,
  kanjiOf,
  linePoints,
  pathOf,
  reasonText,
  seconds,
  stageSegments,
} from './bilan.js'

const rows = [
  { slug: 'a', tags: ['leech', 'golden'] },
  { slug: 'b', tags: ['sound_not_kanji'] },
  { slug: 'c', tags: [] },
]

describe('bilan helpers', () => {
  it('filter the words by tag and count them', () => {
    expect(filterWords(rows, 'all')).toHaveLength(3)
    expect(filterWords(rows, 'leech').map((r) => r.slug)).toEqual(['a'])
    expect(filterWords(null, 'leech')).toEqual([])
    expect(filterCounts(rows)).toMatchObject({ all: 3, leech: 1, golden: 1, sound_not_kanji: 1, confused: 0 })
  })

  it('word the advice and the reasons in both languages', () => {
    setLanguage('fr')
    expect(adviceText({ code: 'family', id: 'days' })).toMatch(/jours de la semaine/)
    expect(adviceText({ code: 'family', id: 'food-drink' })).toMatch(/Cuisine et boissons/)
    expect(adviceText({ code: 'looked_up', n: 2 })).toMatch(/^2 mots/)
    expect(adviceText({ code: 'unknown' })).toBe('')
    expect(reasonText({ code: 'confused', with: ['ni'] })).toBe('confondu avec ni')
    expect(reasonText({ code: 'lapses', n: 3 })).toMatch(/3 fois/)
    expect(seconds(2400, 'fr')).toBe('2,4 s')
    setLanguage('en')
    expect(adviceText({ code: 'leech', n: 1 })).toMatch(/^1 word resists/)
    expect(familyName('counters')).toBe('Counters')
    expect(seconds(2400, 'en')).toBe('2.4 s')
    setLanguage(null)
  })

  it('have a text for every filter, tag, family advice and theme', () => {
    for (const dict of [fr, en]) {
      for (const f of FILTERS) {
        expect(dict).toHaveProperty([`bilan.filter.${f}`])
        expect(dict).toHaveProperty([`bilan.filter.${f}.hint`])
        if (f !== 'all') expect(dict).toHaveProperty([`bilan.filter.${f}.todo`])
        if (f !== 'all') expect(dict).toHaveProperty([`bilan.tag.${f}`])
      }
      for (const id of FAMILY_ADVICE) expect(dict).toHaveProperty([`bilan.advice.family.${id}`])
      for (const theme of ['people-family', 'food-drink', 'time', 'numbers-counters', 'places-travel', 'actions',
        'house-objects', 'school-work', 'adjectives', 'nature-weather', 'expressions', 'culture-history']) {
        expect(dict).toHaveProperty([`bilan.family.${theme}`])
      }
    }
  })

  it('draw charts: points with gaps, bars and stages', () => {
    const points = linePoints([0, null, 10], { width: 100, height: 50, top: 0, bottom: 0 })
    expect(points[0]).toMatchObject({ x: 0, y: 50 })
    expect(points[1].y).toBeNull()
    expect(points[2]).toMatchObject({ x: 100, y: 0 })
    expect(pathOf(points)).toBe('M0.0,50.0M100.0,0.0')
    const b = bars([{ v: 4, a: 1 }, { v: 2, a: 5 }], 'v', 'a')
    expect(b[0]).toMatchObject({ ratio: 1, partRatio: 0.25 })
    expect(b[1].part).toBe(2) // never more than the bar
    const s = stageSegments({ new: 1, solid: 3 })
    expect(s.find((x) => x.key === 'solid').share).toBe(0.75)
  })

  it('find the kanji of a word', () => {
    expect(kanjiOf('女の人')).toEqual(['女', '人'])
    expect(kanjiOf('すし')).toEqual([])
  })

  it('route the screen and its views', () => {
    expect(parsePath('#/bilan')).toEqual({ name: 'bilan', params: {} })
    expect(parsePath('#/bilan/mots?f=leech')).toEqual({ name: 'bilanView', params: { view: 'mots' } })
    expect(parsePath('#/bilan/mot/onnanohito')).toEqual({ name: 'bilanWord', params: { slug: 'onnanohito' } })
  })
})
