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
