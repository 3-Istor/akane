import { describe, expect, it } from 'vitest'
import { setLanguage } from '../i18n/index.js'
import { formatInterval } from './format.js'

describe('formatInterval', () => {
  it('shows minutes under an hour', () => {
    expect(formatInterval(600)).toBe('10 min')
    expect(formatInterval(60)).toBe('1 min')
  })

  it('never shows less than one minute', () => {
    expect(formatInterval(5)).toBe('1 min')
    expect(formatInterval(0)).toBe('1 min')
  })

  it('shows hours under a day', () => {
    expect(formatInterval(3600)).toBe('1 h')
    expect(formatInterval(5 * 3600)).toBe('5 h')
  })

  it('rounds up to the next unit instead of showing 60 min', () => {
    expect(formatInterval(3590)).toBe('1 h')
  })

  it('shows days with correct plural', () => {
    expect(formatInterval(86400)).toBe('1 jour')
    expect(formatInterval(2 * 86400)).toBe('2 jours')
    expect(formatInterval(29 * 86400)).toBe('29 jours')
  })

  it('shows months, invariable in French', () => {
    expect(formatInterval(30 * 86400)).toBe('1 mois')
    expect(formatInterval(90 * 86400)).toBe('3 mois')
  })

  it('shows years with correct plural', () => {
    expect(formatInterval(365 * 86400)).toBe('1 an')
    expect(formatInterval(2 * 365 * 86400)).toBe('2 ans')
  })

  it('returns an empty string for missing values', () => {
    expect(formatInterval(undefined)).toBe('')
    expect(formatInterval(null)).toBe('')
    expect(formatInterval(Number.NaN)).toBe('')
  })
})

describe('formatInterval in English', () => {
  it('uses English units and plurals', () => {
    setLanguage('en')
    expect(formatInterval(600)).toBe('10 min')
    expect(formatInterval(86400)).toBe('1 day')
    expect(formatInterval(2 * 86400)).toBe('2 days')
    expect(formatInterval(90 * 86400)).toBe('3 months')
    expect(formatInterval(2 * 365 * 86400)).toBe('2 years')
  })
})
