import { describe, expect, it } from 'vitest'
import { offerVigil, parisDay, readNotTonight, saveNotTonight } from './vigil.js'

function memory() {
  const data = {}
  return { getItem: (k) => data[k] ?? null, setItem: (k, v) => (data[k] = String(v)) }
}

describe('vigil', () => {
  it('gives the Paris day of a moment', () => {
    expect(parisDay(new Date('2026-12-02T22:59:00Z'))).toBe('2026-12-02')
    expect(parisDay(new Date('2026-12-02T23:01:00Z'))).toBe('2026-12-03')
  })

  it('remembers "not tonight" for the day only', () => {
    const s = memory()
    expect(readNotTonight('2026-12-02', s)).toBe(false)
    saveNotTonight('2026-12-02', s)
    expect(readNotTonight('2026-12-02', s)).toBe(true)
    expect(readNotTonight('2026-12-03', s)).toBe(false)
  })

  it('survives a storage that throws', () => {
    const broken = { getItem: () => { throw new Error('no') }, setItem: () => { throw new Error('no') } }
    expect(readNotTonight('2026-12-02', broken)).toBe(false)
    expect(() => saveNotTonight('2026-12-02', broken)).not.toThrow()
  })

  it('offers the vigil only when the server says so and it was not put off', () => {
    const v = { available: true, words: [{ slug: 'a' }] }
    expect(offerVigil(v, false)).toBe(true)
    expect(offerVigil(v, true)).toBe(false)
    expect(offerVigil({ ...v, words: [] }, false)).toBe(false)
    expect(offerVigil({ ...v, available: false }, false)).toBe(false)
    expect(offerVigil(null, false)).toBe(false)
  })
})
