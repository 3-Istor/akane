import { afterEach, describe, expect, it, vi } from 'vitest'
import { announceUnlocked, clearUnlocked, dismissFirst, pending, subscribe } from './unlocked.js'

const seal = (key) => ({ key, kanji: '初', title_fr: key, unlocks: [] })

afterEach(() => clearUnlocked())

describe('unlocked queue', () => {
  it('keeps the order and shows them one after the other', () => {
    announceUnlocked([seal('a'), seal('b')])
    announceUnlocked([seal('c')])
    expect(pending().map((s) => s.key)).toEqual(['a', 'b', 'c'])
    dismissFirst()
    expect(pending().map((s) => s.key)).toEqual(['b', 'c'])
  })

  it('ignores empty lists, missing lists and seals already waiting', () => {
    announceUnlocked(undefined)
    announceUnlocked([])
    expect(pending()).toEqual([])
    announceUnlocked([seal('a'), seal('a')])
    announceUnlocked([seal('a')])
    expect(pending().map((s) => s.key)).toEqual(['a'])
  })

  it('tells the subscribers', () => {
    const fn = vi.fn()
    const stop = subscribe(fn)
    announceUnlocked([seal('a')])
    dismissFirst()
    stop()
    announceUnlocked([seal('b')])
    expect(fn).toHaveBeenCalledTimes(2)
  })
})

describe('catch-up flood', () => {
  it('turns more than two new seals into one summary with the first three', () => {
    announceUnlocked(['a', 'b', 'c', 'd'].map(seal))
    const [only, ...rest] = pending()
    expect(rest).toEqual([])
    expect(only.summary).toBe(true)
    expect(only.count).toBe(4)
    expect(only.seals.map((s) => s.key)).toEqual(['a', 'b', 'c'])
  })

  it('keeps two at once as single toasts, and does not repeat a summarised seal', () => {
    announceUnlocked(['a', 'b', 'c'].map(seal))
    announceUnlocked([seal('a'), seal('e'), seal('f')])
    expect(pending().map((s) => s.key)).toEqual(['summary:a,b,c', 'e', 'f'])
  })
})
