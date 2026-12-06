import { describe, expect, it } from 'vitest'
import { arrowStep, kanjiHref, stepKanji, swipeDirection, wordFromHash, wordKanji } from './kanjiNav.js'

const key = (k, extra = {}) => ({ key: k, target: { tagName: 'BUTTON', closest: () => null }, ...extra })

describe('kanjiNav', () => {
  it("lists a word's kanji once, in order, only when there are several", () => {
    expect(wordKanji('先生', '生')).toEqual(['先', '生'])
    expect(wordKanji('食べ物', null)).toEqual(['食', '物'])
    expect(wordKanji('人々', '人')).toBeNull() // 々 repeats, one kanji to show
    expect(wordKanji('晴れ', '晴')).toBeNull()
    expect(wordKanji('先生', '学')).toBeNull() // a component opened from the word: no arrows
    expect(wordKanji(null, '先')).toBeNull()
  })

  it('steps one kanji before or after, never past an end', () => {
    const chars = ['図', '書', '館']
    expect(stepKanji(chars, '書', 1)).toBe('館')
    expect(stepKanji(chars, '書', -1)).toBe('図')
    expect(stepKanji(chars, '館', 1)).toBeNull()
    expect(stepKanji(chars, '図', -1)).toBeNull()
    expect(stepKanji(chars, '先', 1)).toBeNull()
    expect(stepKanji(null, '先', 1)).toBeNull()
  })

  it('reads a long horizontal swipe, never a scroll', () => {
    expect(swipeDirection(-80, 10)).toBe(-1)
    expect(swipeDirection(90, -20)).toBe(1)
    expect(swipeDirection(30, 0)).toBe(0) // too short
    expect(swipeDirection(-80, -70)).toBe(0) // as much down as across: a scroll
    expect(swipeDirection(0, 200)).toBe(0)
  })

  it('moves with the arrow keys, except in a field or with a modifier', () => {
    expect(arrowStep(key('ArrowLeft'))).toBe(-1)
    expect(arrowStep(key('ArrowRight'))).toBe(1)
    expect(arrowStep(key('ArrowUp'))).toBe(0)
    expect(arrowStep(key('Enter'))).toBe(0)
    expect(arrowStep(key('ArrowRight', { shiftKey: true }))).toBe(0)
    expect(arrowStep(key('ArrowRight', { target: { tagName: 'INPUT' } }))).toBe(0)
    expect(arrowStep(key('ArrowLeft', { target: { tagName: 'DIV', closest: () => ({}) } }))).toBe(0)
  })

  it("carries the word in a kanji page's address", () => {
    expect(kanjiHref('生', '先生')).toBe(`#/kanji/${encodeURIComponent('生')}?mot=${encodeURIComponent('先生')}`)
    expect(kanjiHref('生')).toBe(`#/kanji/${encodeURIComponent('生')}`)
    expect(wordFromHash(kanjiHref('生', '先生'))).toBe('先生')
    expect(wordFromHash('#/kanji/生?from=writing')).toBeNull()
    expect(wordFromHash('#/kanji/生')).toBeNull()
  })
})
