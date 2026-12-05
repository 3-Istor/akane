import { existsSync, readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { play, stop } from './audio.js'
import {
  _internals,
  _resetMusic,
  armMusic,
  DEFAULTS,
  dbToGain,
  getMusicState,
  isListeningRoute,
  loadManifest,
  loadTracks,
  nextTrack,
  readSettings,
  saveSettings,
  setMusicOn,
  setMusicRoute,
  validateManifest,
} from './music.js'

const MUSIC_DIR = join(dirname(fileURLToPath(import.meta.url)), '../../public/music')

const track = (id, extra = {}) => ({
  id,
  title: `Titre ${id}`,
  artist: 'Artiste',
  licence: 'CC BY 4.0',
  source: `https://example.org/${id}`,
  file: `${id}.m4a`,
  credit: `« ${id} » par Artiste, CC BY 4.0`,
  ...extra,
})

describe('validateManifest', () => {
  it('keeps good tracks and adds their url', () => {
    const { tracks, errors } = validateManifest({ tracks: [track('pluie', { gain_db: -3 }), track('vent')] })
    expect(errors).toEqual([])
    expect(tracks.map((t) => t.url)).toEqual(['/music/pluie.m4a', '/music/vent.m4a'])
  })

  it('leaves out a track with a missing or wrong field, and says why', () => {
    const { tracks, errors } = validateManifest({
      tracks: [
        track('ok'),
        track('ok'),
        { ...track('nocredit'), credit: '' },
        track('Bad ID'),
        track('http', { source: 'http://example.org' }),
        track('path', { file: '../secret.m4a' }),
        track('wav', { file: 'wav.wav' }),
        track('loud', { gain_db: 12 }),
        null,
      ],
    })
    expect(tracks.map((t) => t.id)).toEqual(['ok'])
    expect(errors.join('\n')).toMatch(/used twice/)
    expect(errors.join('\n')).toMatch(/credit/)
    expect(errors.join('\n')).toMatch(/id: lowercase/)
    expect(errors.join('\n')).toMatch(/source/)
    expect(errors.join('\n')).toMatch(/file/)
    expect(errors.join('\n')).toMatch(/gain_db/)
    expect(errors.join('\n')).toMatch(/not an object/)
  })

  it('refuses something that is not a manifest', () => {
    expect(validateManifest(null).tracks).toEqual([])
    expect(validateManifest({ tracks: 'x' }).errors).toHaveLength(1)
  })

  it('accepts the manifest of frontend/public/music when there is one, and every file it lists is there', () => {
    const path = join(MUSIC_DIR, 'index.json')
    if (!existsSync(path)) return // no track yet: the player says the music is coming
    const data = JSON.parse(readFileSync(path, 'utf8'))
    const { tracks, errors } = validateManifest(data)
    expect(errors).toEqual([])
    expect(tracks.length).toBe(data.tracks.length)
    for (const t of tracks) expect(existsSync(join(MUSIC_DIR, t.file)), t.file).toBe(true)
  })
})

describe('loadManifest', () => {
  it('gives [] without a manifest, when the SPA page answers, or on a network failure', async () => {
    const html = { ok: true, headers: { get: () => 'text/html' }, json: async () => ({}) }
    expect(await loadManifest(async () => ({ ok: false, headers: { get: () => '' } }))).toEqual([])
    expect(await loadManifest(async () => html)).toEqual([])
    expect(await loadManifest(async () => Promise.reject(new Error('offline')))).toEqual([])
  })

  it('gives the valid tracks', async () => {
    const ok = { ok: true, headers: { get: () => 'application/json' }, json: async () => ({ tracks: [track('a')] }) }
    expect((await loadManifest(async () => ok)).map((t) => t.id)).toEqual(['a'])
  })
})

describe('nextTrack', () => {
  const list = [track('a'), track('b'), track('c')]
  it('loops on the chosen track', () => {
    expect(nextTrack(list, 'b', 'b').id).toBe('b')
  })
  it('never repeats the same track in shuffle when there are others', () => {
    for (const r of [0, 0.5, 0.99]) expect(nextTrack(list, 'shuffle', 'a', () => r).id).not.toBe('a')
    expect(nextTrack([track('a')], 'shuffle', 'a').id).toBe('a')
  })
  it('shuffles when the chosen track is gone, and gives null without tracks', () => {
    expect(['a', 'b', 'c']).toContain(nextTrack(list, 'gone').id)
    expect(nextTrack([], 'shuffle')).toBeNull()
  })
})

describe('settings and helpers', () => {
  it('are off by default and remembered on the device', () => {
    const store = new Map()
    const storage = { getItem: (k) => store.get(k) ?? null, setItem: (k, v) => store.set(k, v) }
    expect(readSettings(storage)).toEqual(DEFAULTS)
    expect(DEFAULTS.on).toBe(false)
    saveSettings({ on: true, track: 'b', volume: 0.7 }, storage)
    expect(readSettings(storage)).toEqual({ on: true, track: 'b', volume: 0.7 })
    store.set('akane.music', '{"on":"yes","volume":4}')
    expect(readSettings(storage)).toEqual(DEFAULTS)
  })
  it('know the listening screens and turn dB into a gain', () => {
    expect(isListeningRoute('dojo')).toBe(true)
    expect(isListeningRoute('jlptTest')).toBe(true)
    expect(isListeningRoute('writingDictation')).toBe(true)
    expect(isListeningRoute('session')).toBe(false)
    expect(dbToGain(0)).toBe(1)
    expect(dbToGain(-6)).toBeCloseTo(0.501, 2)
    expect(dbToGain(undefined)).toBe(1)
  })
})

// A fake <audio>: enough for the player (no Web Audio in jsdom, so it uses the element's volume).
class FakeAudio {
  constructor() {
    this.paused = true
    this.volume = 1
    this.src = ''
    this.listeners = {}
    FakeAudio.made.push(this)
  }
  addEventListener(name, fn) {
    this.listeners[name] = fn
  }
  play() {
    this.paused = false
    return Promise.resolve()
  }
  pause() {
    this.paused = true
  }
}
FakeAudio.made = []

describe('the player', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    FakeAudio.made = []
    vi.stubGlobal('Audio', FakeAudio)
    vi.stubGlobal('AudioContext', undefined)
    vi.stubGlobal('webkitAudioContext', undefined)
    const store = new Map()
    vi.stubGlobal('localStorage', { getItem: (k) => store.get(k) ?? null, setItem: (k, v) => store.set(k, v), clear: () => store.clear() })
    _resetMusic()
  })
  afterEach(() => {
    stop()
    _resetMusic()
    vi.useRealTimers()
    vi.unstubAllGlobals()
  })

  const manifest = async () => ({ ok: true, headers: { get: () => 'application/json' }, json: async () => ({ tracks: [track('a'), track('b')] }) })

  it('says the music is coming when there is no track', async () => {
    await loadTracks(async () => ({ ok: false, headers: { get: () => '' } }))
    expect(getMusicState().available).toBe(false)
    setMusicOn(true)
    expect(getMusicState().status).toBe('off') // nothing to play: never a broken control
  })

  it('plays after a tap, ducks under the Japanese audio and comes back, then hushes on a listening screen', async () => {
    await loadTracks(manifest)
    setMusicOn(true)
    const state = getMusicState()
    expect(state.status).toBe('playing')
    expect(JSON.parse(localStorage.getItem('akane.music')).on).toBe(true)
    const deck = _internals.decks.find((d) => d.track)
    expect(deck.el.paused).toBe(false)
    const full = deck.el.volume

    play('/audio/words/ame.m4a') // a Japanese word
    expect(_internals.ducked).toBe(true)
    expect(deck.el.volume).toBeLessThan(full / 4)
    stop()
    vi.advanceTimersByTime(800)
    expect(_internals.ducked).toBe(false)
    expect(deck.el.volume).toBeCloseTo(full)

    setMusicRoute('dojo')
    expect(getMusicState().status).toBe('paused')
    vi.advanceTimersByTime(1000)
    expect(deck.el.paused).toBe(true)
    setMusicRoute('session')
    expect(getMusicState().status).toBe('playing')
    expect(deck.el.paused).toBe(false)

    setMusicOn(false)
    vi.advanceTimersByTime(1000)
    expect(_internals.decks.every((d) => d.el.paused)).toBe(true)
  })

  it('left on last time, waits for the end of a touch (iOS ignores pointerdown) to start', async () => {
    const handlers = {}
    vi.stubGlobal('document', {
      visibilityState: 'visible',
      addEventListener: (type, fn) => {
        handlers[type] = fn
      },
      removeEventListener: (type) => {
        delete handlers[type]
      },
    })
    _resetMusic({ on: true, track: 'shuffle', volume: 0.4 })
    await armMusic(manifest)
    expect(getMusicState().status).toBe('waiting')
    expect(handlers.pointerdown).toBeUndefined()
    handlers.touchend()
    expect(getMusicState().status).toBe('playing')
    expect(handlers.click).toBeUndefined() // one tap is enough: the others are let go
  })
})
