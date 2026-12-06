// The service worker's rules (docs/qualite-de-service.md, « Service worker »), pure so they are tested here and
// pasted as they are into /sw.js by vite.sw.js. No import, no export but these functions and constants.
//
// - /api/*: never touched (network, as without a worker). Home has its own cache in localStorage.
// - A navigation (opening the app, a reload): always the network, never a stored page, so the company login (SSO)
//   sees every opening and its redirects reach the browser as they are. Only when the network fails (no connection)
//   is the stored shell given, and the app says it is offline.
// - /assets/*: files named by their content (Vite's hash), immutable: from the cache, else the network, then kept.
// - The audio and music indexes: from the cache at once, refreshed in the background.
// - versions.json: the network first (revalidated), the cache only when the network fails or is too slow: a
//   regenerated audio file is heard in this very visit, not the next one.
// - Anything else (audio files, icons, the manifest): the network, as without a worker.
// - Nothing is ever kept unless it is a plain 200 of this site, not redirected, of the type its name says: a login
//   page answered in place of a file is never stored.

export const SHELL = '/index.html'

// The files whose content changes under the same name and are read at each visit: served from the cache, refreshed.
export const INDEXES = new Set([
  '/audio/words.json',
  '/audio/stories.json',
  '/audio/jlpt/index.json',
  '/audio/slow/index.json',
  '/audio/dojo/index.json',
  '/music/index.json',
])

// The files read fresh at each visit, the stored copy only offline: the version of every audio file (lib/audio.js).
// From the cache first, it would be one visit late: the page would ask for the old ?v= of a regenerated file.
export const FRESH = new Set(['/audio/versions.json'])

// How long the network has to answer a FRESH file before the stored copy is given (it is still kept when it comes).
export const FRESH_WAIT_MS = 4000

// The same rules for the browser itself (static routing, Chrome 123 and later), checked before the fetch handler:
// the API always from the network, the app's code (named by content) from the cache when there, else the network.
// Fonts and the scenes' atlases still go through the fetch handler, which keeps them the first time they are used.
export const ROUTES = [
  { condition: { urlPattern: { pathname: '/api/*' } }, source: 'network' },
  { condition: { urlPattern: { pathname: '/assets/*.js' } }, source: 'cache' },
  { condition: { urlPattern: { pathname: '/assets/*.css' } }, source: 'cache' },
]

// -> 'skip' (the browser's own way), 'navigate', 'immutable', 'index', 'fresh'.
export function routeOf(request, origin) {
  if (request.method !== 'GET') return 'skip'
  let url
  try {
    url = new URL(request.url)
  } catch {
    return 'skip'
  }
  if (url.origin !== origin) return 'skip'
  if (url.pathname.startsWith('/api/') || url.pathname === '/api') return 'skip'
  if (request.mode === 'navigate') return 'navigate'
  if (url.pathname.startsWith('/assets/')) return 'immutable'
  if (FRESH.has(url.pathname)) return 'fresh'
  if (INDEXES.has(url.pathname)) return 'index'
  return 'skip'
}

const TYPES = [
  [/\.m?js$/, /javascript/],
  [/\.css$/, /text\/css/],
  [/\.woff2$/, /font\/woff2|application\/(font-woff2|octet-stream)/],
  [/\.webp$/, /image\/webp/],
  [/\.png$/, /image\/png/],
  [/\.svg$/, /image\/svg\+xml/],
  [/\.json$/, /json/],
  [/\.html$|\/$/, /text\/html/],
]

// The content type a path must come with to be kept (null: none known, never kept).
export function expectedType(pathname) {
  for (const [name, type] of TYPES) if (name.test(pathname)) return type
  return null
}

// A response worth keeping for `pathname`: a 200 of this site, not redirected, of the type the name says.
export function keepable(pathname, response) {
  if (!response || response.status !== 200 || response.type !== 'basic' || response.redirected) return false
  const want = expectedType(pathname)
  const type = response.headers?.get?.('content-type') ?? ''
  return Boolean(want && want.test(type))
}

// The app's own index.html, not a login page served in its place: it carries the app's root and the opening paper.
export function isShell(html) {
  return typeof html === 'string' && html.includes('<div id="root">') && html.includes('id="akane-splash"')
}

// The cache names of one build: the app's files (shared across builds: a file keeps its name while its content
// stays) and the shell of this build.
export const ASSETS_CACHE = 'akane-assets-v1'
export const shellCache = (build) => `akane-shell-${build}`

// Old caches to drop once a build is active: every akane cache that is neither the assets nor this build's shell.
export function staleCaches(names, build) {
  return names.filter((n) => n.startsWith('akane-') && n !== ASSETS_CACHE && n !== shellCache(build))
}

// Entries of the assets cache no longer in the build (its every file, `all`): dropped once it is active.
export function staleAssets(urls, all) {
  const keep = new Set(all)
  return urls.filter((u) => {
    try {
      return !keep.has(new URL(u).pathname)
    } catch {
      return true
    }
  })
}

// Shown when there is no network and no stored shell yet (the very first opening offline).
export const OFFLINE_PAGE =
  '<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">' +
  '<title>Akane</title><style>body{margin:0;min-height:100vh;display:grid;place-items:center;background:#1d2a4a;color:#f3ead8;' +
  'font:16px/1.5 system-ui,sans-serif;text-align:center;padding:24px}button{font:inherit;padding:10px 18px;border-radius:10px;' +
  'border:2px solid #0f1830;background:#f3ead8;color:#0f1830}</style></head><body><main><p lang="ja" style="font-size:28px;margin:0">オフライン</p>' +
  '<h1 style="font-size:20px">Pas de connexion</h1><p>Akane revient dès que le réseau revient. / No connection: Akane comes back with the network.</p>' +
  '<button onclick="location.reload()">Réessayer</button></main></body></html>'
