import { describe, expect, it } from 'vitest'
import { setLanguage } from '../../i18n/index.js'
import { withName } from '../Shrine.jsx'
import { span } from './CalendarSheet.jsx'

describe('the calendar on Home', () => {
  it("fills Kon's festival greeting with the learner's name, or goes without it", () => {
    expect(withName('Bonne année, {name} !', 'Brian')).toBe('Bonne année, Brian !')
    expect(withName('Bonne année, {name} !', undefined)).toBe('Bonne année !')
    expect(withName('Viens regarder la lune.', 'Brian')).toBe('Viens regarder la lune.')
  })

  it('writes a span with its month once', () => {
    setLanguage('fr')
    expect(span('2027-07-01', '2027-07-07')).toEqual({ start: '1er', end: '7 juillet' })
    expect(span('2026-12-28', '2027-01-07')).toEqual({ start: '28 décembre', end: '7 janvier' })
    setLanguage('en')
    expect(span('2027-07-01', '2027-07-07')).toEqual({ start: '1', end: '7 July' })
  })
})
