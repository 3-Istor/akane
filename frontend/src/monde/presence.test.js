import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { EMOTES, emotePop, emoteSvg, emoteUrl } from './emotes.js'
import { catchUpSpeed, createPoller, diffTravellers, freshEmotes, tagSlots, travellerName } from './presence.js'

function fakeDoc() {
  const listeners = new Set()
  return {
    visibilityState: 'visible',
    addEventListener: (name, fn) => name === 'visibilitychange' && listeners.add(fn),
    removeEventListener: (name, fn) => listeners.delete(fn),
    hide() {
      this.visibilityState = 'hidden'
      for (const fn of listeners) fn()
    },
    show() {
      this.visibilityState = 'visible'
      for (const fn of listeners) fn()
    },
    listeners,
  }
}

describe('the presence poller', () => {
  beforeEach(() => vi.useFakeTimers())
  afterEach(() => vi.useRealTimers())

  it('asks at once, then every 4 s after each answer', async () => {
    const load = vi.fn(async () => ({ travellers: [] }))
    const onData = vi.fn()
    const p = createPoller({ load, onData, doc: fakeDoc() })
    p.start()
    await vi.advanceTimersByTimeAsync(0)
    expect(load).toHaveBeenCalledTimes(1)
    expect(onData).toHaveBeenCalledTimes(1)
    await vi.advanceTimersByTimeAsync(3999)
    expect(load).toHaveBeenCalledTimes(1)
    await vi.advanceTimersByTimeAsync(1)
    expect(load).toHaveBeenCalledTimes(2)
    p.stop()
  })

  it('stops while the tab is hidden and asks at once when it comes back', async () => {
    const doc = fakeDoc()
    const load = vi.fn(async () => ({}))
    const p = createPoller({ load, onData: () => {}, doc })
    p.start()
    await vi.advanceTimersByTimeAsync(0)
    doc.hide()
    await vi.advanceTimersByTimeAsync(60000)
    expect(load).toHaveBeenCalledTimes(1) // not one request while hidden
    doc.show()
    await vi.advanceTimersByTimeAsync(0)
    expect(load).toHaveBeenCalledTimes(2)
    await vi.advanceTimersByTimeAsync(4000)
    expect(load).toHaveBeenCalledTimes(3)
    p.stop()
  })

  it('does not start a request while the page is hidden, and nothing after stop()', async () => {
    const doc = fakeDoc()
    doc.visibilityState = 'hidden'
    const load = vi.fn(async () => ({}))
    const onData = vi.fn()
    const p = createPoller({ load, onData, doc })
    p.start()
    await vi.advanceTimersByTimeAsync(10000)
    expect(load).not.toHaveBeenCalled()
    doc.show()
    await vi.advanceTimersByTimeAsync(0)
    expect(load).toHaveBeenCalledTimes(1)
    p.stop()
    expect(doc.listeners.size).toBe(0)
    await vi.advanceTimersByTimeAsync(20000)
    expect(load).toHaveBeenCalledTimes(1)
  })

  it('drops an answer that comes after stop(), and keeps polling after an error', async () => {
    let resolve
    const load = vi.fn(() => new Promise((r) => (resolve = r)))
    const onData = vi.fn()
    const p = createPoller({ load, onData, doc: fakeDoc() })
    p.start()
    p.stop()
    resolve({})
    await vi.advanceTimersByTimeAsync(0)
    expect(onData).not.toHaveBeenCalled()

    const failing = vi.fn(async () => {
      throw new Error('offline')
    })
    const onError = vi.fn()
    const q = createPoller({ load: failing, onData, onError, doc: fakeDoc() })
    q.start()
    await vi.advanceTimersByTimeAsync(4000)
    expect(onError).toHaveBeenCalledTimes(2)
    q.stop()
  })
})

describe('what changed between two answers', () => {
  it('sorts arrivals, moves, stays and departures', () => {
    const known = new Map([
      [1, { x: 3, y: 4 }],
      [2, { x: 5, y: 5 }],
      [3, { x: 1, y: 1 }],
    ])
    const d = diffTravellers(known, [
      { id: 1, x: 3, y: 4 },
      { id: 2, x: 6, y: 5 },
      { id: 4, x: 9, y: 9 },
      { id: 4, x: 9, y: 9 },
    ])
    expect(d.stay.map((t) => t.id)).toEqual([1])
    expect(d.move.map((t) => t.id)).toEqual([2])
    expect(d.arrive.map((t) => t.id)).toEqual([4])
    expect(d.leave).toEqual([3])
  })

  it('shows each emote once', () => {
    const shown = new Set()
    const list = [{ id: 1, emote: 'bow', emote_at: '2026-12-06T10:00:00Z' }, { id: 2, emote: null }]
    expect(freshEmotes(list, shown)).toEqual([{ id: 1, emote: 'bow' }])
    expect(freshEmotes(list, shown)).toEqual([])
    expect(freshEmotes([{ id: 1, emote: 'bow', emote_at: '2026-12-06T10:00:05Z' }], shown)).toEqual([{ id: 1, emote: 'bow' }])
  })

  it('walks at its own pace, faster to catch up, never a dash', () => {
    expect(catchUpSpeed(2)).toBe(4)
    expect(catchUpSpeed(20)).toBeCloseTo(6.25)
    expect(catchUpSpeed(200)).toBe(9)
  })

  it('always gives a name', () => {
    expect(travellerName({ name: 'Aiko' }, 'Voyageur')).toBe('Aiko')
    expect(travellerName({ name: null }, 'Voyageur')).toBe('Voyageur')
    expect(travellerName({ name: '  ' }, 'Voyageur')).toBe('Voyageur')
  })
})

describe('the six emotes', () => {
  it('are drawn, as the server lists them', () => {
    expect(EMOTES).toEqual(['wave', 'bow', 'heart', 'laugh', 'surprise', 'sleepy'])
    for (const id of EMOTES) {
      expect(emoteSvg(id)).toMatch(/^<svg/)
      expect(emoteUrl(id)).toMatch(/^data:image\/svg\+xml/)
    }
    expect(emoteSvg('shout')).toBeNull()
  })

  it('pop, float and fade within three seconds; still under reduced motion', () => {
    expect(emotePop(0).alpha).toBe(0)
    expect(emotePop(200).scale).toBeGreaterThan(1)
    expect(emotePop(1500).alpha).toBe(1)
    expect(emotePop(3000).alpha).toBe(0)
    const still = emotePop(200, 3000, true)
    expect(still.scale).toBe(1)
    expect(still.y).toBe(0)
  })
})

describe('tagSlots', () => {
  it('keeps every tag at the feet when nobody is near', () => {
    const s = tagSlots([{ id: 1, x: 100, feet: 100, w: 50 }, { id: 2, x: 300, feet: 100, w: 50 }], { x: 200, feet: 300 })
    expect([...s.values()]).toEqual([0, 0])
  })
  it('puts the second of two neighbours side by side one row lower', () => {
    const s = tagSlots([{ id: 1, x: 100, feet: 100, w: 60 }, { id: 2, x: 132, feet: 100, w: 60 }])
    expect(s.get(1)).toBe(0)
    expect(s.get(2)).toBe(17)
  })
  it('hides the tag of the one behind when it would cover the figure in front', () => {
    // Aiko stands one tile in front of Brian: his tag would sit on her head.
    const s = tagSlots([{ id: 'brian', x: 100, feet: 100, w: 50 }], { x: 100, feet: 132 })
    expect(s.get('brian')).toBe(null)
    // In front of the player, a tag stays where it is.
    expect(tagSlots([{ id: 'brian', x: 100, feet: 132, w: 50 }], { x: 100, feet: 100 }).get('brian')).toBe(0)
  })
})
