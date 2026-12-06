import { describe, expect, it } from 'vitest'
import en from '../i18n/en.js'
import fr from '../i18n/fr.js'
import { FEATURES, FLAG_FEATURES, featuresByStatus, sourcesOf, STATUSES, TEXT_FIELDS, textKey, withDojoAudio, withMusic } from './features.js'

const DEMOS = ['kana', 'audio', 'golden', 'hint', 'fade', 'quiz', 'mystery', 'kon', 'vigil', 'survival', 'kanji', 'dojo', 'writing', 'twins', 'speaking', 'music']

describe('FEATURES', () => {
  it('have unique ids the event API accepts', () => {
    const ids = FEATURES.map((x) => x.id)
    expect(new Set(ids).size).toBe(ids.length)
    for (const id of ids) expect(id).toMatch(/^[a-z0-9_]{1,40}$/)
  })

  it('give every feature its four texts in French and in English', () => {
    for (const { id } of FEATURES) {
      for (const field of TEXT_FIELDS) {
        expect(fr, `fr ${textKey(id, field)}`).toHaveProperty([textKey(id, field)])
        expect(en, `en ${textKey(id, field)}`).toHaveProperty([textKey(id, field)])
      }
    }
  })

  it('hold the minimum catalogue of the plan', () => {
    const of = (status) => FEATURES.filter((x) => x.status === status).map((x) => x.id)
    expect(of('live')).toEqual(
      expect.arrayContaining(['typed_reading', 'stories', 'audio', 'pitfalls', 'omikuji', 'shrine', 'profile', 'week', 'placement', 'village']),
    )
    expect(of('test')).toEqual(['golden', 'hint', 'jlpt', 'furigana_fade', 'story_quiz', 'mystery', 'kon_learns', 'vigil', 'survival', 'night_plan', 'kanji', 'writing', 'twins', 'atelier', 'speaking', 'monde', 'kon_notebook', 'kon_extra', 'episodes'])
    expect(of('soon')).toEqual(
      expect.arrayContaining(['ear_dojo', 'night_ai']),
    )
    expect(FLAG_FEATURES).toEqual(['golden', 'hint', 'jlpt', 'furigana_fade', 'story_quiz', 'mystery', 'kon_learns', 'vigil', 'survival', 'night_plan', 'kanji', 'writing', 'twins', 'atelier', 'speaking', 'monde', 'kon_notebook', 'kon_extra', 'episodes', 'ear_dojo'])
  })

  it('have a known status, a seal kanji, a known demo, and sources with a label and an https url', () => {
    for (const x of FEATURES) {
      expect(STATUSES).toContain(x.status)
      expect([...x.icon]).toHaveLength(1)
      if (x.demo !== null) expect(DEMOS).toContain(x.demo)
      if (x.href !== null) expect(x.href).toMatch(/^#\//)
      for (const source of sourcesOf(x)) {
        expect(source.label).toBeTruthy()
        expect(source.url).toMatch(/^https:\/\//)
      }
    }
    expect(FEATURES.find((x) => x.id === 'golden').demo).toBe('golden')
    expect(FEATURES.find((x) => x.id === 'hint').demo).toBe('hint')
    expect(FEATURES.find((x) => x.id === 'furigana_fade').demo).toBe('fade')
    expect(FEATURES.find((x) => x.id === 'story_quiz').demo).toBe('quiz')
    // The pretesting review listed in docs/research/idees-recherche.md (idea 2).
    expect(FEATURES.find((x) => x.id === 'story_quiz').source.url).toBe('https://link.springer.com/10.1007/s10648-023-09814-5')
    expect(FEATURES.find((x) => x.id === 'mystery').demo).toBe('mystery')
    expect(FEATURES.find((x) => x.id === 'kon_learns').demo).toBe('kon')
    expect(FEATURES.find((x) => x.id === 'vigil').demo).toBe('vigil')
    expect(FEATURES.find((x) => x.id === 'survival').demo).toBe('survival')
    // Swain's output hypothesis, listed in docs/research/idees-recherche.md (idea 20).
    // The phonetic consistency study cited by docs/research/2026-12-02-idees-hors-norme.md (idea 12).
    expect(FEATURES.find((x) => x.id === 'kanji').source.url).toBe(
      'https://www.cambridge.org/core/product/3D8611EC3445D7034F54C77A2392AECE/core-reader',
    )
  })

  it('group by status in the order live, test, soon', () => {
    const groups = featuresByStatus()
    expect(groups.map((g) => g.status)).toEqual(['live', 'test', 'soon'])
    expect(groups.reduce((n, g) => n + g.items.length, 0)).toBe(FEATURES.length)
  })

  it('move the ear dojo to the tested features only once its voices are there', () => {
    const of = (list, status) => list.filter((x) => x.status === status).map((x) => x.id)
    expect(of(withDojoAudio(FEATURES, false), 'soon')).toContain('ear_dojo')
    expect(of(withDojoAudio(FEATURES, true), 'test')).toEqual(['golden', 'hint', 'jlpt', 'furigana_fade', 'story_quiz', 'mystery', 'kon_learns', 'vigil', 'survival', 'night_plan', 'kanji', 'writing', 'twins', 'atelier', 'speaking', 'monde', 'kon_notebook', 'kon_extra', 'episodes', 'ear_dojo'])
    expect(withDojoAudio(FEATURES, true).length).toBe(FEATURES.length)
    expect(FEATURES.find((x) => x.id === 'ear_dojo')).toMatchObject({ href: '#/dojo', demo: 'dojo', flag: true })
  })
})

describe('the night loop fiche', () => {
  it('is tested, with its switch, and says what is sent to the AI and what it costs', async () => {
    const { EXTRA_FIELDS } = await import('./features.js')
    const fr = (await import('../i18n/fr.js')).default
    const en = (await import('../i18n/en.js')).default
    expect(FEATURES.find((x) => x.id === 'night_plan').status).toBe('test')
    expect(FLAG_FEATURES).toContain('night_plan')
    for (const dict of [fr, en]) {
      for (const field of [...TEXT_FIELDS, ...EXTRA_FIELDS]) expect(dict[`lab.night_plan.${field}`]).toBeTruthy()
    }
  })
})

describe('the twins fiche', () => {
  it('is tested, with its demo and the two sources behind it', () => {
    const twins = FEATURES.find((x) => x.id === 'twins')
    expect(twins).toMatchObject({ status: 'test', demo: 'twins', href: '#/jumeaux' })
    expect(sourcesOf(twins).map((s) => s.url)).toEqual([
      'https://doi.org/10.3758/s13421-016-0615-x',
      'https://escholarship.org/uc/item/85r106kk',
    ])
    expect(sourcesOf({ source: null })).toEqual([])
  })
})

describe('withMusic', () => {
  it('keeps the music coming until a track is listed, then puts it in place', () => {
    expect(withMusic(FEATURES, false).find((x) => x.id === 'music').status).toBe('soon')
    expect(withMusic(FEATURES, true).find((x) => x.id === 'music').status).toBe('live')
    expect(FLAG_FEATURES).not.toContain('music')
  })
})
