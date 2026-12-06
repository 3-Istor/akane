import { createElement, lazy } from 'react'

// Screens come in their own chunks (App.jsx). After a release, a page opened before it asks for chunks that the
// new version no longer serves (404): the page is reloaded once to get the new version. A second failure within
// a minute is left to show (no reload loop, e.g. offline).
const KEY = 'akane.chunkReload'
const WINDOW_MS = 60 * 1000

// Reading window.sessionStorage itself can throw (storage blocked by the browser), hence inside the try.
const sessionStore = () => globalThis.sessionStorage

export function reloadOnce({ storage = sessionStore, location = globalThis.location, now = Date.now(), online = globalThis.navigator?.onLine } = {}) {
  if (typeof location?.reload !== 'function') return false
  // Offline, a chunk the service worker does not hold cannot come by reloading: the screen shows its error instead.
  if (online === false) return false
  try {
    const store = typeof storage === 'function' ? storage() : storage
    // Without a place to remember the reload, never reload: a loop is worse than an error.
    if (!store) return false
    const last = Number(store.getItem(KEY) ?? 0)
    if (now - last < WINDOW_MS) return false
    store.setItem(KEY, String(now))
  } catch {
    return false // Storage denied (private mode, blocked): no reload, rather than a possible loop.
  }
  location.reload()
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
