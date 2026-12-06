import { describe, expect, it } from 'vitest'
import {
  atelierHref,
  checkBody,
  dueLabel,
  isAtelierRound,
  labelOf,
  localResult,
  nextStep,
  partsText,
  roundBody,
  stepsOf,
  strokeIsFocus,
} from './atelier.js'

const ROUND = {
  component: { char: '氵', keyword: 'eau' },
  kind: 'lesson',
  seed: '2026-12-06',
  kanji: [{ char: '海' }],
  questions: [{ id: 'spot-0', kind: 'spot', choices: [{ id: '海', label: '海' }, { id: '冬', label: '冬' }] }],
}

describe('atelier', () => {
  it('knows a round when it sees one', () => {
    expect(isAtelierRound(ROUND)).toBe(true)
    expect(isAtelierRound({ ...ROUND, kind: 'other' })).toBe(false)
    expect(isAtelierRound({ ...ROUND, questions: [] })).toBe(false)
    expect(isAtelierRound(null)).toBe(false)
  })

  it('walks a lesson through its kanji, a review straight to the practice', () => {
    expect(stepsOf('lesson')).toEqual(['intro', 'kanji', 'ask', 'result'])
    expect(nextStep('lesson', 'intro')).toBe('kanji')
    expect(nextStep('review', 'intro')).toBe('ask')
    expect(nextStep('review', 'result')).toBe('result')
  })

  it('says the parts of a kanji and colours the strokes of the component', () => {
    const parts = [
      { char: '氵', keyword: 'eau', phonetic: false },
      { char: '毎', keyword: 'chaque', phonetic: true },
    ]
    expect(partsText(parts)).toBe('氵 eau + 毎 chaque')
    expect(partsText(parts, '(son)')).toBe('氵 eau + 毎 chaque (son)')
    expect(strokeIsFocus([0, 1, 2], 1)).toBe(true)
    expect(strokeIsFocus([0, 1, 2], 3)).toBe(false)
    expect(strokeIsFocus(null, 0)).toBe(false)
  })

  it('builds the bodies the server judges', () => {
    const q = ROUND.questions[0]
    expect(checkBody(ROUND, q, '海')).toEqual({ component: '氵', seed: '2026-12-06', kind: 'lesson', id: 'spot-0', choice: '海' })
    expect(roundBody(ROUND, 'session', [{ id: 'spot-0', choice: '海', ok: true }])).toEqual({
      component: '氵',
      seed: '2026-12-06',
      kind: 'lesson',
      source: 'session',
      answers: [{ id: 'spot-0', choice: '海' }],
    })
    expect(labelOf(q, '冬')).toBe('冬')
    expect(atelierHref('氵')).toBe('#/atelier/%E6%B0%B5')
    expect(atelierHref('木', 'lesson')).toBe('#/atelier/%E6%9C%A8?kind=lesson')
  })

  it('works out the next visit offline like the server', () => {
    expect(localResult([{ ok: true }, { ok: true }])).toMatchObject({ correct: 2, total: 2, interval_days: 3 })
    expect(localResult([{ ok: true }, { ok: false }])).toMatchObject({ correct: 1, interval_days: 1 })
    expect(localResult([{ ok: true }], 3).interval_days).toBe(30)
  })

  it('says when a component comes back', () => {
    const now = new Date('2026-12-06T09:00:00Z')
    expect(dueLabel({ learned: false }, now)).toEqual({ key: 'atelier.row.new' })
    expect(dueLabel({ learned: true, due_now: true }, now)).toEqual({ key: 'atelier.row.dueNow' })
    expect(dueLabel({ learned: true, due_now: false, due: '2026-12-09T09:00:00Z' }, now)).toEqual({ key: 'atelier.row.dueIn', n: 3 })
  })
})
