import { readFileSync } from 'node:fs'
import { describe, expect, it, vi } from 'vitest'
import { getLanguage } from '../i18n/index.js'
import {
  HOME_VERSION,
  homeQuery,
  isHome,
  readHomeCache,
  readHomeResponse,
  reloadForLogin,
  saveDojoAudio,
  saveHomeCache,
  saveLater,
  takeHome,
} from './home.js'

function memory() {
  const data = {}
  return {
    getItem: (k) => data[k] ?? null,
    setItem: (k, v) => (data[k] = String(v)),
    removeItem: (k) => delete data[k],
    data,
  }
}

const home = (over = {}) => ({ v: HOME_VERSION, user: 7, day: '2026-12-05', me: { display_name: 'B' }, ...over })

function response({ status = 200, type = 'basic', contentType = 'application/json', body = '' } = {}) {
  return {
    status,
    ok: status >= 200 && status < 300,
    type,
    statusText: '',
    headers: { get: (k) => (k.toLowerCase() === 'content-type' ? contentType : null) },
    text: async () => body,
  }
}

describe('home cache', () => {
  it('keeps the last answer per learner and says whether it is for today', () => {
    const s = memory()
    expect(readHomeCache('2026-12-05', s)).toBe(null)
    saveHomeCache(home(), s)
    expect(readHomeCache('2026-12-05', s)).toEqual({ data: home(), sameDay: true })
    // Yesterday's answer is never today's: the caller shows only what does not depend on the day.
    expect(readHomeCache('2026-12-06', s).sameDay).toBe(false)
    saveHomeCache(home({ day: '2026-12-06' }), s)
    expect(readHomeCache('2026-12-06', s)).toEqual({ data: home({ day: '2026-12-06' }), sameDay: true })
  })

  it('never draws one learner\'s Home for another on a shared device', () => {
    const s = memory()
    saveHomeCache(home(), s)
    // Another account opens Home on this phone: the html cannot know who it is before the answer comes, so the
    // previous learner's Home is forgotten and none is drawn at once on this device any more.
    saveHomeCache(home({ user: 8 }), s)
    expect(readHomeCache('2026-12-05', s)).toBe(null)
    expect(s.data['akane.home.7']).toBeUndefined()
    expect(s.data['akane.home.8']).toBeUndefined()
    saveHomeCache(home(), s)
    expect(readHomeCache('2026-12-05', s)).toBe(null)
    expect(Object.keys(s.data).filter((k) => /^akane\.home\.\d/.test(k))).toEqual([])
  })

  it('ignores an answer of another version or a broken one', () => {
    const s = memory()
    saveHomeCache(home({ v: HOME_VERSION + 1 }), s)
    expect(readHomeCache('2026-12-05', s)).toBe(null)
    s.setItem('akane.home.last', '7')
    s.setItem('akane.home.7', '{not json')
    expect(readHomeCache('2026-12-05', s)).toBe(null)
    expect(isHome(null)).toBe(false)
  })

  it('survives a storage that throws', () => {
    const broken = { getItem: () => { throw new Error('no') }, setItem: () => { throw new Error('no') } }
    expect(readHomeCache('2026-12-05', broken)).toBe(null)
    expect(() => saveHomeCache(home(), broken)).not.toThrow()
  })

  it('builds the query from what only the device knows, as index.html does', () => {
    const s = memory()
    expect(homeQuery(s)).toBe('?placement_later=false&dojo_audio=false')
    saveLater(s)
    saveDojoAudio(true, s)
    expect(homeQuery(s)).toBe('?placement_later=true&dojo_audio=true')
    const html = readFileSync(new URL('../../index.html', import.meta.url), 'utf8')
    expect(html).toContain("'akane.placementLater'")
    expect(html).toContain("'akane.dojoAudio'")
    expect(html).toContain("'?placement_later=' + ")
    expect(html).toContain("'&dojo_audio=' + ")
  })
})

describe('home response', () => {
  it('reads a good answer', async () => {
    expect(await readHomeResponse(response({ body: JSON.stringify(home()) }))).toEqual(home())
  })

  it('takes the login page, a redirect or a 401 for an expired session', async () => {
    for (const res of [
      response({ type: 'opaqueredirect', status: 0 }),
      response({ status: 401 }),
      response({ status: 302 }),
      response({ contentType: 'text/html', body: '<!doctype html><html>' }),
    ]) {
      await expect(readHomeResponse(res)).rejects.toMatchObject({ status: 401 })
    }
    await expect(readHomeResponse(response({ status: 500, body: '{"detail":"boom"}' }))).rejects.toMatchObject({
      status: 500,
    })
  })

  it('reloads once for the login, never in a loop', () => {
    const store = {}
    const win = {
      sessionStorage: { getItem: (k) => store[k] ?? null, setItem: (k, v) => (store[k] = v) },
      location: { reload: vi.fn() },
    }
    expect(reloadForLogin(win, 100_000)).toBe(true)
    expect(reloadForLogin(win, 110_000)).toBe(false)
    expect(reloadForLogin(win, 140_001)).toBe(true)
    expect(win.location.reload).toHaveBeenCalledTimes(2)
  })

  it('takes over the request index.html sent, once', async () => {
    const s = memory()
    const early = Promise.resolve(response({ body: JSON.stringify(home()) }))
    const win = { __akaneHome: { q: homeQuery(s), lang: getLanguage(), at: Date.now(), p: early } }
    const fetcher = vi.fn(async () => response({ body: JSON.stringify(home({ day: '2026-12-06' })) }))
    vi.stubGlobal('fetch', fetcher)
    try {
      expect((await takeHome({ storage: s, win })).day).toBe('2026-12-05')
      expect(fetcher).not.toHaveBeenCalled()
      expect((await takeHome({ storage: s, win })).day).toBe('2026-12-06')
      expect(fetcher).toHaveBeenCalledTimes(1)
    } finally {
      vi.unstubAllGlobals()
    }
  })
})
