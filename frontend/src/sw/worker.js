/* global self, caches, BUILD, ENTRY, PRECACHE, ALL, SHELL, ASSETS_CACHE, ROUTES, FRESH_WAIT_MS, shellCache, staleCaches, staleAssets, routeOf, keepable, isShell, OFFLINE_PAGE */
// Akane's service worker (docs/qualite-de-service.md, « Service worker »). vite.sw.js writes /sw.js from this file,
// the rules of src/sw/rules.js and the build's lists: BUILD (this build's id), ENTRY (its main chunk), PRECACHE (the
// app shell's files, fetched at install), ALL (every file of the build, kept in the cache while they last).
//
// Update: a new worker installs in the background and waits; it never takes over a page by itself. The app asks it
// to (lib/sw.js) when the page is already this build's code, or at a quiet moment on a tab's own screen (then the
// page reloads, never in the middle of a session, a story or a writing exercise).

let assets = null // the opened assets cache, kept while this worker runs
const openAssets = () => (assets ??= caches.open(ASSETS_CACHE))

// Files fetched at once while installing: a phone far from the server (150 ms a round trip) would take half a
// minute for 180 files one by one.
const PARALLEL = 6

async function precache() {
  const cache = await caches.open(ASSETS_CACHE)
  const queue = [...PRECACHE]
  const one = async (path) => {
    if (await cache.match(path)) return // same name, same content: kept from an earlier build (or an install cut short)
    const res = await fetch(path, { credentials: 'same-origin', redirect: 'error' })
    if (!keepable(path, res)) throw new Error(`precache: ${path} ${res.status}`)
    await cache.put(path, res)
  }
  const lane = async () => {
    while (queue.length) await one(queue.shift())
  }
  await Promise.all(Array.from({ length: PARALLEL }, lane))
  // The shell of this build, checked to be the app's own page (never a login page answered in its place).
  const res = await fetch(SHELL, { credentials: 'same-origin', redirect: 'error', cache: 'no-cache' })
  const html = res.ok && keepable(SHELL, res) ? await res.clone().text() : ''
  if (!isShell(html)) throw new Error('precache: the shell is not the app')
  await (await caches.open(shellCache(BUILD))).put(SHELL, res)
}

self.addEventListener('install', (event) => {
  // Static routes (Chrome 123 and later; ROUTES in rules.js): the API straight to the network and the app's code
  // straight from the cache, without waking this script for each request. Elsewhere the fetch handler below does
  // the same.
  if (typeof event.addRoutes === 'function') event.addRoutes(ROUTES).catch(() => {})
  // A failure (offline, an expired login) leaves the worker uninstalled: the browser tries again at a later visit.
  event.waitUntil(precache())
})

self.addEventListener('activate', (event) => {
  event.waitUntil(
    (async () => {
      for (const name of staleCaches(await caches.keys(), BUILD)) await caches.delete(name)
      const cache = await caches.open(ASSETS_CACHE)
      const keys = (await cache.keys()).map((r) => r.url)
      for (const url of staleAssets(keys, ALL)) await cache.delete(url)
      // The navigation request leaves at once, while this worker starts (an opening never waits for it).
      if (self.registration.navigationPreload) await self.registration.navigationPreload.enable()
      await self.clients.claim()
    })(),
  )
})

// Files the page used before this worker was there (fonts, the shrine's atlas): kept now, from the browser's cache
// most of the time, so the next opening (or one offline) has them. Only files of this build.
async function keep(paths) {
  const cache = await openAssets()
  const known = new Set(ALL)
  for (const path of paths) {
    if (typeof path !== 'string' || !known.has(path) || (await cache.match(path))) continue
    try {
      const res = await fetch(path, { credentials: 'same-origin', redirect: 'error' })
      if (keepable(path, res)) await cache.put(path, res)
    } catch {
      // offline or a login in the way: kept another time
    }
  }
}

self.addEventListener('message', (event) => {
  const data = event.data || {}
  if (data.type === 'keep' && Array.isArray(data.paths)) event.waitUntil(keep(data.paths.slice(0, 200)))
  else if (data.type === 'activate') self.skipWaiting()
  else if (data.type === 'version' && event.ports[0]) event.ports[0].postMessage({ build: BUILD, entry: ENTRY })
})

async function navigate(event) {
  try {
    const early = await event.preloadResponse
    // As the network answered: a redirect to the login, its page, an error. Never stored.
    return early || (await fetch(event.request))
  } catch {
    const shell = await caches.match(SHELL, { cacheName: shellCache(BUILD) }) || (await caches.match(SHELL))
    return shell || new Response(OFFLINE_PAGE, { headers: { 'Content-Type': 'text/html; charset=utf-8' } })
  }
}

async function cacheFirst(event) {
  const cache = await openAssets()
  const hit = await cache.match(event.request)
  if (hit) return hit
  const res = await fetch(event.request)
  const path = new URL(event.request.url).pathname
  if (keepable(path, res)) event.waitUntil(cache.put(event.request, res.clone()))
  return res
}

async function staleWhileRevalidate(event) {
  const cache = await openAssets()
  const hit = await cache.match(event.request, { ignoreSearch: true })
  const path = new URL(event.request.url).pathname
  const fresh = fetch(event.request, { cache: 'no-cache' }).then(async (res) => {
    if (keepable(path, res)) await cache.put(path, res.clone())
    return res
  })
  event.waitUntil(fresh.catch(() => {}))
  return hit || fresh
}

// versions.json: the network first, revalidated (nginx answers 304 when unchanged), so this visit plays the newest
// version of every audio file; the stored copy only when the network fails, or has not answered in FRESH_WAIT_MS
// (the network's answer is still kept for the next time).
async function networkFirst(event) {
  const cache = await openAssets()
  const path = new URL(event.request.url).pathname
  const fresh = fetch(event.request, { cache: 'no-cache' }).then(async (res) => {
    if (keepable(path, res)) await cache.put(path, res.clone())
    return res
  })
  event.waitUntil(fresh.catch(() => {}))
  let timer
  const late = new Promise((resolve) => {
    timer = setTimeout(resolve, FRESH_WAIT_MS)
  })
  const first = await Promise.race([fresh.catch(() => null), late])
  clearTimeout(timer)
  if (first && keepable(path, first)) return first // never a login page answered in its place
  const hit = await cache.match(path)
  if (hit) return hit
  return first || fresh
}

self.addEventListener('fetch', (event) => {
  const kind = routeOf(event.request, self.location.origin)
  if (kind === 'navigate') event.respondWith(navigate(event))
  else if (kind === 'immutable') event.respondWith(cacheFirst(event))
  else if (kind === 'index') event.respondWith(staleWhileRevalidate(event))
  else if (kind === 'fresh') event.respondWith(networkFirst(event))
  // 'skip': not answered here, the browser goes to the network as without a worker.
})
