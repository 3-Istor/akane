import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { ROUTE_NAMES } from '../router.js'
import { play, stop } from './audio.js'
import {
  _resetTimeMeter,
  ACTIVITIES,
  activityFor,
  flushTime,
  IDLE_MS,
  mergeSeconds,
  parisDay,
  pendingToday,
  ROUTE_ACTIVITY,
  setTimeRoute,
  tick,
  todayParts,
} from './timeMeter.js'

const T0 = Date.UTC(2026, 11, 5, 9, 0, 0) // 10:00 in Paris

describe('the time meter', () => {
  let now
  let sent
  let fail
  beforeEach(() => {
    now = T0
    sent = []
    fail = false
    _resetTimeMeter({
      now: () => now,
      sender: (entries, options) => {
        if (fail) return Promise.reject(fail === true ? new Error('offline') : fail)
        sent.push({ entries, options })
        return Promise.resolve({})
      },
    })
  })
  afterEach(() => _resetTimeMeter())

  const advance = (ms, step = 1000) => {
    for (let i = 0; i < ms; i += step) {
      now += step
      tick(now)
    }
  }

  it('counts while touched in the last minute, then stops when left alone', () => {
    setTimeRoute('session')
    advance(IDLE_MS + 30_000)
    expect(pendingToday(now)).toEqual({ session: IDLE_MS / 1000 })
  })

  it('goes on counting while the Japanese audio plays, hands free', () => {
    vi.stubGlobal('Audio', class { constructor() { this.listeners = {} } addEventListener() {} play() { return Promise.resolve() } pause() {} })
    setTimeRoute('story')
    advance(IDLE_MS)
    play('/audio/stories/s/01.m4a')
    advance(20_000)
    stop()
    advance(20_000)
    expect(pendingToday(now)).toEqual({ story: IDLE_MS / 1000 + 20 })
    vi.unstubAllGlobals()
  })

  it('never counts a late tick for more than two seconds', () => {
    now += 30_000
    tick(now)
    expect(pendingToday(now)).toEqual({ other: 2 })
  })

  it('gives each screen its time and sends it when the screen changes', async () => {
    setTimeRoute('session')
    advance(10_000)
    setTimeRoute('writingDictation')
    advance(5_500, 500)
    await flushTime()
    const all = sent.flatMap((s) => s.entries)
    const by = Object.fromEntries(['session', 'writing'].map((a) => [a, all.filter((e) => e.activity === a).reduce((s, e) => s + e.seconds, 0)]))
    expect(by).toEqual({ session: 10, writing: 5 })
    expect(all.every((e) => e.day === '2026-12-05')).toBe(true)
    expect(pendingToday(now)).toEqual({}) // the half second waits for the next batch
  })

  it('puts a failed batch back, and sends it with keepalive when the page goes', async () => {
    setTimeRoute('kanji')
    advance(4_000)
    fail = true
    await flushTime()
    expect(pendingToday(now)).toEqual({ kanji: 4 })
    fail = false
    await flushTime({ keepalive: true })
    expect(sent).toEqual([{ entries: [{ day: '2026-12-05', activity: 'kanji', seconds: 4 }], options: { keepalive: true } }])
  })

  it('drops a batch the server refused, so it never comes back', async () => {
    setTimeRoute('kanji')
    advance(4_000)
    fail = Object.assign(new Error('refused'), { status: 422 })
    await flushTime()
    expect(pendingToday(now)).toEqual({})
    fail = Object.assign(new Error('down'), { status: 503 })
    advance(3_000)
    await flushTime()
    expect(pendingToday(now)).toEqual({ kanji: 3 })
  })

  it('counts nothing while the page is hidden', () => {
    setTimeRoute('story')
    vi.stubGlobal('document', { visibilityState: 'hidden' })
    advance(10_000)
    vi.unstubAllGlobals()
    expect(pendingToday(now)).toEqual({})
  })
})

describe('routes and days', () => {
  it('map known routes to activities, everything else to "other"', () => {
    for (const name of Object.keys(ROUTE_ACTIVITY)) expect(ROUTE_NAMES).toContain(name)
    for (const a of Object.values(ROUTE_ACTIVITY)) expect(ACTIVITIES).toContain(a)
    expect(activityFor('home')).toBe('other')
    expect(activityFor('jlptDrill')).toBe('jlpt')
    expect(activityFor('twin')).toBe('twins')
  })

  it('count days in Paris', () => {
    expect(parisDay(new Date(Date.UTC(2026, 11, 4, 23, 30)))).toBe('2026-12-05')
    expect(parisDay(new Date(Date.UTC(2026, 6, 4, 21, 59)))).toBe('2026-07-04')
    expect(parisDay(new Date(Date.UTC(2026, 6, 4, 22, 1)))).toBe('2026-07-05')
  })
})

describe('todayParts', () => {
  it('gives the minutes and the two biggest activities', () => {
    expect(todayParts({ session: 660, story: 540, writing: 120, other: 120 })).toEqual({
      minutes: 24,
      parts: [
        { activity: 'session', minutes: 11 },
        { activity: 'story', minutes: 9 },
      ],
      alone: false,
    })
  })
  it('names one activity alone, and says nothing under a minute', () => {
    expect(todayParts({ session: 300 })).toEqual({ minutes: 5, parts: [{ activity: 'session', minutes: 5 }], alone: true })
    expect(todayParts({ session: 50 })).toBeNull()
    expect(todayParts(null)).toBeNull()
  })
  it('adds what still waits here to what the server has', () => {
    expect(mergeSeconds({ session: 60 }, { session: 5, story: 3 })).toEqual({ session: 65, story: 3 })
  })
})
