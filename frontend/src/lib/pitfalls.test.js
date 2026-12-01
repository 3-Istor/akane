import { describe, expect, it } from 'vitest'
import { isKanji, markShared, pitfallCount, pitfallSlugs, sharedKanji } from './pitfalls.js'

describe('isKanji', () => {
  it('tells kanji from kana and the repeat mark', () => {
    expect(isKanji('山')).toBe(true)
    expect(isKanji('や')).toBe(false)
    expect(isKanji('ヤ')).toBe(false)
    expect(isKanji('々')).toBe(false)
    expect(isKanji('a')).toBe(false)
  })
})

describe('sharedKanji', () => {
  it('finds the kanji both words use', () => {
    expect([...sharedKanji('日本', '本日')].sort()).toEqual(['日', '本'].sort())
    expect([...sharedKanji('今日', '明日')]).toEqual(['日'])
    expect([...sharedKanji('食べる', '飲む')]).toEqual([])
  })
  it('ignores kana and missing words', () => {
    expect([...sharedKanji('かう', 'かう')]).toEqual([])
    expect([...sharedKanji(null, '日')]).toEqual([])
  })
})

describe('markShared', () => {
  it('splits a word into shared and plain runs', () => {
    expect(markShared('今日は', new Set(['日']))).toEqual([
      { text: '今', shared: false },
      { text: '日', shared: true },
      { text: 'は', shared: false },
    ])
  })
  it('merges neighbours', () => {
    expect(markShared('日本語', new Set(['日', '本']))).toEqual([
      { text: '日本', shared: true },
      { text: '語', shared: false },
    ])
  })
  it('returns nothing for an empty word', () => {
    expect(markShared('', new Set())).toEqual([])
  })
})

const data = {
  confusions: [
    { item: { slug: 'kyou' }, confused_with: { slug: 'ashita' }, count: 2 },
    { item: { slug: 'ashita' }, confused_with: { slug: 'kyou' }, count: 3 },
  ],
  repeated: [{ item: { slug: 'yama' }, typed: 'やめ', count: 2 }, { item: { slug: 'kyou' }, typed: 'こんにち', count: 2 }],
}

describe('pitfallSlugs', () => {
  it('lists every word once', () => {
    expect(pitfallSlugs(data)).toEqual(['kyou', 'ashita', 'yama'])
  })
  it('is empty without data', () => {
    expect(pitfallSlugs(null)).toEqual([])
  })
})

describe('pitfallCount', () => {
  it('counts confusions and repeated errors', () => {
    expect(pitfallCount(data)).toBe(4)
    expect(pitfallCount({})).toBe(0)
  })
})
