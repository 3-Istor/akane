import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { _queue, _reset, BATCH, flush, INTERVAL_MS, track } from './track.js'

describe('track', () => {
  let sender
  beforeEach(() => {
    sender = vi.fn(async () => null)
    _reset(sender)
  })
  afterEach(() => {
    vi.useRealTimers()
    vi.unstubAllGlobals()
    _reset()
  })

  it('queues events without sending them at once', () => {
    track('lab_open')
    track('lab_vote', { feature: 'golden', props: { vote: 'like' } })
    expect(sender).not.toHaveBeenCalled()
    expect(_queue).toEqual([{ name: 'lab_open' }, { name: 'lab_vote', feature: 'golden', props: { vote: 'like' } }])
  })

  it('drops a feature name the server would refuse', () => {
    track('lab_try', { feature: 'Not OK!' })
    expect(_queue).toEqual([{ name: 'lab_try' }])
  })

  it('flushes in batches of at most 20, with keepalive, and empties the queue', async () => {
    for (let i = 0; i < 45; i += 1) track('screen_view', { props: { screen: `s${i}` } })
    await flush()
    expect(sender).toHaveBeenCalledTimes(3)
    expect(sender.mock.calls.map((c) => c[0].length)).toEqual([BATCH, BATCH, 5])
    expect(sender.mock.calls[0][1]).toEqual({ keepalive: true })
    expect(sender.mock.calls[0][0][0]).toEqual({ name: 'screen_view', props: { screen: 's0' } })
    expect(_queue).toHaveLength(0)
  })

  it('sends nothing when the queue is empty', async () => {
    await flush()
    expect(sender).not.toHaveBeenCalled()
  })

  it('swallows a failed send', async () => {
    _reset(vi.fn(async () => {
      throw new Error('offline')
    }))
    track('lab_open')
    await expect(flush()).resolves.toBeUndefined()
    expect(_queue).toHaveLength(0)
  })

  it('sends on its own every 10 seconds once started', async () => {
    vi.useFakeTimers()
    _reset(sender)
    track('lab_open')
    await vi.advanceTimersByTimeAsync(INTERVAL_MS)
    expect(sender).toHaveBeenCalledTimes(1)
    expect(sender.mock.calls[0][0]).toEqual([{ name: 'lab_open' }])
  })

  it('posts to /api/events through the real sender', async () => {
    _reset()
    const fetchMock = vi.fn(async () => new Response(null, { status: 204 }))
    vi.stubGlobal('fetch', fetchMock)
    track('lab_toggle', { feature: 'hint', props: { on: false } })
    await flush()
    expect(fetchMock).toHaveBeenCalledTimes(1)
    const [url, init] = fetchMock.mock.calls[0]
    expect(url).toBe('/api/events')
    expect(init.method).toBe('POST')
    expect(init.keepalive).toBe(true)
    expect(JSON.parse(init.body)).toEqual({ events: [{ name: 'lab_toggle', feature: 'hint', props: { on: false } }] })
  })
})
