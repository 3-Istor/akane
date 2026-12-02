import { describe, expect, it } from 'vitest'
import { firstLookup, glossTab, IDLE, lookedUpWords, lookupBody, tapOutside, tapSegment } from './reader.js'

const word = { t: '雨', r: 'あめ', g: 'pluie', s: 'ame' }
const other = { t: '店', r: 'みせ', g: 'boutique', s: 'mise' }
const kanaOnly = { t: 'ラーメン', g: 'ramen', s: 'ramen' }
const readingOnly = { t: '東', r: 'ひがし' }
const plain = { t: 'は' }

describe('tapSegment', () => {
  it('shows the reading on the first tap', () => {
    expect(tapSegment(IDLE, 3, word)).toEqual({ state: { reading: 3, gloss: -1 }, opened: 'reading' })
  })

  it('opens the gloss on a second tap on the same word', () => {
    const first = tapSegment(IDLE, 3, word).state
    expect(tapSegment(first, 3, word)).toEqual({ state: { reading: 3, gloss: 3 }, opened: 'meaning' })
  })

  it('closes the gloss on a third tap and keeps the reading', () => {
    const second = { reading: 3, gloss: 3 }
    expect(tapSegment(second, 3, word)).toEqual({ state: { reading: 3, gloss: -1 }, opened: null })
  })

  it('starts over on another word', () => {
    const second = { reading: 3, gloss: 3 }
    expect(tapSegment(second, 7, other)).toEqual({ state: { reading: 7, gloss: -1 }, opened: 'reading' })
    const first = { reading: 3, gloss: -1 }
    expect(tapSegment(first, 7, other)).toEqual({ state: { reading: 7, gloss: -1 }, opened: 'reading' })
  })

  it('opens the gloss at once on a word without reading', () => {
    expect(tapSegment(IDLE, 5, kanaOnly)).toEqual({ state: { reading: -1, gloss: 5 }, opened: 'meaning' })
  })

  it('only shows the reading of a word without gloss', () => {
    const first = tapSegment(IDLE, 2, readingOnly)
    expect(first).toEqual({ state: { reading: 2, gloss: -1 }, opened: 'reading' })
    expect(tapSegment(first.state, 2, readingOnly)).toEqual({ state: { reading: 2, gloss: -1 }, opened: null })
  })

  it('ignores plain text', () => {
    const state = { reading: 1, gloss: -1 }
    expect(tapSegment(state, 4, plain)).toEqual({ state, opened: null })
  })

  it('hides everything on a tap outside', () => {
    expect(tapOutside()).toEqual({ reading: -1, gloss: -1 })
  })
})

describe('firstLookup', () => {
  it('is true once per segment and kind', () => {
    const seen = new Set()
    expect(firstLookup(seen, 'reading', 3)).toBe(true)
    expect(firstLookup(seen, 'reading', 3)).toBe(false)
    expect(firstLookup(seen, 'meaning', 3)).toBe(true)
    expect(firstLookup(seen, 'reading', 4)).toBe(true)
    expect(firstLookup(seen, 'meaning', 3)).toBe(false)
  })
})

describe('lookedUpWords', () => {
  const segments = [word, plain, other, plain, { ...word, t: '雨' }, readingOnly, kanaOnly]

  it('keeps segments with a slug, once per slug, in text order', () => {
    expect(lookedUpWords(segments, [6, 4, 2, 0, 5])).toEqual([
      { slug: 'ame', jp: '雨', reading: 'あめ', gloss: 'pluie' },
      { slug: 'mise', jp: '店', reading: 'みせ', gloss: 'boutique' },
      { slug: 'ramen', jp: 'ラーメン', reading: '', gloss: 'ramen' },
    ])
  })

  it('ignores repeated and unknown indexes', () => {
    expect(lookedUpWords(segments, [2, 2, 99, 1])).toEqual([{ slug: 'mise', jp: '店', reading: 'みせ', gloss: 'boutique' }])
  })

  it('is empty without lookups or segments', () => {
    expect(lookedUpWords(segments, [])).toEqual([])
    expect(lookedUpWords(undefined, [0])).toEqual([])
  })
})

describe('lookupBody', () => {
  it('adds the item slug when the segment has one', () => {
    expect(lookupBody('reading', 'ramen', 3, word)).toEqual({
      kind: 'reading',
      story_slug: 'ramen',
      segment_index: 3,
      item_slug: 'ame',
    })
    expect(lookupBody('meaning', 'ramen', 5, readingOnly)).toEqual({ kind: 'meaning', story_slug: 'ramen', segment_index: 5 })
  })
})

describe('lookedUpWords with the story dictionary', () => {
  it('shows the dictionary form instead of the conjugated segment', () => {
    const segments = [{ t: '食べ', r: 'たべ', g: 'manger', s: 'taberu' }, { t: 'ます' }]
    const dictionary = { taberu: { jp: '食べる', reading: 'たべる', meaning_fr: 'manger' } }
    expect(lookedUpWords(segments, [0], dictionary)).toEqual([
      { slug: 'taberu', jp: '食べる', reading: 'たべる', gloss: 'manger' },
    ])
  })
})

describe('glossTab', () => {
  it('goes from the word into the gloss buttons and out to the next word', () => {
    expect(glossTab('anchor', 2, false)).toBe('first')
    expect(glossTab('anchor', 2, true)).toBe(null)
    expect(glossTab(0, 2, true)).toBe('anchor')
    expect(glossTab(0, 2, false)).toBe(null)
    expect(glossTab(1, 2, false)).toBe('after')
    expect(glossTab(0, 1, false)).toBe('after')
  })
  it('leaves Tab alone without buttons or outside the gloss', () => {
    expect(glossTab('anchor', 0, false)).toBe(null)
    expect(glossTab(null, 2, false)).toBe(null)
  })
})
