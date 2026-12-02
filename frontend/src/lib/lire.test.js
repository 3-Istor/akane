import { describe, expect, it } from 'vitest'
import { fadeByIndex, fadeSummary, huntIndexes, isGone, missed, nbsp, quizVerdict, rangeSet, sentenceRange } from './lire.js'

const SEGS = [
  { t: '雨', r: 'あめ', s: 'ame' }, // 0
  { t: 'です' },
  { t: '。' },
  { t: '\n' },
  { t: '傘', r: 'かさ', s: 'kasa' }, // 4
  { t: 'が' },
  { t: '雨', r: 'あめ', s: 'ame' }, // 6
  { t: '！' },
  { t: '駅', r: 'えき' }, // 8: no slug
  { t: '。' },
]

describe('sentenceRange', () => {
  it('spans from after the previous end to the next end, inclusive', () => {
    expect(sentenceRange(SEGS, 0)).toEqual([0, 2])
    expect(sentenceRange(SEGS, 5)).toEqual([4, 7])
    expect(sentenceRange(SEGS, 9)).toEqual([8, 9])
  })

  it('treats a line break as an end and runs to the last segment when nothing closes', () => {
    expect(sentenceRange([{ t: 'a' }, { t: 'b' }], 0)).toEqual([0, 1])
    expect(sentenceRange(SEGS, 3)).toEqual([3, 3])
  })

  it('clamps an index outside the text', () => {
    expect(sentenceRange(SEGS, 99)).toEqual([8, 9])
    expect(sentenceRange([], 0)).toEqual([0, -1])
  })
})

describe('rangeSet', () => {
  it('lists the indexes of a range', () => {
    expect([...rangeSet([4, 7])]).toEqual([4, 5, 6, 7])
    expect(rangeSet(null).size).toBe(0)
  })
})

describe('fadeByIndex', () => {
  it('maps every segment of a fading word that carries a reading', () => {
    const map = fadeByIndex(SEGS, { ame: 'gone', kasa: 'pale', eki: 'gone' })
    expect([...map]).toEqual([
      [0, 'gone'],
      [4, 'pale'],
      [6, 'gone'],
    ])
  })

  it('is empty without fade data', () => {
    expect(fadeByIndex(SEGS, undefined).size).toBe(0)
    expect(fadeByIndex(undefined, { ame: 'gone' }).size).toBe(0)
  })
})

describe('fadeSummary and isGone', () => {
  it('counts words, not segments', () => {
    expect(fadeSummary({ ame: 'gone', kasa: 'pale', x: 'gone' })).toEqual({ gone: 2, pale: 1 })
    expect(fadeSummary(null)).toEqual({ gone: 0, pale: 0 })
  })

  it('tells whether a segment lost its furigana', () => {
    const map = fadeByIndex(SEGS, { ame: 'gone', kasa: 'pale' })
    expect(isGone(map, 0)).toBe(true)
    expect(isGone(map, 4)).toBe(false)
    expect(isGone(map, 8)).toBe(false)
  })
})

describe('huntIndexes', () => {
  it('marks every segment of the words guessed before reading', () => {
    expect([...huntIndexes(SEGS, [{ word: 'ame' }])]).toEqual([0, 6])
    expect(huntIndexes(SEGS, []).size).toBe(0)
  })
})

describe('quiz results', () => {
  const quiz = [
    { q: 'A', choices: ['a', 'b', 'c'], answer: 0, seg: 0 },
    { q: 'B', choices: ['a', 'b', 'c'], answer: 1, seg: 4 },
    { q: 'C', choices: ['a', 'b', 'c'], answer: 2, seg: 8 },
  ]

  it('lists the missed questions with their right answer', () => {
    expect(missed(quiz, [0, 0, 2])).toEqual([{ index: 1, q: 'B', answer: 'b', seg: 4 }])
    expect(missed(quiz, [0, 1, 2])).toEqual([])
  })

  it('picks a warm verdict: all, one missed, more missed', () => {
    expect(quizVerdict(3, 3)).toBe('all')
    expect(quizVerdict(2, 3)).toBe('one')
    expect(quizVerdict(1, 3)).toBe('some')
    expect(quizVerdict(0, 3)).toBe('some')
  })
})

describe('nbsp', () => {
  it('keeps French punctuation with its word', () => {
    expect(nbsp('Qui est là ? « Kon » : oui !')).toBe('Qui est là ? « Kon » : oui !')
    expect(nbsp('What?')).toBe('What?')
    expect(nbsp(null)).toBe(null)
  })
})
