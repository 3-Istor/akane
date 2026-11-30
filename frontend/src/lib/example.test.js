import { describe, expect, it } from 'vitest'
import { splitExample } from './example.js'

describe('splitExample', () => {
  it('marks the first occurrence of the word', () => {
    expect(splitExample('毎朝パンを食べる。', '食べる')).toEqual([
      { text: '毎朝パンを', hit: false },
      { text: '食べる', hit: true },
      { text: '。', hit: false },
    ])
  })

  it('handles the word at the start or the end', () => {
    expect(splitExample('茶です', '茶')).toEqual([
      { text: '茶', hit: true },
      { text: 'です', hit: false },
    ])
    expect(splitExample('これはお茶', 'お茶')).toEqual([
      { text: 'これは', hit: false },
      { text: 'お茶', hit: true },
    ])
  })

  it('returns the sentence plain when the word is absent (conjugated form)', () => {
    expect(splitExample('パンを食べた。', '食べる')).toEqual([{ text: 'パンを食べた。', hit: false }])
    expect(splitExample('パンを食べた。', '')).toEqual([{ text: 'パンを食べた。', hit: false }])
  })

  it('returns no parts without a sentence', () => {
    expect(splitExample(null, '食べる')).toEqual([])
    expect(splitExample('', '食べる')).toEqual([])
  })
})
