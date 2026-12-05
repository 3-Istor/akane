import { describe, expect, it } from 'vitest'
import { openingKind, runOpening } from './opening.js'

describe("l'ouverture", () => {
  it('raises the curtain on Home at the first opening of the Paris day only', () => {
    expect(openingKind({ route: 'home', stored: null, today: '2026-12-05', reduced: false })).toBe('curtain')
    expect(openingKind({ route: 'home', stored: '2026-12-04', today: '2026-12-05', reduced: false })).toBe('curtain')
    expect(openingKind({ route: 'home', stored: '2026-12-05', today: '2026-12-05', reduced: false })).toBe('fade')
  })

  it('only fades on another screen or under reduced motion', () => {
    expect(openingKind({ route: 'story', stored: null, today: '2026-12-05', reduced: false })).toBe('fade')
    expect(openingKind({ route: 'home', stored: null, today: '2026-12-05', reduced: true })).toBe('fade')
  })

  it('takes the splash away at once where nothing can animate, and remembers the day', () => {
    let removed = false
    const store = new Map()
    const win = {
      document: { getElementById: () => ({ remove: () => (removed = true) }), visibilityState: 'visible' },
      localStorage: { getItem: (k) => store.get(k) ?? null, setItem: (k, v) => store.set(k, v) },
      matchMedia: () => ({ matches: false }),
    }
    runOpening({ route: 'home', win, now: new Date('2026-12-05T08:00:00Z') })
    expect(removed).toBe(true)
    expect(store.get('akane.opened')).toBe('2026-12-05')
  })

  it('never brings back a splash its own safety net already faded', () => {
    let removed = false
    let animated = false
    const splash = { remove: () => (removed = true), animate: () => (animated = true) }
    const win = {
      document: { getElementById: () => splash, visibilityState: 'visible' },
      getComputedStyle: () => ({ visibility: 'hidden' }),
      localStorage: { getItem: () => null, setItem: () => {} },
      matchMedia: () => ({ matches: false }),
      requestAnimationFrame: () => {},
    }
    runOpening({ route: 'home', win, now: new Date('2026-12-05T08:00:00Z') })
    expect([removed, animated]).toEqual([true, false])
  })

  it('does nothing without a splash', () => {
    expect(() => runOpening({ route: 'home', win: { document: { getElementById: () => null } } })).not.toThrow()
  })
})
