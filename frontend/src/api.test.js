import { afterEach, describe, expect, it, vi } from 'vitest'
import { ApiError, getMe } from './api.js'
import { errorMessage, SESSION_EXPIRED } from './lib/errors.js'

function stubFetch(impl) {
  const fn = vi.fn(impl)
  vi.stubGlobal('fetch', fn)
  return fn
}

afterEach(() => {
  vi.unstubAllGlobals()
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
    expect(errorMessage(err)).toBe(SESSION_EXPIRED)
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
