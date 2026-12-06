import { describe, expect, it, vi } from 'vitest'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import appSource from '../App.jsx?raw'
import { ROUTE_SCREENS } from '../App.jsx'
import { ROUTE_NAMES } from '../router.js'
import { reloadOnce, reloadingLoader, screen } from './chunks.js'

function memory() {
  const map = new Map()
  return { getItem: (k) => map.get(k) ?? null, setItem: (k, v) => map.set(k, v) }
}

describe('reloadOnce', () => {
  it('reloads once, then not again within a minute', () => {
    const storage = memory()
    const location = { reload: vi.fn() }
    expect(reloadOnce({ storage, location, now: 1_000_000 })).toBe(true)
    expect(reloadOnce({ storage, location, now: 1_030_000 })).toBe(false)
    expect(location.reload).toHaveBeenCalledTimes(1)
    expect(reloadOnce({ storage, location, now: 1_070_000 })).toBe(true)
  })

  it('never reloads offline: the chunk would not come', () => {
    const location = { reload: vi.fn() }
    expect(reloadOnce({ storage: memory(), location, now: 1_000_000, online: false })).toBe(false)
    expect(location.reload).not.toHaveBeenCalled()
  })

  it('never reloads without storage', () => {
    const storage = {
      getItem: () => {
        throw new Error('denied')
      },
    }
    const location = { reload: vi.fn() }
    expect(reloadOnce({ storage, location })).toBe(false)
    expect(location.reload).not.toHaveBeenCalled()
  })

  it('never reloads when there is no storage at all', () => {
    const location = { reload: vi.fn() }
    expect(reloadOnce({ storage: null, location })).toBe(false)
    expect(reloadOnce({ storage: undefined, location })).toBe(false)
    expect(location.reload).not.toHaveBeenCalled()
  })

  it('never reloads when reading the storage itself throws', () => {
    const location = { reload: vi.fn() }
    const storage = () => {
      throw new Error('SecurityError')
    }
    expect(reloadOnce({ storage, location })).toBe(false)
    expect(location.reload).not.toHaveBeenCalled()
  })
})

describe('reloadingLoader', () => {
  it('passes a loaded chunk through', async () => {
    const module = { default: () => null }
    await expect(reloadingLoader(() => Promise.resolve(module), () => true)()).resolves.toBe(module)
  })

  it('rethrows when it may not reload', async () => {
    const error = new Error('404')
    await expect(reloadingLoader(() => Promise.reject(error), () => false)()).rejects.toBe(error)
  })

  it('reloads and waits when the chunk is gone', async () => {
    const reload = vi.fn(() => true)
    const pending = reloadingLoader(() => Promise.reject(new Error('404')), reload)()
    const winner = await Promise.race([pending.then(() => 'settled', () => 'settled'), new Promise((r) => setTimeout(() => r('pending'), 20))])
    expect(winner).toBe('pending')
    expect(reload).toHaveBeenCalledTimes(1)
  })
})

describe('screen', () => {
  it('fetches its chunk once, however often it is preloaded', async () => {
    const Page = () => null
    const load = vi.fn(() => Promise.resolve({ default: Page }))
    const Screen = screen(load, () => false)
    await Promise.all([Screen.preload(), Screen.preload()])
    expect(load).toHaveBeenCalledTimes(1)
  })

  it('draws a preloaded screen at once, without suspending', async () => {
    const Page = (props) => createElement('p', null, props.text)
    const Screen = screen(() => Promise.resolve({ default: Page }), () => false)
    await Screen.preload()
    expect(renderToStaticMarkup(createElement(Screen, { text: 'là' }))).toBe('<p>là</p>')
  })

  it('tries again after a failed fetch', async () => {
    const load = vi.fn().mockRejectedValueOnce(new Error('offline')).mockResolvedValue({ default: () => null })
    const Screen = screen(load, () => false)
    await Screen.preload()
    await Screen.preload()
    expect(load).toHaveBeenCalledTimes(2)
  })
})

describe('App screens', () => {
  it('gives every route but home a screen in its own chunk', () => {
    const missing = ROUTE_NAMES.filter((name) => name !== 'home' && typeof ROUTE_SCREENS[name]?.preload !== 'function')
    expect(missing).toEqual([])
  })

  it('imports no screen statically but Home', () => {
    const statics = [...appSource.matchAll(/^import\s+[^\n]*from\s+'\.\/screens\/([^']+)'/gm)].map((m) => m[1])
    expect(statics).toEqual(['Home.jsx'])
  })
})
