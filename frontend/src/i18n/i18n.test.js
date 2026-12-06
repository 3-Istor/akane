import { describe, expect, it } from 'vitest'
import en from './en.js'
import episodes from './episodes.js'
import fr from './fr.js'
import { addTexts, deviceLanguage, effectiveLanguage, getLanguage, has, pluralForm, setLanguage, t } from './index.js'

// A key and its plural forms are one entry: {placeholders} are compared over all its forms
// (English "once" and "{n} times" against French "{n} fois").
function entries(dict) {
  const out = {}
  for (const [key, value] of Object.entries(dict)) {
    const base = key.replace(/_(one|other)$/, '')
    out[base] ??= new Set()
    for (const m of value.matchAll(/\{(\w+)\}/g)) out[base].add(m[1])
  }
  return out
}

describe('dictionaries', () => {
  it('have the same keys', () => {
    expect(Object.keys(en).sort()).toEqual(Object.keys(fr).sort())
  })

  it('have the same placeholders for every key', () => {
    const a = entries(fr)
    const b = entries(en)
    for (const key of Object.keys(a)) expect([key, [...b[key]].sort()]).toEqual([key, [...a[key]].sort()])
  })

  it('give both plural forms together', () => {
    for (const dict of [fr, en]) {
      for (const key of Object.keys(dict)) {
        const m = /^(.*)_(one|other)$/.exec(key)
        if (m) expect(dict).toHaveProperty(`${m[1]}_${m[2] === 'one' ? 'other' : 'one'}`)
      }
    }
  })

  it('the lazy parts have the same keys and placeholders, never a key of the main dictionaries', () => {
    for (const part of [episodes]) {
      expect(Object.keys(part.en).sort()).toEqual(Object.keys(part.fr).sort())
      const a = entries(part.fr)
      const b = entries(part.en)
      for (const key of Object.keys(a)) expect([key, [...b[key]].sort()]).toEqual([key, [...a[key]].sort()])
      for (const key of Object.keys(part.fr)) expect([key, key in fr]).toEqual([key, false])
    }
  })

  it('never use an em dash and are never empty', () => {
    for (const dict of [fr, en, episodes.fr, episodes.en]) {
      for (const [key, value] of Object.entries(dict)) {
        expect([key, value.includes('—')]).toEqual([key, false])
        expect(value.trim(), key).not.toBe('')
      }
    }
  })
})

describe('t', () => {
  it('reads the current language and fills placeholders', () => {
    setLanguage('en')
    expect(t('home.hello', { name: 'Brian' })).toBe('Hello Brian')
    setLanguage('fr')
    expect(t('home.hello', { name: 'Brian' })).toBe('Bonjour Brian')
  })

  it('picks the plural form: 0 is singular in French, plural in English', () => {
    expect(t('count.reviews', { n: 0 })).toBe('0 révision')
    expect(t('count.reviews', { n: 2 })).toBe('2 révisions')
    setLanguage('en')
    expect(t('count.reviews', { n: 0 })).toBe('0 reviews')
    expect(t('count.reviews', { n: 1 })).toBe('1 review')
    expect(t('common.times', { n: 1 })).toBe('once')
    expect(pluralForm('fr', 1)).toBe('one')
  })

  it('reads the texts a lazy screen adds, in its language', () => {
    expect(has('episodes.title')).toBe(false)
    addTexts(episodes)
    expect(t('episodes.episodeN', { n: 2 })).toBe('Épisode 2')
    setLanguage('en')
    expect(t('episodes.episodeN', { n: 2 })).toBe(episodes.en['episodes.episodeN'].replace('{n}', '2'))
    setLanguage('fr')
  })

  it('falls back to the key when it is unknown', () => {
    expect(t('nope.nothing')).toBe('nope.nothing')
  })
})

describe('language', () => {
  it('follows the device when there is no choice: French for fr-*, English otherwise', () => {
    expect(deviceLanguage({ language: 'fr-FR' })).toBe('fr')
    expect(deviceLanguage({ language: 'FR' })).toBe('fr')
    expect(deviceLanguage({ language: 'en-GB' })).toBe('en')
    expect(deviceLanguage({ language: 'ja-JP' })).toBe('en')
    expect(deviceLanguage({})).toBe('en')
    expect(effectiveLanguage(null, { language: 'fr-CA' })).toBe('fr')
    expect(effectiveLanguage('en', { language: 'fr-CA' })).toBe('en')
    expect(effectiveLanguage('fr', { language: 'en-US' })).toBe('fr')
  })

  it('updates <html lang> when it changes', () => {
    setLanguage('en')
    expect(getLanguage()).toBe('en')
    if (typeof document !== 'undefined') expect(document.documentElement.lang).toBe('en')
  })
})
