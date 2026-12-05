import { describe, expect, it } from 'vitest'
import { focusScreen, parsePath, redirectedHash } from './router.js'

describe('parsePath', () => {
  it('treats an empty hash as home', () => {
    expect(parsePath('')).toEqual({ name: 'home', params: {} })
    expect(parsePath('#')).toEqual({ name: 'home', params: {} })
    expect(parsePath('#/')).toEqual({ name: 'home', params: {} })
  })

  it('matches routes with their params', () => {
    expect(parsePath('#/session')).toEqual({ name: 'session', params: {} })
    expect(parsePath('#/stories')).toEqual({ name: 'stories', params: {} })
    expect(parsePath('#/pieges')).toEqual({ name: 'pitfalls', params: {} })
    expect(parsePath('#/profil')).toEqual({ name: 'profile', params: {} })
    expect(parsePath('#/village')).toEqual({ name: 'village', params: {} })
    expect(parsePath('#/village/place')).toEqual({ name: 'place', params: {} })
    expect(parsePath('#/village/idees?from=labo')).toEqual({ name: 'ideas', params: {} })
    expect(parsePath('#/village/12')).toEqual({ name: 'villager', params: { id: '12' } })
    expect(parsePath('#/village/abc').name).toBe('notFound')
    expect(parsePath('#/pratiquer')).toEqual({ name: 'practice', params: {} })
    expect(parsePath('#/pratiquer/erreurs')).toEqual({ name: 'mistakes', params: {} })
    expect(parsePath('#/moi')).toEqual({ name: 'me', params: {} })
    expect(parsePath('#/moi/reglages')).toEqual({ name: 'settings', params: {} })
    expect(parsePath('#/moi/experiences')).toEqual({ name: 'labo', params: {} })
    expect(parsePath('#/moi/admin')).toEqual({ name: 'admin', params: {} })
    expect(parsePath('#/dojo')).toEqual({ name: 'dojo', params: {} })
    expect(parsePath('#/story/matin')).toEqual({ name: 'story', params: { slug: 'matin' } })
    expect(parsePath('#/story/%E8%8C%B6')).toEqual({ name: 'story', params: { slug: '茶' } })
  })

  it('ignores a trailing slash', () => {
    expect(parsePath('#/session/')).toEqual({ name: 'session', params: {} })
    expect(parsePath('#/story/matin/')).toEqual({ name: 'story', params: { slug: 'matin' } })
  })

  it('ignores a query string', () => {
    expect(parsePath('#/moi?from=home')).toEqual({ name: 'me', params: {} })
    expect(parsePath('#/story/matin/?x=1')).toEqual({ name: 'story', params: { slug: 'matin' } })
    expect(parsePath('#/?x=1')).toEqual({ name: 'home', params: {} })
  })

  it('falls back to notFound on a malformed escape instead of throwing', () => {
    expect(() => parsePath('#/story/%E0%A4%A')).not.toThrow()
    expect(parsePath('#/story/%E0%A4%A')).toEqual({ name: 'notFound', params: {} })
  })

  it('returns notFound for unknown paths', () => {
    expect(parsePath('#/nope')).toEqual({ name: 'notFound', params: {} })
    expect(parsePath('#/story/')).toEqual({ name: 'notFound', params: {} })
  })
})

describe('addresses of the five-tab app', () => {
  // Bookmarks, links in old messages and the home screen icon keep working: each lands on its new home.
  it('open their new home', () => {
    expect(parsePath('#/progress')).toEqual({ name: 'me', params: {} })
    expect(parsePath('#/progress?from=home')).toEqual({ name: 'me', params: {} })
    expect(parsePath('#/labo')).toEqual({ name: 'labo', params: {} })
    expect(parsePath('#/labo/')).toEqual({ name: 'labo', params: {} })
  })

  it('are rewritten in place, with their query', () => {
    expect(redirectedHash('#/progress')).toBe('#/moi')
    expect(redirectedHash('#/progress?from=home')).toBe('#/moi?from=home')
    expect(redirectedHash('#/labo')).toBe('#/moi/experiences')
    expect(redirectedHash('#/moi')).toBeNull()
    expect(redirectedHash('#/')).toBeNull()
    expect(redirectedHash('')).toBeNull()
  })
})

describe('JLPT routes', () => {
  it('match the overview, the test and a drill of a known section', () => {
    expect(parsePath('#/jlpt')).toEqual({ name: 'jlpt', params: {} })
    expect(parsePath('#/jlpt/test')).toEqual({ name: 'jlptTest', params: {} })
    expect(parsePath('#/jlpt/drill/grammar')).toEqual({ name: 'jlptDrill', params: { section: 'grammar' } })
    expect(parsePath('#/jlpt/drill/music')).toEqual({ name: 'notFound', params: {} })
  })

  it('matches the vigil and the survival expedition', () => {
    expect(parsePath('#/veillee')).toEqual({ name: 'vigil', params: {} })
    expect(parsePath('#/survie')).toEqual({ name: 'survival', params: {} })
    expect(parsePath('#/scenes')).toEqual({ name: 'scenes', params: {} })
    expect(parsePath('#/scenes/gare')).toEqual({ name: 'scene', params: { slug: 'gare' } })
  })
})

describe('kanji routes', () => {
  it('opens the list and one kanji, escaped or not', () => {
    expect(parsePath('#/kanji')).toEqual({ name: 'kanjiList', params: {} })
    expect(parsePath('#/kanji/晴')).toEqual({ name: 'kanji', params: { char: '晴' } })
    expect(parsePath(`#/kanji/${encodeURIComponent('晴')}?from=progress`)).toEqual({ name: 'kanji', params: { char: '晴' } })
  })
})

describe('writing routes', () => {
  it('opens the hub, the dictation and the sentences, with their query', () => {
    expect(parsePath('#/ecrire')).toEqual({ name: 'writing', params: {} })
    expect(parsePath('#/ecrire/dictee?kanji=日,本')).toEqual({ name: 'writingDictation', params: {} })
    expect(parsePath('#/ecrire/phrase?story=pluie&mode=french')).toEqual({ name: 'writingSentence', params: {} })
  })
})

describe('twins routes', () => {
  it('opens the list and one group, its "+" escaped', () => {
    expect(parsePath('#/jumeaux')).toEqual({ name: 'twins', params: {} })
    expect(parsePath('#/jumeaux/asagohan%2Bbangohan')).toEqual({ name: 'twin', params: { key: 'asagohan+bangohan' } })
  })
})

describe('focusScreen', () => {
  const fake = ({ inside = false } = {}) => {
    const attrs = {}
    const h1 = { focused: null, hasAttribute: (k) => k in attrs, setAttribute: (k, v) => (attrs[k] = v), focus: (o) => (h1.focused = o) }
    const field = {}
    const main = { querySelector: () => h1, contains: (el) => el === field }
    const body = {}
    return { h1, attrs, doc: { body, activeElement: inside ? field : body, querySelector: () => main } }
  }

  it("lands on the new screen's heading, without scrolling", () => {
    const { h1, attrs, doc } = fake()
    focusScreen(doc)
    expect(attrs.tabindex).toBe('-1')
    expect(h1.focused).toEqual({ preventScroll: true })
  })

  it('leaves the focus a screen gave itself (an answer field)', () => {
    const { h1, doc } = fake({ inside: true })
    focusScreen(doc)
    expect(h1.focused).toBeNull()
  })
})
