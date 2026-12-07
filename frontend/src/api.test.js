import { afterEach, describe, expect, it, vi } from 'vitest'
import {
  ApiError,
  clearKanjiCache,
  dropKept,
  getKept,
  peekKept,
  prefetchKept,
  request,
  seedKept,
  writeCount,
  finishStory,
  getAchievements,
  getKanji,
  getMe,
  getStats,
  startSession,
  startSessionEarly,
  claimSessionStart,
  keptMe,
  KANJI_CACHE_MS,
  logLookup,
  saveProfile,
} from './api.js'
import { errorMessage, sessionExpired } from './lib/errors.js'
import { setLanguage } from './i18n/index.js'

function stubFetch(impl) {
  const fn = vi.fn(impl)
  vi.stubGlobal('fetch', fn)
  return fn
}

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('getMe', () => {
  it('shares one request between calls made while it is on its way', async () => {
    const fn = stubFetch(async () => new Response('{"display_name":"A"}', { status: 200 }))
    const [a, b] = await Promise.all([getMe(), getMe()])
    expect(fn).toHaveBeenCalledTimes(1)
    expect(a).toEqual(b)
    await getMe()
    expect(fn).toHaveBeenCalledTimes(2)
  })
})

describe('GETs on their way', () => {
  // Home's first load: App and Home ask for /me, StrictMode mounts twice in development.
  it('are shared, each caller with its own copy of the answer', async () => {
    const fn = stubFetch(async () => new Response('{"solid":3,"week":{"done":1}}', { status: 200 }))
    const [a, b] = await Promise.all([getStats(), getStats()])
    expect(fn).toHaveBeenCalledTimes(1)
    expect(a).toEqual(b)
    a.week.done = 9
    expect(b.week.done).toBe(1)
    await getStats()
    expect(fn).toHaveBeenCalledTimes(2) // once answered, a new call asks again
  })

  it('are not shared across paths, and writes never are', async () => {
    const fn = stubFetch(async () => new Response('{}', { status: 200 }))
    await Promise.all([getStats(), getMe(), startSession(), startSession()])
    expect(fn).toHaveBeenCalledTimes(4)
  })

  it('sent before a write are never shared with one asked after it', async () => {
    const pending = []
    const fn = stubFetch(
      (url, init) =>
        new Promise((resolve) => pending.push(() => resolve(new Response(init.method === 'GET' ? '{"solid":1}' : '{}', { status: 200 })))),
    )
    const before = getStats()
    const write = startSession()
    const during = getStats()
    pending.forEach((answer) => answer())
    await Promise.all([before, write, during])
    expect(fn).toHaveBeenCalledTimes(3)
    pending.length = 0
    const old = getStats()
    const write2 = startSession()
    pending[1]()
    await write2
    const after = getStats() // the write is answered: a request of its own, not the GET sent before it
    pending.slice(2).concat(pending[0]).forEach((answer) => answer())
    await Promise.all([old, after])
    expect(fn).toHaveBeenCalledTimes(6)
  })

  it('share a failure, then ask again', async () => {
    const fn = stubFetch(async () => new Response('{"detail":"boom"}', { status: 500 }))
    const errors = await Promise.all([getStats().catch((e) => e), getStats().catch((e) => e)])
    expect(fn).toHaveBeenCalledTimes(1)
    expect(errors.map((e) => e.status)).toEqual([500, 500])
    await getStats().catch(() => {})
    expect(fn).toHaveBeenCalledTimes(2)
  })
})

describe('request', () => {
  it('asks fetch not to follow redirects', async () => {
    const fn = stubFetch(async () => new Response('{"display_name":"A"}', { status: 200 }))
    await getMe()
    expect(fn.mock.calls[0][1].redirect).toBe('manual')
  })

  it('maps an SSO redirect (opaqueredirect) to an expired session', async () => {
    stubFetch(async () => ({ type: 'opaqueredirect', status: 0, ok: false, text: async () => '' }))
    const err = await getMe().catch((e) => e)
    expect(err).toBeInstanceOf(ApiError)
    expect(err.status).toBe(401)
    expect(errorMessage(err)).toBe(sessionExpired())
  })

  it('still reports a network failure as offline', async () => {
    stubFetch(async () => {
      throw new TypeError('Failed to fetch')
    })
    const err = await getMe().catch((e) => e)
    expect(err.status).toBe(0)
  })

  it('returns parsed JSON on success', async () => {
    stubFetch(async () => new Response('{"display_name":"A"}', { status: 200 }))
    expect(await getMe()).toEqual({ display_name: 'A' })
  })
})

describe('logLookup', () => {
  it('posts the lookup and ignores a server error', async () => {
    const fn = stubFetch(async () => new Response('{"detail":"x"}', { status: 422 }))
    const onExpired = vi.fn()
    logLookup({ kind: 'reading', item_slug: 'ame' }, onExpired)
    await vi.waitFor(() => expect(fn).toHaveBeenCalledTimes(1))
    expect(fn.mock.calls[0][0]).toBe('/api/lookups')
    expect(JSON.parse(fn.mock.calls[0][1].body)).toEqual({ kind: 'reading', item_slug: 'ame' })
    await new Promise((r) => setTimeout(r, 0))
    expect(onExpired).not.toHaveBeenCalled()
  })

  it('reports an expired session', async () => {
    stubFetch(async () => ({ type: 'opaqueredirect', status: 0, ok: false, text: async () => '' }))
    const onExpired = vi.fn()
    logLookup({ kind: 'meaning' }, onExpired)
    await vi.waitFor(() => expect(onExpired).toHaveBeenCalledTimes(1))
  })
})

describe('finishStory', () => {
  it('sends word_slugs only when given', async () => {
    const fn = stubFetch(async () => new Response('{"added":1}', { status: 200 }))
    await finishStory('s', true, ['ame'])
    await finishStory('s', false)
    expect(JSON.parse(fn.mock.calls[0][1].body)).toEqual({ add_words: true, word_slugs: ['ame'] })
    expect(JSON.parse(fn.mock.calls[1][1].body)).toEqual({ add_words: false })
  })
})

describe('v0.2 calls', () => {
  it('sends typed only when there is one', async () => {
    const { review } = await import('./api.js')
    const fn = stubFetch(async () => new Response('{"card_id":1}', { status: 200 }))
    await review(1, 3, 1200, 'やま')
    await review(2, 1, 900)
    await review(3, 2, 900, '')
    expect(JSON.parse(fn.mock.calls[0][1].body)).toEqual({ card_id: 1, rating: 3, duration_ms: 1200, typed: 'やま' })
    expect(JSON.parse(fn.mock.calls[1][1].body)).toEqual({ card_id: 2, rating: 1, duration_ms: 900 })
    expect(JSON.parse(fn.mock.calls[2][1].body)).toEqual({ card_id: 3, rating: 2, duration_ms: 900 })
  })

  it('sends confident and first_typed with a typed reading only', async () => {
    const { review } = await import('./api.js')
    const fn = stubFetch(async () => new Response('{"card_id":1,"golden":true}', { status: 200 }))
    await review(1, 1, 800, 'こんにち', { confident: true, first_typed: 'こんいち' })
    await review(2, 3, 800, undefined, { confident: true })
    expect(JSON.parse(fn.mock.calls[0][1].body)).toEqual({
      card_id: 1,
      rating: 1,
      duration_ms: 800,
      typed: 'こんにち',
      confident: true,
      first_typed: 'こんいち',
    })
    expect(JSON.parse(fn.mock.calls[1][1].body)).toEqual({ card_id: 2, rating: 3, duration_ms: 800 })
  })

  it('patches settings from an object or a number', async () => {
    const { updateSettings } = await import('./api.js')
    const fn = stubFetch(async () => new Response('{}', { status: 200 }))
    await updateSettings({ reading_per_day: 7 })
    await updateSettings(12)
    expect(fn.mock.calls[0][1].method).toBe('PATCH')
    expect(JSON.parse(fn.mock.calls[0][1].body)).toEqual({ reading_per_day: 7 })
    expect(JSON.parse(fn.mock.calls[1][1].body)).toEqual({ new_per_day: 12 })
  })

  it('asks for the pitfalls and moves them forward', async () => {
    const { getPitfalls, reviewPitfallsNow } = await import('./api.js')
    const fn = stubFetch(async () => new Response('{"updated":2}', { status: 200 }))
    await getPitfalls()
    await reviewPitfallsNow(['yama', 'kyou'])
    expect(fn.mock.calls[0][0]).toBe('/api/pitfalls')
    expect(fn.mock.calls[1][0]).toBe('/api/pitfalls/review-now')
    expect(JSON.parse(fn.mock.calls[1][1].body)).toEqual({ item_slugs: ['yama', 'kyou'] })
  })
})

describe('profile', () => {
  it('saves the profile with PUT and a JSON body', async () => {
    const fn = stubFetch(async () => new Response('{}', { status: 200 }))
    const body = { nickname: null, character: 'kon', bandana: 'indigo', accessory: null, background: 'sanctuaire' }
    await saveProfile(body)
    expect(fn.mock.calls[0][0]).toBe('/api/profile')
    expect(fn.mock.calls[0][1].method).toBe('PUT')
    expect(JSON.parse(fn.mock.calls[0][1].body)).toEqual(body)
  })

  it('reads the achievements', async () => {
    const fn = stubFetch(async () => new Response('{"unlocked":[],"achievements":[]}', { status: 200 }))
    expect(await getAchievements()).toEqual({ unlocked: [], achievements: [] })
    expect(fn.mock.calls[0][0]).toBe('/api/achievements')
  })
})

describe('language', () => {
  it('sends the language shown in Accept-Language on every request', async () => {
    const fn = stubFetch(async () => new Response('{}', { status: 200 }))
    setLanguage('en')
    await getAchievements()
    setLanguage('fr')
    await finishStory('s', false)
    expect(fn.mock.calls[0][1].headers['Accept-Language']).toBe('en')
    expect(fn.mock.calls[1][1].headers['Accept-Language']).toBe('fr')
  })

  it("applies the profile's language from GET /api/me", async () => {
    const { getLanguage, getLanguageSetting } = await import('./i18n/index.js')
    stubFetch(async () => new Response('{"display_name":"A","language":"en"}', { status: 200 }))
    await getMe()
    expect(getLanguageSetting()).toBe('en')
    expect(getLanguage()).toBe('en')
  })
})

describe('labo calls', () => {
  it('checks a typed reading without reviewing it', async () => {
    const { checkReview } = await import('./api.js')
    const fn = stubFetch(async () => new Response('{"verdict":"close","hint":"small_tsu"}', { status: 200 }))
    expect(await checkReview(7, 'きって')).toEqual({ verdict: 'close', hint: 'small_tsu' })
    expect(fn.mock.calls[0][0]).toBe('/api/reviews/check')
    expect(fn.mock.calls[0][1].method).toBe('POST')
    expect(JSON.parse(fn.mock.calls[0][1].body)).toEqual({ card_id: 7, typed: 'きって' })
  })

  it('posts usage events, with keepalive when asked', async () => {
    const { postEvents } = await import('./api.js')
    const fn = stubFetch(async () => new Response(null, { status: 204 }))
    await postEvents([{ name: 'lab_open' }], { keepalive: true })
    await postEvents([{ name: 'lab_open' }])
    expect(fn.mock.calls[0][0]).toBe('/api/events')
    expect(fn.mock.calls[0][1].keepalive).toBe(true)
    expect(fn.mock.calls[1][1].keepalive).toBeUndefined()
    expect(JSON.parse(fn.mock.calls[0][1].body)).toEqual({ events: [{ name: 'lab_open' }] })
  })

  it('reads the admin usage for a number of days', async () => {
    const { getAdminUsage } = await import('./api.js')
    const fn = stubFetch(async () => new Response('{"days":30,"users":[],"votes":{}}', { status: 200 }))
    expect(await getAdminUsage()).toEqual({ days: 30, users: [], votes: {} })
    expect(fn.mock.calls[0][0]).toBe('/api/admin/usage?days=30')
  })

  it('sends test flags through the settings', async () => {
    const { updateSettings } = await import('./api.js')
    const fn = stubFetch(async () => new Response('{}', { status: 200 }))
    await updateSettings({ flags: { golden: false } })
    expect(JSON.parse(fn.mock.calls[0][1].body)).toEqual({ flags: { golden: false } })
  })
})

describe('getKanji', () => {
  afterEach(() => clearKanjiCache())

  it('asks the server once per kanji and language for a few minutes', async () => {
    const fn = stubFetch(async () => new Response('{"char":"晴"}', { status: 200 }))
    setLanguage('fr')
    expect(await getKanji('晴', 0)).toEqual({ char: '晴' })
    await getKanji('晴', 1000)
    expect(fn).toHaveBeenCalledTimes(1)
    expect(fn.mock.calls[0][0]).toBe(`/api/kanji/${encodeURIComponent('晴')}`)
    setLanguage('en')
    await getKanji('晴', 1000)
    expect(fn).toHaveBeenCalledTimes(2)
    setLanguage('fr')
    await getKanji('晴', KANJI_CACHE_MS + 1)
    expect(fn).toHaveBeenCalledTimes(3)
  })

  it('does not keep a failure', async () => {
    const fn = stubFetch(async () => new Response('{"detail":"no"}', { status: 500 }))
    await getKanji('雨', 0).catch(() => {})
    await getKanji('雨', 1).catch(() => {})
    expect(fn).toHaveBeenCalledTimes(2)
  })
})

describe('the tabs’ kept data', () => {
  afterEach(() => dropKept())

  it('keeps a tab’s answer a short while, and its version changes only with the answer', async () => {
    let body = '{"solid":3}'
    const fn = stubFetch(async () => new Response(body, { status: 200 }))
    expect(peekKept('/stats')).toBe(null)
    await prefetchKept('/stats')
    expect(peekKept('/stats').data).toEqual({ solid: 3 })
    await prefetchKept('/stats') // fresh enough: not asked again
    expect(fn).toHaveBeenCalledTimes(1)
    const a = await getKept('/stats')
    const b = await getKept('/stats')
    expect(a.v).toBe(b.v)
    body = '{"solid":4}'
    const c = await getKept('/stats')
    expect(c.v).not.toBe(a.v)
    expect(peekKept('/stats', 10 * 60 * 1000, Date.now() + 11 * 60 * 1000)).toBe(null)
  })

  it('keeps only the tabs’ paths, and what Home brought', async () => {
    stubFetch(async () => new Response('{"x":1}', { status: 200 }))
    await request('GET', '/kanji')
    expect(peekKept('/kanji')).toBe(null)
    seedKept('/me', { display_name: 'A' })
    expect(peekKept('/me').data).toEqual({ display_name: 'A' })
  })

  it('never seeds an answer asked before a write ended', async () => {
    stubFetch(async () => new Response('{"ok":true}', { status: 200 }))
    const since = writeCount()
    await request('PATCH', '/me/settings', { language: 'en' })
    seedKept('/me', { display_name: 'old' }, since)
    expect(peekKept('/me')).toBe(null)
  })

  it('drops everything at a write, but not at a usage measure', async () => {
    stubFetch(async () => new Response('{"ok":true}', { status: 200 }))
    seedKept('/stats', { solid: 3 })
    await request('POST', '/events', { events: [] })
    expect(peekKept('/stats')).not.toBe(null)
    await request('POST', '/reviews', { card_id: 1 })
    expect(peekKept('/stats')).toBe(null)
  })

  it('never keeps an answer sent before a write ended', async () => {
    let release
    stubFetch(async (url) =>
      String(url).includes('/stats') ? new Promise((r) => (release = () => r(new Response('{"solid":3}', { status: 200 })))) : new Response('{}', { status: 200 }),
    )
    const stats = request('GET', '/stats')
    await request('POST', '/reviews', {})
    release()
    await stats
    expect(peekKept('/stats')).toBe(null)
  })
})

describe('the session started from Home’s button', () => {
  afterEach(() => dropKept())

  it('hands the early answer and the /me kept before it to the Session screen, once', async () => {
    const fn = stubFetch(async () => new Response('{"due":[],"new":[]}', { status: 200 }))
    seedKept('/me', { display_name: 'A' })
    const now = Date.now()
    startSessionEarly(now)
    startSessionEarly(now + 100) // a second press while it is fresh: not sent again
    expect(fn).toHaveBeenCalledTimes(1)
    expect(peekKept('/me')).toBe(null) // the write dropped what was kept
    expect(keptMe(now + 200)).toEqual({ display_name: 'A' })
    await expect(claimSessionStart(now + 300)).resolves.toEqual({ due: [], new: [] })
    expect(fn).toHaveBeenCalledTimes(1)
    await claimSessionStart(now + 400) // taken once: a later visit asks again
    expect(fn).toHaveBeenCalledTimes(2)
  })

  it('never hands over a stale start', async () => {
    const fn = stubFetch(async () => new Response('{"due":[],"new":[]}', { status: 200 }))
    const now = Date.now()
    startSessionEarly(now)
    await claimSessionStart(now + 11 * 1000)
    expect(fn).toHaveBeenCalledTimes(2)
    expect(keptMe(now + 12 * 1000)).toBe(null)
  })
})
