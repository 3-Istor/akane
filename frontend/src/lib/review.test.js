import { describe, expect, it } from 'vitest'
import { setLanguage, t } from '../i18n/index.js'
import {
  answerOnReveal,
  clampSetting,
  FINE_POINTER,
  HINT_CODES,
  hintFrom,
  isGolden,
  isTextEntry,
  needsCheck,
  prefersTyping,
  preselectAfterHint,
  preselectFor,
  ratingLabel,
  reviewExtras,
  sessionCounts,
  sessionFlags,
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

describe('hints and golden errors', () => {
  it('preselects Hard after a hint that led to the right reading', () => {
    expect(preselectAfterHint('correct', true)).toBe(2)
    expect(preselectAfterHint('close', true)).toBe(2)
    expect(preselectAfterHint('wrong', true)).toBe(1)
  })

  it('keeps the usual preselection without a hint', () => {
    expect(preselectAfterHint('correct', false)).toBe(3)
    expect(preselectAfterHint('close', false)).toBe(2)
    expect(preselectAfterHint('wrong', false)).toBe(1)
    expect(preselectAfterHint(undefined, false)).toBeNull()
    expect(preselectAfterHint(undefined, true)).toBeNull()
  })

  it('gives a hint only on a first wrong try, with a known code, when the flag is on', () => {
    const on = { hint: true }
    expect(hintFrom(on, { verdict: 'wrong', hint: 'small_tsu' }, false)).toBe('small_tsu')
    expect(hintFrom(on, { verdict: 'close', hint: 'long_vowel' }, false)).toBe('long_vowel')
    expect(hintFrom(on, { verdict: 'correct', hint: null }, false)).toBeNull()
    expect(hintFrom(on, { verdict: 'wrong', hint: null }, false)).toBeNull()
    expect(hintFrom(on, { verdict: 'wrong', hint: 'small_tsu' }, true)).toBeNull()
    expect(hintFrom(on, { verdict: 'wrong', hint: 'made_up' }, false)).toBeNull()
    expect(hintFrom({ hint: false }, { verdict: 'wrong', hint: 'small_tsu' }, false)).toBeNull()
    expect(hintFrom(undefined, { verdict: 'wrong', hint: 'small_tsu' }, false)).toBeNull()
    expect(hintFrom(on, null, false)).toBeNull()
  })

  it('has a text for every hint code, in both languages', () => {
    for (const lang of ['fr', 'en']) {
      setLanguage(lang)
      for (const code of HINT_CODES) expect(t(`hint.${code}`)).not.toBe(`hint.${code}`)
    }
    setLanguage('fr')
  })

  it('turns the back gold only for a wrong answer given while sure', () => {
    expect(isGolden({ verdict: 'wrong', confident: true })).toBe(true)
    expect(isGolden({ verdict: 'wrong', confident: false })).toBe(false)
    expect(isGolden({ verdict: 'wrong' })).toBe(false)
    expect(isGolden({ verdict: 'close', confident: true })).toBe(false)
    expect(isGolden({ verdict: 'correct', confident: true })).toBe(false)
    expect(isGolden(null)).toBe(false)
  })

  it('sends confident and first_typed only when they mean something', () => {
    expect(reviewExtras(null)).toEqual({})
    expect(reviewExtras({ typed: 'きて', verdict: 'correct' })).toEqual({})
    expect(reviewExtras({ typed: 'きて', verdict: 'correct', confident: false })).toEqual({ confident: false })
    expect(reviewExtras({ typed: 'きて', verdict: 'correct', confident: true, firstTyped: 'kitte' })).toEqual({
      confident: true,
      first_typed: 'きって',
    })
    expect(reviewExtras({ typed: 'きて', confident: 'yes', firstTyped: '' })).toEqual({})
    expect(reviewExtras({ typed: 'きて', firstTyped: 'あ'.repeat(50) }).first_typed).toHaveLength(40)
  })

  it('lets every text of the golden and hint flows exist in both languages', () => {
    const keys = ['card.sure', 'card.guess', 'card.sureGroup', 'card.sureHelp', 'card.golden', 'card.goldenTitle', 'card.hintTitle', 'card.secondTry', 'card.firstTry', 'card.checking']
    for (const lang of ['fr', 'en']) {
      setLanguage(lang)
      for (const key of keys) {
        expect(t(key)).not.toBe(key)
        expect(t(key)).not.toContain('—')
      }
    }
    setLanguage('fr')
  })
})

describe('sessionFlags', () => {
  it('keeps both tests off without flags from the server (older backend, no answer)', () => {
    expect(sessionFlags(undefined)).toEqual({ golden: false, hint: false })
    expect(sessionFlags({ display_name: 'Brian' })).toEqual({ golden: false, hint: false })
    expect(sessionFlags({ flags: null })).toEqual({ golden: false, hint: false })
  })
  it('follows the flags the server sends', () => {
    expect(sessionFlags({ flags: { golden: true, hint: false } })).toEqual({ golden: true, hint: false })
    expect(sessionFlags({ flags: { golden: false, hint: true } })).toEqual({ golden: false, hint: true })
  })
})

describe('needsCheck', () => {
  it('checks a first try that is not right, with the hint on', () => {
    expect(needsCheck({ hint: true }, false, 'wrong')).toBe(true)
    expect(needsCheck({ hint: true }, false, 'close')).toBe(true)
  })
  it('never waits for the server on a right reading, a second try or with the hint off', () => {
    expect(needsCheck({ hint: true }, false, 'correct')).toBe(false)
    expect(needsCheck({ hint: true }, true, 'wrong')).toBe(false)
    expect(needsCheck({ hint: false }, false, 'wrong')).toBe(false)
    expect(needsCheck(undefined, false, 'wrong')).toBe(false)
  })
})

describe('answerOnReveal', () => {
  it('keeps nothing when the card is turned without a typed answer', () => {
    expect(answerOnReveal('いく', null, null)).toBeNull()
  })
  it('keeps the reading being checked when the card is turned during the check', () => {
    expect(answerOnReveal('いく', { typed: 'いっく', confident: true }, null)).toEqual({
      typed: 'いっく',
      verdict: 'close',
      confident: true,
      firstTyped: undefined,
    })
  })
  it('keeps the first try as the answer and as first_typed after a hint, so the hint is counted', () => {
    const answer = answerOnReveal('いく', null, { code: 'small_tsu', firstTyped: 'くる' })
    expect(answer).toEqual({ typed: 'くる', verdict: 'wrong', firstTyped: 'くる' })
    expect(reviewExtras(answer)).toEqual({ first_typed: 'くる' })
  })
})
