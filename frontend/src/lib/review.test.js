import { describe, expect, it } from 'vitest'
import { setLanguage } from '../i18n/index.js'
import {
  clampSetting,
  FINE_POINTER,
  isTextEntry,
  prefersTyping,
  preselectFor,
  ratingLabel,
  sessionCounts,
  solidAnnouncement,
  verdictLabel,
} from './review.js'

describe('preselectFor', () => {
  it('maps each verdict to its rating', () => {
    expect(preselectFor('correct')).toBe(3)
    expect(preselectFor('close')).toBe(2)
    expect(preselectFor('wrong')).toBe(1)
  })
  it('has no preselection without a typed answer', () => {
    expect(preselectFor(null)).toBeNull()
    expect(preselectFor(undefined)).toBeNull()
    expect(preselectFor('other')).toBeNull()
  })
  it('names the preselected rating', () => {
    expect(ratingLabel(preselectFor('close'))).toBe('Difficile')
    expect(ratingLabel(9)).toBe('')
  })
  it('labels every verdict in French', () => {
    expect(['correct', 'close', 'wrong'].map(verdictLabel)).toEqual(['Exact', 'Presque', 'Pas cette fois'])
    setLanguage('en')
    expect(['correct', 'close', 'wrong'].map(verdictLabel)).toEqual(['Correct', 'Almost', 'Not this time'])
    expect(ratingLabel(1)).toBe('Again')
  })
})

describe('isTextEntry', () => {
  it.each([
    [{ tagName: 'INPUT' }, true],
    [{ tagName: 'input' }, true],
    [{ tagName: 'TEXTAREA' }, true],
    [{ tagName: 'DIV', isContentEditable: true }, true],
    [{ tagName: 'MAIN' }, false],
    [{ tagName: 'BUTTON' }, false],
    [null, false],
  ])('%j -> %s', (target, expected) => {
    expect(isTextEntry(target)).toBe(expected)
  })
})

describe('prefersTyping', () => {
  it('is true on a fine pointer', () => {
    const seen = []
    const mm = (q) => {
      seen.push(q)
      return { matches: true }
    }
    expect(prefersTyping(mm)).toBe(true)
    expect(seen).toEqual([FINE_POINTER])
  })
  it('is false on touch, without matchMedia, or when it throws', () => {
    expect(prefersTyping(() => ({ matches: false }))).toBe(false)
    expect(prefersTyping(undefined)).toBe(false)
    expect(
      prefersTyping(() => {
        throw new Error('x')
      }),
    ).toBe(false)
  })
})

describe('sessionCounts', () => {
  it('counts meaning reviews, readings and new words apart', () => {
    const session = {
      due: [{ kind: 'meaning' }, { kind: 'reading' }, {}, { kind: 'meaning' }],
      new: [{ kind: 'meaning' }, { kind: 'reading' }, { kind: 'reading' }],
    }
    expect(sessionCounts(session)).toEqual({ reviews: 3, readings: 3, fresh: 1 })
  })
  it('copes with a missing session', () => {
    expect(sessionCounts(null)).toEqual({ reviews: 0, readings: 0, fresh: 0 })
  })
})

describe('solidAnnouncement', () => {
  it('speaks of the word or of its reading', () => {
    expect(solidAnnouncement({ kind: 'meaning', item: { jp: '山' } })).toBe('山 est maintenant un mot retenu.')
    expect(solidAnnouncement({ kind: 'reading', item: { jp: '山' } })).toBe('La lecture de 山 est maintenant retenue.')
  })
})

describe('clampSetting', () => {
  it.each([
    [5, 0, 20, 5],
    [-1, 0, 20, 0],
    [21, 0, 20, 20],
    [4.6, 0, 30, 5],
    ['x', 0, 30, 0],
  ])('%j in [%i, %i] -> %i', (v, min, max, out) => {
    expect(clampSetting(v, min, max)).toBe(out)
  })
})
