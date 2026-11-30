import { describe, expect, it } from 'vitest'
import { DAY_INITIALS, weekdayIndex } from './week.js'

describe('week', () => {
  it('has French initials Monday to Sunday', () => {
    expect(DAY_INITIALS).toEqual(['L', 'M', 'M', 'J', 'V', 'S', 'D'])
  })

  it('maps a date to its index from Monday', () => {
    expect(weekdayIndex(new Date(2026, 10, 30))).toBe(0) // Monday 30 Nov 2026
    expect(weekdayIndex(new Date(2026, 11, 6))).toBe(6) // Sunday
    expect(weekdayIndex(new Date(2026, 11, 3))).toBe(3) // Thursday
  })
})
