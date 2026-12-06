import { createHash } from 'node:crypto'
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs'
import { join, relative } from 'node:path'
import { fileURLToPath } from 'node:url'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { loadAudioVersions, loadSlowIndex, play, playSpoken, resetAudioVersions, resetSlowIndex, retryGap, setRate, stop, versioned } from './audio.js'

class FakeAudio {
  static last = null
  constructor() {
    this.listeners = {}
    FakeAudio.last = this
  }
  addEventListener(name, fn) {
    this.listeners[name] = fn
  }
  play() {
    return Promise.resolve()
  }
  pause() {}
}

const json = (body) => ({ ok: true, headers: { get: () => 'application/json' }, json: async () => body })
const VERSIONS = {
  words: { ame: '1a2b3c4d', 'a b': '0f0f0f0f' },
  stories: { 'ramen-sous-la-pluie': { '01': 'abcdef12' } },
  slow: { words: { ame: '99999999' } },
  dojo: { metan: { hashi: '12345678' } },
  jlpt: { 'n5-li-01': 'deadbeef' },
}

beforeEach(() => {
  vi.stubGlobal('Audio', FakeAudio)
  vi.stubGlobal('window', { localStorage: { getItem: () => null, setItem: () => {} } })
  resetAudioVersions()
  resetSlowIndex()
})

afterEach(() => {
  stop()
  setRate(1)
  vi.unstubAllGlobals()
})

describe('versioned', () => {
  it('adds the content hash of a known file to its url', () => {
    expect(versioned('/audio/words/ame.m4a', VERSIONS)).toBe('/audio/words/ame.m4a?v=1a2b3c4d')
    expect(versioned('/audio/words/a%20b.m4a', VERSIONS)).toBe('/audio/words/a%20b.m4a?v=0f0f0f0f')
    expect(versioned('/audio/stories/ramen-sous-la-pluie/01.m4a', VERSIONS)).toBe('/audio/stories/ramen-sous-la-pluie/01.m4a?v=abcdef12')
    expect(versioned('/audio/dojo/metan/hashi.m4a', VERSIONS)).toBe('/audio/dojo/metan/hashi.m4a?v=12345678')
  })

  it('leaves the url as it is without the index, for an unknown file or anything else', () => {
    expect(versioned('/audio/words/ame.m4a', null)).toBe('/audio/words/ame.m4a')
    expect(versioned('/audio/words/kasa.m4a', VERSIONS)).toBe('/audio/words/kasa.m4a')
    expect(versioned('/audio/stories/ramen-sous-la-pluie.m4a', VERSIONS)).toBe('/audio/stories/ramen-sous-la-pluie.m4a')
    expect(versioned('/audio/words/%E0%A4%A.m4a', VERSIONS)).toBe('/audio/words/%E0%A4%A.m4a')
    expect(versioned('/music/rain.mp3', VERSIONS)).toBe('/music/rain.mp3')
    expect(versioned('/audio/words/ame.m4a', { words: { ame: '<script>' } })).toBe('/audio/words/ame.m4a')
  })
})

describe('playing with versions', () => {
  it('asks for the versioned file once the index is loaded, revalidated each visit', async () => {
    const fetcher = vi.fn(async () => json(VERSIONS))
    await loadAudioVersions(fetcher)
    expect(fetcher).toHaveBeenCalledWith('/audio/versions.json', { cache: 'no-cache' })
    await loadAudioVersions(fetcher)
    expect(fetcher).toHaveBeenCalledTimes(1)
    play('/audio/jlpt/n5-li-01.m4a')
    expect(FakeAudio.last.src).toBe('/audio/jlpt/n5-li-01.m4a?v=deadbeef')
  })

  it('versions the slow file too when it plays in place of the normal one', async () => {
    await loadAudioVersions(async () => json(VERSIONS))
    await loadSlowIndex(async () => json({ ratio: 0.758, words: ['ame'], stories: {} }))
    setRate(0.75)
    playSpoken('/audio/words/ame.m4a')
    expect(FakeAudio.last.src).toBe('/audio/slow/words/ame.m4a?v=99999999')
  })

  it('plays the plain url when the index is missing, and tries it again next time', async () => {
    expect(await loadAudioVersions(async () => ({ ok: false, headers: { get: () => '' } }))).toBeNull()
    play('/audio/words/ame.m4a')
    expect(FakeAudio.last.src).toBe('/audio/words/ame.m4a')
    expect(await loadAudioVersions(async () => json(VERSIONS))).toEqual(VERSIONS)
  })
})

describe('retrying versions.json after a failed load', () => {
  const missing = async () => ({ ok: false, headers: { get: () => '' } })
  afterEach(() => vi.useRealTimers())

  it('waits 30 s, then twice as long, up to 10 min', () => {
    expect([1, 2, 3, 4, 5, 6, 9].map(retryGap)).toEqual([30000, 60000, 120000, 240000, 480000, 600000, 600000])
  })

  it('tries again by itself after a short wait, then stops once loaded', async () => {
    vi.useFakeTimers()
    let ok = false
    const fetcher = vi.fn(async () => (ok ? json(VERSIONS) : missing()))
    expect(await loadAudioVersions(fetcher)).toBeNull()
    expect(fetcher).toHaveBeenCalledTimes(1)
    await vi.advanceTimersByTimeAsync(29000)
    expect(fetcher).toHaveBeenCalledTimes(1) // not hammered
    await vi.advanceTimersByTimeAsync(1000)
    expect(fetcher).toHaveBeenCalledTimes(2) // failed again: next in 1 min
    ok = true
    await vi.advanceTimersByTimeAsync(60000)
    expect(fetcher).toHaveBeenCalledTimes(3)
    play('/audio/jlpt/n5-li-01.m4a')
    expect(FakeAudio.last.src).toBe('/audio/jlpt/n5-li-01.m4a?v=deadbeef')
    await vi.advanceTimersByTimeAsync(3600000)
    expect(fetcher).toHaveBeenCalledTimes(3)
  })

  it('tries again at a play once the wait is over, never at every play', async () => {
    vi.useFakeTimers()
    let ok = false
    const fetcher = vi.fn(async () => (ok ? json(VERSIONS) : missing()))
    await loadAudioVersions(fetcher)
    for (let i = 0; i < 4; i += 1) await vi.advanceTimersByTimeAsync(retryGap(i + 1)) // the timer's four retries
    expect(fetcher).toHaveBeenCalledTimes(5)
    await vi.advanceTimersByTimeAsync(3600000)
    expect(fetcher).toHaveBeenCalledTimes(5) // no more timers
    ok = true
    play('/audio/words/ame.m4a')
    expect(FakeAudio.last.src).toBe('/audio/words/ame.m4a') // this play: the plain url, while the index loads
    await vi.advanceTimersByTimeAsync(0)
    expect(fetcher).toHaveBeenCalledTimes(6)
    play('/audio/words/ame.m4a')
    expect(FakeAudio.last.src).toBe('/audio/words/ame.m4a?v=1a2b3c4d')
  })

  it('never at a play before the wait is over', async () => {
    vi.useFakeTimers()
    const fetcher = vi.fn(missing)
    await loadAudioVersions(fetcher)
    for (let i = 0; i < 5; i += 1) play('/audio/words/ame.m4a')
    await vi.advanceTimersByTimeAsync(0)
    expect(fetcher).toHaveBeenCalledTimes(1)
  })
})

// The committed index must match the files: after audio is regenerated, `python3 tools/voice/make_index.py`.
describe('frontend/public/audio/versions.json', () => {
  const audio = fileURLToPath(new URL('../../public/audio/', import.meta.url))
  const files = []
  const walk = (dir) => {
    for (const name of readdirSync(dir)) {
      const path = join(dir, name)
      if (statSync(path).isDirectory()) walk(path)
      else if (name.endsWith('.m4a')) files.push(path)
    }
  }

  it('gives every audio file the hash of its content (rerun make_index.py after a regeneration)', () => {
    if (!existsSync(join(audio, 'versions.json'))) return
    const index = JSON.parse(readFileSync(join(audio, 'versions.json'), 'utf8'))
    walk(audio)
    const stale = files.filter((path) => {
      const parts = relative(audio, path).slice(0, -'.m4a'.length).split(/[\\/]/)
      const listed = parts.reduce((node, part) => node?.[part], index)
      return listed !== createHash('sha256').update(readFileSync(path)).digest('hex').slice(0, 8)
    })
    expect(stale.map((path) => relative(audio, path))).toEqual([])
  })
})

// nginx keeps /audio/ a week: each index the app reads must have its own short cache, the manifests none at all.
describe('nginx cache of the audio indexes', () => {
  const conf = readFileSync(fileURLToPath(new URL('../../nginx.conf.template', import.meta.url)), 'utf8')
  const block = (path) => conf.match(new RegExp(`location = ${path.replace(/[.]/g, '\\.')} \\{([^}]*)\\}`))?.[1] ?? ''

  it('revalidates versions.json at each visit', () => {
    expect(block('/audio/versions.json')).toContain('Cache-Control "no-cache"')
  })

  it('keeps every index an hour at most', () => {
    for (const path of ['/audio/stories.json', '/audio/words.json', '/audio/slow/index.json', '/audio/jlpt/index.json', '/audio/dojo/index.json']) {
      expect(block(path), path).toMatch(/max-age=3600/)
    }
  })
})
