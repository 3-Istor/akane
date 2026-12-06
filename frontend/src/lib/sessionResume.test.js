import { describe, expect, it } from 'vitest'
import { answeredToday, expectsEnd, progressOf, resumeSession } from './sessionResume.js'

const card = (id, extra = {}) => ({ card_id: id, kind: 'meaning', is_new: false, item: { slug: `w${id}` }, ...extra })
const WEEK = { days: [true, false, true, false, false, false, false], done: 2, goal: 5, unlocked: [] }

describe('resuming the day’s session', () => {
  it('starts at the first card when nothing was answered today', () => {
    const r = resumeSession({ due: [card(1)], new: [card(2, { is_new: true })], completed_today: false })
    expect(r.phase).toBe('cards')
    expect(r.cards.map((c) => c.card_id)).toEqual([1, 2])
    expect(r.before).toBe(0)
    expect(progressOf(r.before, 0, r.cards.length)).toEqual({ position: 1, done: 0, total: 2 })
  })

  it('goes on after the cards answered before (back, a reload, another device), counting them as done', () => {
    const r = resumeSession({ due: [card(4), card(5)], new: [], done_today: 3, completed_today: false })
    expect(r.phase).toBe('cards')
    expect(r.cards.map((c) => c.card_id)).toEqual([4, 5])
    expect(progressOf(r.before, 0, r.cards.length)).toEqual({ position: 4, done: 3, total: 5 })
    expect(progressOf(r.before, 1, r.cards.length)).toEqual({ position: 5, done: 4, total: 5 })
  })

  it('comes back to the end of the cards, Kon and the finish, when every card was answered but the day not recorded', () => {
    const r = resumeSession({ due: [], new: [], done_today: 12, completed_today: false })
    expect(r.phase).toBe('end')
    expect(answeredToday(r.before, r.cards.length)).toBe(12)
  })

  it('shows the end screen with the week once the day is recorded, on any device', () => {
    const r = resumeSession({ due: [], new: [], done_today: 12, completed_today: true, week: WEEK })
    expect(r.phase).toBe('done')
    expect(r.week).toEqual(WEEK)
  })

  it('uses the week kept in this tab when the server gives none', () => {
    expect(resumeSession({ due: [], new: [], completed_today: true }, WEEK)).toMatchObject({ phase: 'done', week: WEEK })
    expect(resumeSession({ due: [], new: [], completed_today: false }, WEEK)).toMatchObject({ phase: 'done', week: WEEK })
  })

  it('serves a card FSRS wants again today before the end, even once the day is recorded', () => {
    const r = resumeSession({ due: [card(7)], new: [], done_today: 9, completed_today: true, week: WEEK })
    expect(r.phase).toBe('cards')
    expect(progressOf(r.before, 0, 1)).toEqual({ position: 10, done: 9, total: 10 })
  })

  it('has nothing to resume on a day with nothing due', () => {
    const r = resumeSession({ due: [], new: [], completed_today: false })
    expect(r.phase).toBe('end')
    expect(answeredToday(r.before, 0)).toBe(0)
  })

  it('reads an older answer without done_today as nothing answered', () => {
    expect(resumeSession({ due: [card(1)], new: [] }).before).toBe(0)
    expect(resumeSession({ due: [card(1)], new: [], done_today: -2 }).before).toBe(0)
  })
})

describe('expectsEnd', () => {
  const home = (session, sameDay = true) => ({ sameDay, data: { session } })
  it('expects the cards when nothing on the device says the day is over', () => {
    expect(expectsEnd()).toBe(false)
    expect(expectsEnd({ home: home({ reviews: 3, readings: 0, fresh: 2, completed_today: false }) })).toBe(false)
  })
  it('expects the end once this tab recorded the day, began the writing slot or passed a step', () => {
    expect(expectsEnd({ doneWeek: WEEK })).toBe(true)
    expect(expectsEnd({ slot: { started: true } })).toBe(true)
    expect(expectsEnd({ steps: ['kon'] })).toBe(true)
  })
  it("expects the end on a reload during the atelier's lesson, a step after the cards", () => {
    expect(expectsEnd({ steps: ['atelier'] })).toBe(true)
  })
  it("reads today's Home: no card left is the end, cards left (even on a recorded day) are cards", () => {
    expect(expectsEnd({ home: home({ reviews: 0, readings: 0, fresh: 0, completed_today: false }) })).toBe(true)
    expect(expectsEnd({ home: home({ reviews: 1, readings: 0, fresh: 0, completed_today: true }) })).toBe(false)
    expect(expectsEnd({ home: home({ reviews: 0, readings: 0, fresh: 0 }, false) })).toBe(false)
    expect(expectsEnd({ home: home(null) })).toBe(false)
  })
})
