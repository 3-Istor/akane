import { describe, expect, it } from 'vitest'
import en from '../i18n/en.js'
import fr from '../i18n/fr.js'
import {
  DISCOVER_FEATURES,
  USEFUL_IDS,
  hasSuggestion,
  shownSuggestions,
  suggestionWords,
  withoutSuggestion,
} from './suggestions.js'

const useful = (id, vars = {}) => ({ id, kind: 'useful', feature: 'x', href: '#/x', vars })
const discover = (feature) => ({ id: `try_${feature}`, kind: 'discover', feature, href: `#/${feature}`, vars: {} })

describe('suggestionWords', () => {
  it('gives a useful one its own sentence and button', () => {
    expect(suggestionWords(useful('jlpt_retest', { n: 15 }))).toEqual({
      kind: 'next.useful',
      name: null,
      text: 'next.jlpt_retest.text',
      vars: { n: 15 },
      button: 'next.jlpt_retest.button',
    })
  })

  it("gives a feature to discover the Labo's line and Essayer", () => {
    expect(suggestionWords(discover('kanji'))).toEqual({
      kind: 'next.discover',
      name: 'lab.kanji.name',
      text: 'lab.kanji.line',
      vars: {},
      button: 'next.try',
    })
  })

  it('leaves out what it does not know', () => {
    expect(suggestionWords(useful('teleport'))).toBeNull()
    expect(suggestionWords(discover('flying'))).toBeNull()
    expect(suggestionWords(null)).toBeNull()
  })

  it('has words in both languages for every suggestion', () => {
    for (const dict of [fr, en]) {
      for (const id of USEFUL_IDS) {
        const forms = [`next.${id}.text`, `next.${id}.text_one`]
        expect(forms.some((k) => k in dict), `${id} text`).toBe(true)
        expect(dict, id).toHaveProperty([`next.${id}.button`])
      }
      for (const feature of DISCOVER_FEATURES) {
        expect(dict, feature).toHaveProperty([`lab.${feature}.line`])
        expect(dict, feature).toHaveProperty([`lab.${feature}.name`])
      }
    }
  })
})

describe('shownSuggestions', () => {
  it('keeps known ones with an app link, three at most', () => {
    const items = [useful('vigil'), { ...useful('dojo'), href: 'https://evil.example' }, useful('nope'), discover('kanji'), useful('twins'), useful('write')]
    expect(shownSuggestions(items).map((s) => s.id)).toEqual(['vigil', 'try_kanji', 'twins'])
    expect(shownSuggestions(undefined)).toEqual([])
  })

  it('removes a dismissed one and finds one by id', () => {
    const items = [useful('vigil'), discover('kanji')]
    expect(withoutSuggestion(items, 'vigil').map((s) => s.id)).toEqual(['try_kanji'])
    expect(hasSuggestion(items, 'vigil')).toBe(true)
    expect(hasSuggestion(items, 'scene')).toBe(false)
  })
})
