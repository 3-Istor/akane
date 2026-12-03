import { createElement, lazy } from 'react'

// Screens come in their own chunks (App.jsx). After a release, a page opened before it asks for chunks that the
// new version no longer serves (404): the page is reloaded once to get the new version. A second failure within
// a minute is left to show (no reload loop, e.g. offline).
const KEY = 'akane.chunkReload'
const WINDOW_MS = 60 * 1000

export function reloadOnce({ storage = globalThis.sessionStorage, location = globalThis.location, now = Date.now() } = {}) {
  try {
    const last = Number(storage?.getItem(KEY) ?? 0)
    if (now - last < WINDOW_MS) return false
    storage?.setItem(KEY, String(now))
  } catch {
    return false // No storage (private mode): no reload, rather than a possible loop.
  }
  location?.reload()
  return true
}

// A loader for React.lazy that reloads the page once when the chunk cannot be fetched.
export function reloadingLoader(load, reload = reloadOnce) {
  return () =>
    load().catch((error) => {
      if (reload()) return new Promise(() => {}) // The page is going away.
      throw error
    })
}

// A screen in its own chunk. Rendered through React.lazy (and its Suspense fallback) only when its chunk is not
// there yet; once preloaded (the first route, see main.jsx, or fetched ahead) it is drawn at once, without the
// fallback and React's short delay before revealing a suspended screen. A screen first shown through lazy keeps
// that path, so it is never remounted by the switch.
export function screen(load, reload = reloadOnce) {
  let loaded = null
  let lazyUsed = false
  let pending = null
  const fetch = () => {
    pending ??= load().then(
      (module) => {
        loaded = module.default
        return module
      },
      (error) => {
        pending = null // Tried again on the next visit.
        throw error
      },
    )
    return pending
  }
  const Lazy = lazy(reloadingLoader(fetch, reload))
  function Screen(props) {
    if (loaded && !lazyUsed) return createElement(loaded, props)
    lazyUsed = true
    return createElement(Lazy, props)
  }
  Screen.preload = () => fetch().catch(() => {}) // A failure shows when the screen is opened.
  return Screen
}
