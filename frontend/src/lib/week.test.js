import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { dayInitials, dayNames, lanternChimeDue, lanternHeard, markLanternHeard, weekdayIndex } from './week.js'

describe('week', () => {
  it('has initials and names Monday to Sunday in both languages', () => {
    expect(dayInitials('fr')).toEqual(['L', 'M', 'M', 'J', 'V', 'S', 'D'])
    expect(dayInitials('en')).toEqual(['M', 'T', 'W', 'T', 'F', 'S', 'S'])
    expect(dayNames('fr')[0]).toBe('lundi')
    expect(dayNames('en')[6]).toBe('Sunday')
    expect(dayInitials()).toEqual(['L', 'M', 'M', 'J', 'V', 'S', 'D'])
  })

  it('maps a date to its index from Monday', () => {
    expect(weekdayIndex(new Date(2026, 10, 30))).toBe(0) // Monday 30 Nov 2026
    expect(weekdayIndex(new Date(2026, 11, 6))).toBe(6) // Sunday
    expect(weekdayIndex(new Date(2026, 11, 3))).toBe(3) // Thursday
  })
})

describe('the lantern glow on Home', () => {
  const store = new Map()
  beforeEach(() => {
    store.clear()
    vi.stubGlobal('localStorage', {
      getItem: (k) => (store.has(k) ? store.get(k) : null),
      setItem: (k, v) => store.set(k, String(v)),
    })
  })
  afterEach(() => vi.unstubAllGlobals())

  it('is due once today\'s lantern is lit, and only once a day', () => {
    const days = [true, false, true, false, false, false, false]
    expect(lanternChimeDue(days, 1, '2026-12-01')).toBe(false) // not lit
    expect(lanternChimeDue(days, 2, '2026-12-02')).toBe(true)
    markLanternHeard('2026-12-02')
    expect(lanternHeard('2026-12-02')).toBe(true)
    expect(lanternChimeDue(days, 2, '2026-12-02')).toBe(false)
    expect(lanternChimeDue(days, 0, '2026-12-07')).toBe(true) // a new day
  })

  it('survives a device that refuses storage', () => {
    vi.stubGlobal('localStorage', {
      getItem: () => {
        throw new Error('private')
      },
      setItem: () => {
        throw new Error('private')
      },
    })
    expect(() => markLanternHeard('2026-12-02')).not.toThrow()
    expect(lanternChimeDue([true], 0, '2026-12-02')).toBe(true)
  })
})
