import { describe, expect, it } from 'vitest'
import { isKonMistake, konLineKey, resultKey } from './kon.js'

const M = { answer_id: 3, kind: 'typo', word: { slug: 'gakkou', jp: '学校', meaning_fr: 'école' }, kon_reading: 'がこう', choices: ['がっこう', 'がこう', 'かっこう'] }

describe('kon', () => {
  it('accepts only a well-formed mistake', () => {
    expect(isKonMistake(M)).toBe(true)
    expect(isKonMistake(null)).toBe(false)
    expect(isKonMistake({ ...M, choices: [] })).toBe(false)
    expect(isKonMistake({ ...M, word: null })).toBe(false)
  })

  it('has a line for each kind of mistake, the typo line by default', () => {
    expect(konLineKey('golden')).toBe('kon.line.golden')
    expect(konLineKey('confusion')).toBe('kon.line.confusion')
    expect(konLineKey('typo')).toBe('kon.line.typo')
    expect(konLineKey('other')).toBe('kon.line.typo')
  })

  it('thanks warmly whatever the verdict', () => {
    expect(resultKey('correct')).toBe('kon.thanks')
    expect(resultKey('close')).toBe('kon.almost')
    expect(resultKey('wrong')).toBe('kon.together')
  })
})
