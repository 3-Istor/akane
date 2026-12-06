// The page's side of the service worker (src/sw/, docs/qualite-de-service.md, « Service worker »).
//
// Registered once the first screen is drawn and the network is quiet, in production only. A new version of the app
// installs in the background; it takes over only:
// - at once, when this page is already its code (the page was just opened from the network, which always serves the
//   newest index.html): nothing to reload;
// - otherwise at a quiet moment: the page comes back into view on a tab's own screen (Aujourd'hui, Lire, Pratiquer,
//   Moi). The page then reloads there, never in the middle of a session, a story or a writing exercise.
// The worker is asked to look for a new version when the page comes back into view (at most every 30 minutes).
import { depthOf } from './tabs.js'

const CHECK_GAP_MS = 30 * 60 * 1000

// A quiet moment to reload into a new version: on a tab's own screen.
export const quietRoute = (routeName) => depthOf(routeName) === 0

// The app's fonts and images fetched so far in this visit (/assets/*.woff2, *.webp).
export function usedFiles(win = globalThis.window) {
  try {
    return [...new Set(win.performance.getEntriesByType('resource').map((e) => new URL(e.name).pathname))].filter((p) =>
      /^\/assets\/[^/]+\.(woff2|webp)$/.test(p),
    )
  } catch {
    return []
  }
}

function askVersion(worker) {
  return new Promise((resolve) => {
    if (typeof MessageChannel !== 'function') return resolve(null)
    const channel = new MessageChannel()
    const timer = setTimeout(() => resolve(null), 2000)
    channel.port1.onmessage = (e) => {
      clearTimeout(timer)
      resolve(e.data ?? null)
    }
    worker.postMessage({ type: 'version' }, [channel.port2])
  })
}

// `currentRoute()`: the name of the route shown; `entry`: this page's main chunk (App.jsx), to compare with the
// worker's. Returns a function that stops the checks.
export function startServiceWorker({ currentRoute, entry, nav = globalThis.navigator, win = globalThis.window } = {}) {
  const sw = nav?.serviceWorker
  if (!sw || !win) return () => {}
  let reg = null
  let waiting = null // a worker of another version, waiting for a quiet moment
  let reloading = false
  let lastCheck = Date.now()

  const takeOver = (worker, reload) => {
    if (reload) {
      sw.addEventListener('controllerchange', () => {
        if (reloading) return
        reloading = true
        win.location.reload()
      })
    }
    worker.postMessage({ type: 'activate' })
  }

  const consider = async (worker) => {
    if (!worker) return
    const info = await askVersion(worker)
    if (info?.entry && info.entry === entry) takeOver(worker, false) // this page is already that version
    else waiting = worker
  }

  const quiet = () => {
    if (waiting && waiting.state === 'installed' && quietRoute(currentRoute())) {
      const w = waiting
      waiting = null
      takeOver(w, Boolean(sw.controller))
    }
  }

  const onVisible = () => {
    if (win.document.visibilityState !== 'visible') return
    quiet()
    if (reg && Date.now() - lastCheck > CHECK_GAP_MS) {
      lastCheck = Date.now()
      reg.update().catch(() => {})
    }
  }

  sw.register('/sw.js', { updateViaCache: 'none' })
    .then((r) => {
      reg = r
      // The fonts and pictures this visit used before the worker was there: it keeps them for the next opening.
      sw.ready.then((ready) => ready.active?.postMessage({ type: 'keep', paths: usedFiles(win) })).catch(() => {})
      consider(r.waiting)
      r.addEventListener('updatefound', () => {
        const next = r.installing
        next?.addEventListener('statechange', () => {
          if (next.state === 'installed' && sw.controller) consider(next)
        })
      })
    })
    .catch(() => {}) // no worker (private mode, blocked): the app works as before

  win.document.addEventListener('visibilitychange', onVisible)
  return () => win.document.removeEventListener('visibilitychange', onVisible)
}
