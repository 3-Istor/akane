import { describe, expect, it } from 'vitest'
import { placementLists } from './placement.js'

describe('placementLists', () => {
  it('splits the answers into the three lists, in answer order', () => {
    const given = [
      { slug: 'a', answer: 'known' },
      { slug: 'b', answer: 'recognized' },
      { slug: 'c', answer: 'unknown' },
      { slug: 'd', answer: 'recognized' },
    ]
    expect(placementLists(given)).toEqual({ known: ['a'], unknown: ['c'], recognized: ['b', 'd'] })
  })

  it('gives empty lists without answers', () => {
    expect(placementLists([])).toEqual({ known: [], unknown: [], recognized: [] })
  })
})

describe('the débutants of the placement', async () => {
  const { cantReadStop, firstStage, nextStage } = await import('./placement.js')
  it('stops the word test after three "je n’arrive pas à le lire"', () => {
    const a = (answer) => ({ slug: 'x', answer })
    expect(cantReadStop([a('cantread'), a('known'), a('cantread')])).toBe(false)
    expect(cantReadStop([a('cantread'), a('cantread'), a('unknown'), a('cantread')])).toBe(true)
  })
  it('asks the level only when it waits, and goes on by the level', () => {
    expect(firstStage({ needs_onboarding: true })).toBe('level')
    expect(firstStage({ needs_onboarding: false })).toBe('words')
    expect(firstStage(null)).toBe('words')
    expect(nextStage('zero')).toBe('welcome')
    expect(nextStage('hira')).toBe('check')
    expect(['kana', 'kanji', 'n5'].map(nextStage)).toEqual(['words', 'words', 'words'])
  })
})
