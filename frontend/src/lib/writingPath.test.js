import { describe, expect, it } from 'vitest'
import { planSteps } from './writing.js'
import {
  afterRating,
  estimateMinutes,
  itemSeconds,
  minutesWritten,
  overBudget,
  readSlot,
  saveSlot,
  slotInPhase,
  slotOpen,
  summary,
} from './writingPath.js'

function memory() {
  const data = {}
  return { getItem: (k) => data[k] ?? null, setItem: (k, v) => (data[k] = String(v)), data }
}

const item = (key, kind, stage = 'new') => ({ key, kind, stage, intervals: { 1: 60, 2: 360, 3: 600, 4: 86400 } })

describe('the day writing slot', () => {
  it('shows after the cards, and once the day is recorded only to go on with a slot begun', () => {
    const kept = { day: 'd', ms: 0, closed: false, started: false }
    expect(slotInPhase('end', kept)).toBe(true)
    expect(slotInPhase('done', kept)).toBe(false)
    expect(slotInPhase('done', { ...kept, started: true })).toBe(true)
    expect(slotInPhase('cards', { ...kept, started: true })).toBe(false)
  })

  it('is kept per Paris day on the device, a new day starting afresh', () => {
    const storage = memory()
    expect(readSlot('2026-12-06', storage)).toEqual({ day: '2026-12-06', ms: 0, closed: false, started: false })
    saveSlot({ day: '2026-12-06', ms: 61234.4, closed: true, started: true }, storage)
    expect(readSlot('2026-12-06', storage)).toEqual({ day: '2026-12-06', ms: 61234, closed: true, started: true })
    expect(readSlot('2026-12-07', storage)).toEqual({ day: '2026-12-07', ms: 0, closed: false, started: false })
    storage.setItem('akane.writing.slot', '{broken')
    expect(readSlot('2026-12-06', storage).ms).toBe(0)
  })

  it('is offered with a budget, something to write, not closed and time left', () => {
    const open = { day: 'd', ms: 0, closed: false }
    const data = { minutes: 15, items: [item('k:日', 'kanji')] }
    expect(slotOpen(data, open)).toBe(true)
    expect(slotOpen({ ...data, minutes: 0 }, open)).toBe(false)
    expect(slotOpen({ ...data, items: [] }, open)).toBe(false)
    expect(slotOpen(null, open)).toBe(false)
    expect(slotOpen(data, { ...open, closed: true })).toBe(false)
    // Closed today on another device: the server says so.
    expect(slotOpen({ ...data, closed: true }, open)).toBe(false)
    expect(slotOpen(data, { ...open, ms: 15 * 60000 })).toBe(false)
    expect(slotOpen({ ...data, minutes: 10 }, { ...open, ms: 9 * 60000 })).toBe(true)
  })

  it('says what waits and about how long, never more than the budget left', () => {
    const items = [item('k:日', 'kanji', 'learning'), item('k:月', 'kanji'), item('e:ohayou', 'expression'), item('s:a:1', 'sentence')]
    expect(summary(items)).toEqual({ due: 1, kinds: { kanji: 1, expression: 1, sentence: 1 } })
    expect(itemSeconds(items[0])).toBeLessThan(itemSeconds(items[1]))
    expect(estimateMinutes(items)).toBe(Math.round((25 + 70 + 100 + 120) / 60))
    expect(estimateMinutes(items, 2 * 60000)).toBe(2)
    expect(estimateMinutes([])).toBe(1)
  })

  it('writes an item rated Again once more at the end, never twice', () => {
    const now = Date.parse('2026-12-06T10:00:00Z')
    const queue = [item('k:日', 'kanji'), item('e:ohayou', 'expression')]
    const soon = { stage: 'learning', due: '2026-12-06T10:01:00Z', intervals: { 1: 60 } }
    const later = { stage: 'review', due: '2026-12-09T10:00:00Z' }
    const again = afterRating(queue, 0, soon, now)
    expect(again).toHaveLength(3)
    expect(again[2]).toMatchObject({ key: 'k:日', stage: 'learning', again: true, intervals: { 1: 60 } })
    expect(afterRating(again, 2, soon, now)).toBe(again)
    expect(afterRating(queue, 0, later, now)).toBe(queue)
    expect(afterRating(queue, 0, undefined, now)).toBe(queue)
  })

  it('stops between items once the budget is spent', () => {
    expect(overBudget(15 * 60000, 15)).toBe(true)
    expect(overBudget(14 * 60000, 15)).toBe(false)
    expect(overBudget(99 * 60000, 0)).toBe(false) // no budget: Pratiquer with the slot off in the session
    expect(minutesWritten(179999)).toBe(2)
  })
})

describe('the steps of the path', () => {
  it('trace a new kanji twice with its stroke order, then twice from memory', () => {
    expect(planSteps('new', 'kanji')).toEqual(['trace', 'trace', 'recall', 'recall'])
    expect(planSteps('learning', 'kanji')).toEqual(['recall'])
    expect(planSteps('new', 'expression')).toEqual(['trace', 'trace', 'recall'])
    expect(planSteps('review', 'expression')).toEqual(['recall'])
  })
})
