import { describe, expect, it } from 'vitest'
import en from '../i18n/en.js'
import fr from '../i18n/fr.js'
import { setLanguage } from '../i18n/index.js'
import {
  COMPANIONS,
  FACTS,
  FORTUNES,
  GREETINGS,
  companionForTheme,
  companionsMet,
  daypart,
  dayKey,
  nextFact,
  omikujiFor,
  sceneName,
  storyScene,
  themeLabel,
  LUCKY_ITEMS,
  season,
} from './universe.js'

const at = (h, m = 0) => new Date(2026, 11, 1, h, m)

describe('daypart', () => {
  it.each([
    [4, 59, 'nuit'],
    [5, 0, 'matin'],
    [10, 59, 'matin'],
    [11, 0, 'jour'],
    [16, 59, 'jour'],
    [17, 0, 'soir'],
    [19, 59, 'soir'],
    [20, 0, 'nuit'],
    [0, 0, 'nuit'],
  ])('%i:%i is %s', (h, m, part) => {
    expect(daypart(at(h, m))).toBe(part)
  })

  it('has a greeting for every part', () => {
    for (const part of ['matin', 'jour', 'soir', 'nuit']) expect(GREETINGS[part].jp).toBeTruthy()
  })
})

describe('facts', () => {
  it('wraps round', () => {
    expect(nextFact(0)).toBe(1)
    expect(nextFact(FACTS.length - 1)).toBe(0)
  })

  it('has every anecdote in both languages', () => {
    for (const f of FACTS) {
      expect(fr[f]).toBeTruthy()
      expect(en[f]).toBeTruthy()
    }
  })
})

describe('omikuji', () => {
  it('is the same all day and stable', () => {
    expect(omikujiFor('2026-12-01')).toEqual(omikujiFor('2026-12-01'))
  })

  it('varies across days', () => {
    const ranks = new Set()
    for (let d = 1; d <= 28; d++) ranks.add(omikujiFor(`2026-02-${String(d).padStart(2, '0')}`).fortune.jp)
    expect(ranks.size).toBeGreaterThan(5)
  })

  it('always gives a fortune and an item', () => {
    for (let d = 1; d <= 60; d++) {
      const { fortune, item } = omikujiFor(`k${d}`)
      expect(FORTUNES).toContain(fortune)
      expect(item.jp).toBeTruthy()
    }
  })

  it('never draws bad luck', () => {
    for (const f of FORTUNES) expect(f.rank).not.toMatch(/凶/)
  })

  it('formats the local day', () => {
    expect(dayKey(new Date(2026, 0, 5, 23, 30))).toBe('2026-01-05')
  })
})

describe('companions', () => {
  it('maps themes to their storyteller', () => {
    expect(companionForTheme('cuisine').id).toBe('obaachan')
    expect(companionForTheme('thé').id).toBe('yuki')
    expect(companionForTheme('histoire').id).toBe('gensan')
    expect(companionForTheme('quotidien').id).toBe('ken')
    expect(companionForTheme('inconnu').id).toBe('ken')
  })

  it('meets Kon at once and the others through read stories', () => {
    const met = companionsMet([
      { theme: 'cuisine', read: true },
      { theme: 'thé', read: false },
    ])
    expect(met.filter((c) => c.met).map((c) => c.id)).toEqual(['kon', 'obaachan'])
    expect(companionsMet().filter((c) => c.met)).toHaveLength(1)
    expect(met).toHaveLength(COMPANIONS.length)
  })
})

describe('season', () => {
  it.each([
    [0, 'hiver'],
    [1, 'hiver'],
    [2, 'printemps'],
    [4, 'printemps'],
    [5, 'ete'],
    [7, 'ete'],
    [8, 'automne'],
    [10, 'automne'],
    [11, 'hiver'],
  ])('month index %i is %s', (month, name) => {
    expect(season(new Date(2026, month, 15))).toBe(name)
  })

  it('names the scene file', () => {
    expect(sceneName('automne', 'nuit')).toBe('scene-nuit')
    expect(sceneName('hiver', 'matin')).toBe('scene-hiver-matin')
  })
})

describe('storyScene', () => {
  it('gives the kitchen to cooking stories only', () => {
    expect(storyScene('cuisine')).toBe('scene-cuisine')
    expect(storyScene('thé')).toBeNull()
  })
})

describe('texts in the dictionaries', () => {
  it('has every greeting, fortune, lucky item and companion line in both languages', () => {
    const keys = [
      ...Object.keys(GREETINGS).map((p) => `greeting.${p}`),
      ...FORTUNES.flatMap((f) => [f.key, `omikuji.rank.${f.rankKey}`]),
      ...LUCKY_ITEMS.map((i) => i.key),
      ...COMPANIONS.map((c) => `companion.${c.id}.role`),
      ...COMPANIONS.filter((c) => c.id !== 'kon').map((c) => `companion.${c.id}.hint`),
    ]
    for (const key of keys) {
      expect(fr, key).toHaveProperty([key])
      expect(en, key).toHaveProperty([key])
    }
  })

  it('names story themes in the language shown, and keeps an unknown one as it is', () => {
    expect(themeLabel('thé')).toBe('thé')
    setLanguage('en')
    expect(themeLabel('thé')).toBe('tea')
    expect(themeLabel('quotidien')).toBe('everyday life')
    expect(themeLabel('inconnu')).toBe('inconnu')
  })
})
