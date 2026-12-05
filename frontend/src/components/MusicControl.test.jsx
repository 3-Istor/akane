import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { setLanguage, t } from '../i18n/index.js'
import { _resetMusic, loadTracks } from '../lib/music.js'
import MusicControl, { MusicPanel } from './MusicControl.jsx'
import { todayLine } from './TodayTime.jsx'

const json = (data) => async () => ({ ok: true, headers: { get: () => 'application/json' }, json: async () => data })
const track = { id: 'pluie', title: 'Pluie', artist: 'Aki', licence: 'CC BY 4.0', source: 'https://example.org/pluie', file: 'pluie.m4a', credit: '« Pluie » par Aki, CC BY 4.0' }

beforeEach(() => {
  const store = new Map()
  vi.stubGlobal('localStorage', { getItem: (k) => store.get(k) ?? null, setItem: (k, v) => store.set(k, v) })
  _resetMusic()
})
afterEach(() => {
  _resetMusic()
  vi.unstubAllGlobals()
})

describe('MusicControl', () => {
  it('is a quiet round button in the header, off by default', () => {
    const html = renderToStaticMarkup(createElement(MusicControl))
    expect(html).toContain('aria-label="Musique de fond"')
    expect(html).toContain('sound-toggle--off')
    expect(html).toContain('aria-haspopup="dialog"')
  })

  it('says the music is coming when no track is installed', async () => {
    await loadTracks(async () => ({ ok: false, headers: { get: () => '' } }))
    const html = renderToStaticMarkup(createElement(MusicPanel))
    expect(html).toContain('La musique arrive bientôt')
    expect(html).not.toContain('type="range"')
  })

  it('offers on/off, the tracks or shuffle, the volume, and shows the credit', async () => {
    await loadTracks(json({ tracks: [track] }))
    const html = renderToStaticMarkup(createElement(MusicPanel))
    expect(html).toContain('aria-pressed="false"')
    expect(html).toContain('Tous, au hasard')
    expect(html).toContain('Pluie')
    expect(html).toContain('type="range"')
    expect(html).not.toContain('Pluie » par Aki') // shuffle and nothing heard yet: no credit to show
  })
})

describe('todayLine', () => {
  it('says the day in one quiet line, in French and in English', () => {
    const parts = { minutes: 24, parts: [{ activity: 'session', minutes: 11 }, { activity: 'story', minutes: 9 }], alone: false }
    expect(todayLine(t, parts)).toBe("Aujourd'hui : 24 min, dont séance 11, histoire 9")
    expect(todayLine(t, { minutes: 5, parts: [{ activity: 'session', minutes: 5 }], alone: true })).toBe("Aujourd'hui : 5 min (séance)")
    setLanguage('en')
    expect(todayLine(t, parts)).toBe('Today: 24 min, including session 11, story 9')
    expect(todayLine(t, null)).toBe('')
  })
})
