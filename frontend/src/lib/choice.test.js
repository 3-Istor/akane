import { describe, expect, it } from 'vitest'
import { choiceClass, choiceState } from './choice.js'

describe('choiceState', () => {
  it('says nothing before an answer', () => {
    expect(choiceState({ answered: false, chosen: true, right: true })).toBe(null)
    expect(choiceClass(null)).toBe('choice')
  })

  it('turns the chosen option green when right', () => {
    expect(choiceState({ answered: true, chosen: true, right: true })).toBe('ok')
    expect(choiceClass('ok')).toBe('choice choice--ok')
  })

  it('turns the chosen option red when wrong, and shows the right one in green', () => {
    expect(choiceState({ answered: true, chosen: true, right: false })).toBe('ko')
    expect(choiceState({ answered: true, chosen: false, right: true })).toBe('answer')
    expect(choiceClass('ko')).toBe('choice choice--ko')
    expect(choiceClass('answer')).toBe('choice choice--answer')
  })

  it('quiets the other options', () => {
    expect(choiceState({ answered: true, chosen: false, right: false })).toBe('rest')
  })
})
