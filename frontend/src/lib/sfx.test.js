import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import {
  adoptServerSound,
  PEAK,
  RATE_SOUNDS,
  resetSfx,
  setSoundEnabled,
  sfx,
  SOUNDS,
  soundEnabled,
  subscribeSound,
  unlockAudio,
  installUnlock,
  startsOnlyInGesture,
} from './sfx.js'
import * as audio from './audio.js'

// A pretend Web Audio API that records what is built and keeps every gain value set.
function fakeContext() {
  const made = { oscillators: 0, sources: 0, peaks: [], created: 0, resumed: 0 }
  // Only gains are recorded: frequencies and filters are not loudness.
  const param = (record = false) => {
    const keep = (v) => record && made.peaks.push(v)
    const p = {
      value: 0,
      setValueAtTime: (v) => keep(v) && p,
      linearRampToValueAtTime: (v) => keep(v) && p,
      exponentialRampToValueAtTime: (v) => keep(v) && p,
      setTargetAtTime: () => p,
      cancelScheduledValues: () => p,
    }
    return p
  }
  const node = () => ({ connect: (n) => n, disconnect: () => {} })
  class Ctx {
    constructor() {
      made.created += 1
      made.instance = this
      this.state = 'suspended'
      this.currentTime = 0
      this.sampleRate = 8000
      this.destination = node()
    }
    resume() {
      made.resumed += 1
      this.state = 'running'
      return Promise.resolve()
    }
    createGain() {
      return { ...node(), gain: param(true) }
    }
    createOscillator() {
      made.oscillators += 1
      return { ...node(), type: 'sine', frequency: param(), detune: param(), start: () => {}, stop: () => {} }
    }
    createBiquadFilter() {
      return { ...node(), type: 'lowpass', frequency: param(), Q: param() }
    }
    createBuffer(channels, length) {
      const data = new Float32Array(length)
      return { getChannelData: () => data }
    }
    createBufferSource() {
      made.sources += 1
      return { ...node(), buffer: null, start: () => {}, stop: () => {} }
    }
  }
  return { Ctx, made }
}

const store = new Map()
beforeEach(() => {
  store.clear()
  vi.stubGlobal('localStorage', {
    getItem: (k) => (store.has(k) ? store.get(k) : null),
    setItem: (k, v) => store.set(k, String(v)),
    removeItem: (k) => store.delete(k),
  })
  resetSfx()
})

afterEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('the sound setting', () => {
  it('is on by default', () => {
    expect(soundEnabled()).toBe(true)
  })

  it('is kept on the device for the first screen of the next visit', () => {
    setSoundEnabled(false)
    expect(soundEnabled()).toBe(false)
    expect(store.get('akane.sfx')).toBe('0')
    resetSfx()
    expect(soundEnabled()).toBe(false)
    setSoundEnabled(true)
    resetSfx()
    expect(soundEnabled()).toBe(true)
  })

  it('follows the server once /api/me answers, and passes the answer on', () => {
    const me = { display_name: 'B', sound_effects: false }
    expect(adoptServerSound(me)).toBe(me)
    expect(soundEnabled()).toBe(false)
    adoptServerSound({ sound_effects: true })
    expect(soundEnabled()).toBe(true)
  })

  it('ignores an answer without the setting (an older backend)', () => {
    setSoundEnabled(false)
    adoptServerSound({ display_name: 'B' })
    adoptServerSound(null)
    expect(soundEnabled()).toBe(false)
  })

  it('tells its listeners when it changes, not when it stays', () => {
    const seen = vi.fn()
    const off = subscribeSound(seen)
    setSoundEnabled(false)
    setSoundEnabled(false)
    setSoundEnabled(true)
    off()
    setSoundEnabled(false)
    expect(seen).toHaveBeenCalledTimes(2)
  })

  it('survives a device that refuses storage', () => {
    vi.stubGlobal('localStorage', {
      getItem: () => {
        throw new Error('private')
      },
      setItem: () => {
        throw new Error('private')
      },
    })
    resetSfx()
    expect(soundEnabled()).toBe(true)
    expect(() => setSoundEnabled(false)).not.toThrow()
    expect(soundEnabled()).toBe(false)
  })
})

describe('sfx', () => {
  it('is a no-op without the Web Audio API', () => {
    vi.stubGlobal('AudioContext', undefined)
    vi.stubGlobal('webkitAudioContext', undefined)
    expect(sfx('ok')).toBe(false)
  })

  it('is a no-op when switched off, and builds no context', () => {
    const { Ctx, made } = fakeContext()
    vi.stubGlobal('AudioContext', Ctx)
    setSoundEnabled(false)
    for (const name of SOUNDS) expect(sfx(name)).toBe(false)
    expect(made.created).toBe(0)
  })

  it('creates one context lazily, on the first sound, and wakes it (iOS)', () => {
    const { Ctx, made } = fakeContext()
    vi.stubGlobal('AudioContext', Ctx)
    expect(made.created).toBe(0)
    expect(sfx('tap')).toBe(true)
    expect(sfx('ok')).toBe(true)
    expect(made.created).toBe(1)
    expect(made.resumed).toBe(1)
  })

  it('uses webkitAudioContext on an older Safari', () => {
    const { Ctx, made } = fakeContext()
    vi.stubGlobal('AudioContext', undefined)
    vi.stubGlobal('webkitAudioContext', Ctx)
    expect(sfx('ko')).toBe(true)
    expect(made.created).toBe(1)
  })

  it('plays every sound softly: no gain above the peak of about -10.5 dBFS', () => {
    const { Ctx, made } = fakeContext()
    vi.stubGlobal('AudioContext', Ctx)
    for (const name of SOUNDS) expect(sfx(name)).toBe(true)
    // Loud enough to be heard on a phone, far from clipping.
    expect(PEAK).toBeGreaterThanOrEqual(0.25)
    expect(PEAK).toBeLessThanOrEqual(0.35)
    expect(made.peaks.length).toBeGreaterThan(0)
    expect(Math.max(...made.peaks)).toBeLessThanOrEqual(PEAK)
  })

  it('has the sounds of Home: the omikuji, an ema tag, the lantern, and the card that turns', () => {
    for (const name of ['omikuji', 'ema', 'lantern', 'flip']) expect(SOUNDS).toContain(name)
  })

  it('lights the lantern with a short, low glow: no bright bell, over in about half a second', () => {
    const { Ctx } = fakeContext()
    const freqs = []
    const stops = []
    class Recording extends Ctx {
      createOscillator() {
        const osc = super.createOscillator()
        osc.frequency = { ...osc.frequency, setValueAtTime: (v) => freqs.push(v) }
        osc.stop = (at) => stops.push(at)
        return osc
      }
      createBufferSource() {
        const src = super.createBufferSource()
        src.stop = (at) => stops.push(at)
        return src
      }
    }
    vi.stubGlobal('AudioContext', Recording)
    expect(sfx('lantern')).toBe(true)
    expect(freqs.length).toBeGreaterThan(0)
    expect(Math.max(...freqs)).toBeLessThan(1000)
    expect(Math.max(...stops)).toBeLessThanOrEqual(0.6)
  })

  it('stays silent on Home too when switched off', () => {
    const { Ctx, made } = fakeContext()
    vi.stubGlobal('AudioContext', Ctx)
    setSoundEnabled(false)
    for (const name of ['omikuji', 'ema', 'lantern']) expect(sfx(name)).toBe(false)
    expect(made.created).toBe(0)
  })

  it('goes through a soft limiter when the browser has one', () => {
    const { Ctx } = fakeContext()
    const set = {}
    const param = (name) => ({
      set value(v) {
        set[name] = v
      },
    })
    let wired = false
    class WithLimiter extends Ctx {
      createDynamicsCompressor() {
        return {
          threshold: param('threshold'),
          knee: param('knee'),
          ratio: param('ratio'),
          attack: param('attack'),
          release: param('release'),
          connect: (n) => {
            wired = n === this.destination
            return n
          },
        }
      }
    }
    vi.stubGlobal('AudioContext', WithLimiter)
    expect(sfx('done')).toBe(true)
    expect(wired).toBe(true)
    expect(set.threshold).toBeLessThan(0)
    expect(set.ratio).toBeGreaterThan(1)
  })

  it('has one rating sound per FSRS button', () => {
    expect(RATE_SOUNDS).toEqual({ 1: 'again', 2: 'hard', 3: 'good', 4: 'easy' })
    for (const name of Object.values(RATE_SOUNDS)) expect(SOUNDS).toContain(name)
  })

  it('plays a sound without a tap only once a tap has woken the audio', () => {
    const { Ctx, made } = fakeContext()
    vi.stubGlobal('AudioContext', Ctx)
    expect(sfx('seal', { gesture: false })).toBe(false)
    expect(made.created).toBe(0)
    sfx('tap')
    expect(sfx('seal', { gesture: false })).toBe(true)
  })

  it('ignores an unknown sound', () => {
    const { Ctx } = fakeContext()
    vi.stubGlobal('AudioContext', Ctx)
    expect(sfx('trumpet')).toBe(false)
  })

  it('stays silent while the Japanese audio plays', () => {
    const { Ctx, made } = fakeContext()
    vi.stubGlobal('AudioContext', Ctx)
    vi.stubGlobal(
      'Audio',
      class {
        addEventListener() {}
        play() {
          return Promise.resolve()
        }
        pause() {}
      },
    )
    audio.play('/audio/words/a.m4a')
    expect(audio.getSnapshot().status).toBe('playing')
    expect(sfx('ok')).toBe(false)
    expect(made.oscillators).toBe(0)
    audio.stop()
    expect(sfx('ok')).toBe(true)
  })

  it('never throws, even if the browser refuses to build a sound', () => {
    class Broken {
      constructor() {
        throw new Error('no audio device')
      }
    }
    vi.stubGlobal('AudioContext', Broken)
    expect(sfx('done')).toBe(false)
  })
})

describe('audio unlock on the first gesture (iOS)', () => {
  // The page's document in the app; a plain EventTarget here (the tests run without a DOM).
  const document = new EventTarget()
  installUnlock(document)

  it('wakes one shared context on the first tap and plays a silent sample, then a later sound needs no tap', () => {
    const { Ctx, made } = fakeContext()
    vi.stubGlobal('AudioContext', Ctx)
    document.dispatchEvent(new Event('pointerdown'))
    expect(made.created).toBe(1)
    expect(made.resumed).toBe(1)
    expect(made.sources).toBe(1) // the silent sample
    // A sound after an answer checked by the server (no gesture) uses the same context.
    expect(sfx('ok')).toBe(true)
    document.dispatchEvent(new Event('keydown'))
    expect(made.created).toBe(1)
  })

  it('wakes the context again after iOS interrupted it', () => {
    const { Ctx, made } = fakeContext()
    vi.stubGlobal('AudioContext', Ctx)
    expect(unlockAudio()).toBe(true)
    expect(sfx('tap')).toBe(true)
    const before = made.resumed
    // iOS puts it in 'interrupted' after a call or a trip to the background.
    made.instance.state = 'interrupted'
    document.dispatchEvent(new Event('pointerdown'))
    expect(made.resumed).toBe(before + 1)
    expect(made.instance.state).toBe('running')
    expect(made.created).toBe(1)
  })

  it('on a tab bar tap, makes the context after the move, but on the tap itself in WebKit (iOS)', () => {
    vi.useFakeTimers()
    try {
      const tab = { target: { closest: (sel) => (sel === '.tabbar' ? {} : null) } }
      const { Ctx, made } = fakeContext()
      vi.stubGlobal('AudioContext', Ctx)
      vi.stubGlobal('navigator', { userAgent: 'Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/131.0 Mobile Safari/537.36' })
      expect(unlockAudio(tab)).toBe(false)
      expect(made.created).toBe(0)
      vi.advanceTimersByTime(700)
      expect(made.created).toBe(1)

      resetSfx()
      const ios = fakeContext()
      vi.stubGlobal('AudioContext', ios.Ctx)
      vi.stubGlobal('navigator', { userAgent: 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 Version/18.1 Mobile/15E148 Safari/604.1' })
      expect(unlockAudio(tab)).toBe(true)
      expect(ios.made.created).toBe(1)
      expect(ios.made.sources).toBe(1)
    } finally {
      vi.useRealTimers()
    }
  })

  it('knows which engines start audio only inside the gesture', () => {
    expect(startsOnlyInGesture({ userAgent: 'Mozilla/5.0 (iPhone) AppleWebKit/605.1.15 CriOS/131.0 Mobile/15E148 Safari/604.1' })).toBe(true)
    expect(startsOnlyInGesture({ userAgent: 'Mozilla/5.0 (Macintosh) AppleWebKit/605.1.15 Version/18.1 Safari/605.1.15' })).toBe(true)
    expect(startsOnlyInGesture({ userAgent: 'Mozilla/5.0 (Windows NT 10.0) AppleWebKit/537.36 Chrome/131.0 Safari/537.36' })).toBe(false)
    expect(startsOnlyInGesture({ userAgent: 'Mozilla/5.0 (X11; Linux x86_64; rv:133.0) Gecko/20100101 Firefox/133.0' })).toBe(false)
  })

  it('builds nothing while sounds are off', () => {
    const { Ctx, made } = fakeContext()
    vi.stubGlobal('AudioContext', Ctx)
    setSoundEnabled(false)
    document.dispatchEvent(new Event('touchend'))
    expect(unlockAudio()).toBe(false)
    expect(made.created).toBe(0)
  })

  it('never throws without the Web Audio API', () => {
    vi.stubGlobal('AudioContext', undefined)
    vi.stubGlobal('webkitAudioContext', undefined)
    expect(() => document.dispatchEvent(new Event('pointerdown'))).not.toThrow()
    expect(unlockAudio()).toBe(false)
  })
})
