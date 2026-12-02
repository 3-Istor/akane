import { describe, expect, it } from 'vitest'
import { dayInitials, dayNames, weekdayIndex } from './week.js'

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
