import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import {
  getRate,
  getSnapshot,
  loadSlowIndex,
  play,
  playSpoken,
  RATES,
  resetSlowIndex,
  setRate,
  snapRate,
  spokenSource,
  stop,
  subscribeRate,
} from './audio.js'

// A fake <audio>: records what it was asked to play and lets the test fire its events.
class FakeAudio {
  static last = null
  constructor() {
    this.listeners = {}
    this.playbackRate = 1
    this.defaultPlaybackRate = 1
    FakeAudio.last = this
  }
  addEventListener(name, fn) {
    this.listeners[name] = fn
  }
  play() {
    return Promise.resolve()
  }
  pause() {}
  fire(name) {
    this.listeners[name]?.()
  }
}

function memoryStorage() {
  const data = new Map()
  return { getItem: (k) => (data.has(k) ? data.get(k) : null), setItem: (k, v) => data.set(k, String(v)), data }
}

const json = (body) => ({ ok: true, headers: { get: () => 'application/json' }, json: async () => body })
const SLOW = { ratio: 0.758, words: ['ame'], stories: { 'ramen-sous-la-pluie': ['01', '02'] } }

beforeEach(() => {
  vi.stubGlobal('Audio', FakeAudio)
  vi.stubGlobal('window', { localStorage: memoryStorage() })
  resetSlowIndex()
})

afterEach(() => {
  stop()
  setRate(1)
  vi.unstubAllGlobals()
})

describe('speed', () => {
  it('offers four speeds and keeps the chosen one on the device', () => {
    expect(RATES).toEqual([0.75, 1, 1.25, 1.5])
    const listener = vi.fn()
    const unsubscribe = subscribeRate(listener)
    setRate(1.25)
    expect(getRate()).toBe(1.25)
    expect(window.localStorage.getItem('akane.audio.rate')).toBe('1.25')
    expect(listener).toHaveBeenCalledTimes(1)
    setRate(3) // not offered: ignored
    expect(getRate()).toBe(1.25)
    unsubscribe()
  })

  it('snaps a rate close to x1 to x1 and keeps it within x0.5 to x2', () => {
    expect(snapRate(0.75 / 0.758)).toBe(1)
    expect(snapRate(0.75 / 0.84)).toBe(0.89)
    expect(snapRate(9)).toBe(2)
    expect(snapRate(0)).toBe(1)
    expect(snapRate(Number.NaN)).toBe(1)
  })
})

describe('spokenSource', () => {
  const slow = { ratio: 0.758, words: new Set(['ame']), stories: { 'ramen-sous-la-pluie': new Set(['01']) } }

  it('takes the slow file below x1 when there is one, at the rate that makes up the difference', () => {
    expect(spokenSource('/audio/words/ame.m4a', 0.75, slow)).toEqual({ src: '/audio/slow/words/ame.m4a', rate: 1 })
    expect(spokenSource('/audio/stories/ramen-sous-la-pluie/01.m4a', 0.75, slow)).toEqual({
      src: '/audio/slow/stories/ramen-sous-la-pluie/01.m4a',
      rate: 1,
    })
  })

  it('stretches the normal file otherwise', () => {
    expect(spokenSource('/audio/words/kasa.m4a', 0.75, slow)).toEqual({ src: '/audio/words/kasa.m4a', rate: 0.75 })
    expect(spokenSource('/audio/stories/ramen-sous-la-pluie/02.m4a', 0.75, slow).src).toBe(
      '/audio/stories/ramen-sous-la-pluie/02.m4a',
    )
    expect(spokenSource('/audio/examples/ame.m4a', 0.75, slow)).toEqual({ src: '/audio/examples/ame.m4a', rate: 0.75 })
    expect(spokenSource('/audio/words/ame.m4a', 1.25, slow)).toEqual({ src: '/audio/words/ame.m4a', rate: 1.25 })
    expect(spokenSource('/audio/words/ame.m4a', 0.75, null)).toEqual({ src: '/audio/words/ame.m4a', rate: 0.75 })
  })
})

describe('loadSlowIndex', () => {
  it('reads slow/index.json once', async () => {
    const fetcher = vi.fn(async () => json(SLOW))
    const index = await loadSlowIndex(fetcher)
    expect(index.ratio).toBe(0.758)
    expect(index.words.has('ame')).toBe(true)
    expect(index.stories['ramen-sous-la-pluie'].has('02')).toBe(true)
    await loadSlowIndex(fetcher)
    expect(fetcher).toHaveBeenCalledTimes(1)
    expect(fetcher).toHaveBeenCalledWith('/audio/slow/index.json')
  })

  it('is null without the slow variant (404, the SPA page, no ratio)', async () => {
    expect(await loadSlowIndex(async () => ({ ok: false, headers: { get: () => '' } }))).toBeNull()
    resetSlowIndex()
    expect(await loadSlowIndex(async () => ({ ok: true, headers: { get: () => 'text/html' }, json: async () => ({}) }))).toBeNull()
    resetSlowIndex()
    expect(await loadSlowIndex(async () => json({ words: [] }))).toBeNull()
  })
})

describe('play', () => {
  it('plays at x1 with the pitch preserved unless a rate is given (the ear dojo, the JLPT)', () => {
    setRate(0.75)
    play('/audio/dojo/metan/hashi.m4a')
    const audio = FakeAudio.last
    expect(audio.src).toBe('/audio/dojo/metan/hashi.m4a')
    expect(audio.playbackRate).toBe(1)
    expect(audio.preservesPitch).toBe(true)
    expect(audio.webkitPreservesPitch).toBe(true)
    expect(audio.mozPreservesPitch).toBe(true)
  })

  it('plays spoken audio at the learner speed, from the slow file when there is one', async () => {
    await loadSlowIndex(async () => json(SLOW))
    setRate(1.5)
    playSpoken('/audio/words/ame.m4a')
    expect(FakeAudio.last.src).toBe('/audio/words/ame.m4a')
    expect(FakeAudio.last.playbackRate).toBe(1.5)
    setRate(0.75)
    playSpoken('/audio/words/ame.m4a')
    expect(FakeAudio.last.src).toBe('/audio/slow/words/ame.m4a')
    expect(FakeAudio.last.playbackRate).toBe(1)
    // The button's state follows the word's own url, not the slow file.
    expect(getSnapshot()).toEqual({ url: '/audio/words/ame.m4a', status: 'playing' })
  })

  it('falls back to the normal file, stretched, when the slow one fails', async () => {
    await loadSlowIndex(async () => json(SLOW))
    setRate(0.75)
    const onEnd = vi.fn()
    playSpoken('/audio/words/ame.m4a', { onEnd })
    FakeAudio.last.fire('error')
    expect(FakeAudio.last.src).toBe('/audio/words/ame.m4a')
    expect(FakeAudio.last.playbackRate).toBe(0.75)
    expect(getSnapshot().status).toBe('playing')
    FakeAudio.last.fire('ended')
    expect(onEnd).toHaveBeenCalledTimes(1)
  })

  it('falls back too when the play promise fails first, and a late rejection does not stop the fallback', async () => {
    await loadSlowIndex(async () => json(SLOW))
    setRate(0.75)
    const notSupported = Object.assign(new Error('no source'), { name: 'NotSupportedError' })
    let reject
    FakeAudio.prototype.play = function play() {
      if (this.src.includes('/slow/')) return new Promise((_, r) => (reject = r))
      return Promise.resolve()
    }
    try {
      const onError = vi.fn()
      playSpoken('/audio/stories/ramen-sous-la-pluie/01.m4a', { onError })
      FakeAudio.last.fire('error') // the event first: the normal file takes over
      reject(notSupported) // then the slow file's promise: ignored
      await Promise.resolve()
      await Promise.resolve()
      expect(FakeAudio.last.src).toBe('/audio/stories/ramen-sous-la-pluie/01.m4a')
      expect(getSnapshot().status).toBe('playing')
      expect(onError).not.toHaveBeenCalled()
      // That slow file is not tried again.
      playSpoken('/audio/stories/ramen-sous-la-pluie/01.m4a')
      expect(FakeAudio.last.src).toBe('/audio/stories/ramen-sous-la-pluie/01.m4a')
      // The promise first (another slow file): the fallback too.
      playSpoken('/audio/stories/ramen-sous-la-pluie/02.m4a', { onError })
      expect(FakeAudio.last.src).toBe('/audio/slow/stories/ramen-sous-la-pluie/02.m4a')
      reject(notSupported)
      await Promise.resolve()
      await Promise.resolve()
      expect(FakeAudio.last.src).toBe('/audio/stories/ramen-sous-la-pluie/02.m4a')
      expect(onError).not.toHaveBeenCalled()
    } finally {
      FakeAudio.prototype.play = function play() {
        return Promise.resolve()
      }
    }
  })

  it('changes the speed of the sound being heard at once', () => {
    setRate(1)
    playSpoken('/audio/words/kasa.m4a')
    setRate(1.25)
    expect(FakeAudio.last.playbackRate).toBe(1.25)
  })
})
