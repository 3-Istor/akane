import { useSyncExternalStore } from 'react'
import { flushSync } from 'react-dom'
import { canTransition, findByKey, installTapMemory, navType, onScreen, reducedMotion, takeTapped } from './lib/motion.js'
import { depthOf } from './lib/tabs.js'

const ROUTES = [
  { name: 'home', pattern: /^\/$/ },
  { name: 'session', pattern: /^\/session$/ },
  { name: 'placement', pattern: /^\/placement$/ },
  { name: 'stories', pattern: /^\/stories$/ },
  { name: 'story', pattern: /^\/story\/([^/]+)$/, keys: ['slug'] },
  { name: 'practice', pattern: /^\/pratiquer$/ },
  { name: 'mistakes', pattern: /^\/pratiquer\/erreurs$/ },
  { name: 'me', pattern: /^\/moi$/ },
  { name: 'settings', pattern: /^\/moi\/reglages$/ },
  { name: 'labo', pattern: /^\/moi\/experiences$/ },
  { name: 'admin', pattern: /^\/moi\/admin$/ },
  { name: 'pitfalls', pattern: /^\/pieges$/ },
  { name: 'profile', pattern: /^\/profil$/ },
  { name: 'dojo', pattern: /^\/dojo$/ },
  { name: 'jlpt', pattern: /^\/jlpt$/ },
  { name: 'jlptTest', pattern: /^\/jlpt\/test$/ },
  // Listening drills: a route of their own, so the background music pauses there (lib/music.js LISTENING_ROUTES).
  { name: 'jlptListening', pattern: /^\/jlpt\/drill\/listening$/ },
  { name: 'jlptDrill', pattern: /^\/jlpt\/drill\/(vocab|grammar|reading)$/, keys: ['section'] },
  { name: 'village', pattern: /^\/village$/ },
  { name: 'place', pattern: /^\/village\/place$/ },
  { name: 'ideas', pattern: /^\/village\/idees$/ },
  { name: 'villager', pattern: /^\/village\/(\d+)$/, keys: ['id'] },
  { name: 'kanjiList', pattern: /^\/kanji$/ },
  { name: 'kanji', pattern: /^\/kanji\/([^/]+)$/, keys: ['char'] },
  { name: 'vigil', pattern: /^\/veillee$/ },
  { name: 'survival', pattern: /^\/survie$/ },
  { name: 'writing', pattern: /^\/ecrire$/ },
  { name: 'writingDictation', pattern: /^\/ecrire\/dictee$/ },
  { name: 'writingSentence', pattern: /^\/ecrire\/phrase$/ },
  { name: 'writingPath', pattern: /^\/ecrire\/parcours$/ },
  { name: 'writingKanji', pattern: /^\/ecrire\/kanji$/ },
  { name: 'writingExpressions', pattern: /^\/ecrire\/expressions$/ },
  { name: 'twins', pattern: /^\/jumeaux$/ },
  { name: 'twin', pattern: /^\/jumeaux\/([^/]+)$/, keys: ['key'] },
  // L'atelier des composants: the path under Pratiquer, a lesson an activity (docs/superpowers/specs/2026-12-06-atelier-composants-design.md).
  { name: 'atelier', pattern: /^\/atelier$/ },
  { name: 'atelierLesson', pattern: /^\/atelier\/([^/]+)$/, keys: ['char'] },
  { name: 'scenes', pattern: /^\/scenes$/ },
  { name: 'scene', pattern: /^\/scenes\/([^/]+)$/, keys: ['slug'] },
  { name: 'bilan', pattern: /^\/bilan$/ },
  { name: 'bilanView', pattern: /^\/bilan\/(familles|mots|journal)$/, keys: ['view'] },
  { name: 'bilanWord', pattern: /^\/bilan\/mot\/([^/]+)$/, keys: ['slug'] },
  { name: 'monde', pattern: /^\/monde$/ },
  // Les épisodes: the list under Lire, the player an activity (docs/superpowers/specs/2026-12-06-episodes-design.md).
  { name: 'episodes', pattern: /^\/episodes$/ },
  { name: 'episode', pattern: /^\/episodes\/([^/]+)$/, keys: ['id'] },
  { name: 'quartiers', pattern: /^\/quartiers$/ },
  // Le carnet de Kon (under Moi) and its petit plus (an activity, without the bar).
  { name: 'carnet', pattern: /^\/carnet$/ },
  { name: 'konExtra', pattern: /^\/carnet\/plus$/ },
  // Les nouveautés, under Moi (docs/superpowers/specs/2026-12-06-nouveautes-design.md).
  { name: 'news', pattern: /^\/nouveautes$/ },
  // Débutants: le chemin des kana (an activity) and the table of the kana (under Pratiquer).
  { name: 'kana', pattern: /^\/kana$/ },
  { name: 'kanaTable', pattern: /^\/kana\/tableau$/ },
]

// Addresses of the five-tab app, kept working: each is replaced in place by its new home (no history entry).
export const REDIRECTS = {
  '/progress': '/moi',
  '/labo': '/moi/experiences',
}

// Every route's name, for tests (App.jsx maps each one but home to a screen in its own chunk).
export const ROUTE_NAMES = ROUTES.map((route) => route.name)

const notFound = () => ({ name: 'notFound', params: {} })

// '#/story/matin/?x=1' -> '/story/matin': no '#', no query, no trailing slash.
function normalise(hash) {
  let path = (hash ?? '').replace(/^#/, '')
  const q = path.indexOf('?')
  if (q !== -1) path = path.slice(0, q)
  if (!path.startsWith('/')) path = `/${path}`
  if (path.length > 1) path = path.replace(/\/+$/, '')
  return path === '' ? '/' : path
}

export function matchRoute(path) {
  for (const route of ROUTES) {
    const m = route.pattern.exec(path)
    if (m) {
      const params = {}
      try {
        ;(route.keys ?? []).forEach((key, i) => {
          params[key] = decodeURIComponent(m[i + 1])
        })
      } catch {
        return notFound()
      }
      return { name: route.name, params }
    }
  }
  return notFound()
}

const resolve = (path) => REDIRECTS[path] ?? path

// Pure: the route for a location hash such as '#/story/matin' (an old address gives its new home's route).
export function parsePath(hash) {
  return matchRoute(resolve(normalise(hash)))
}

// '#/progress?from=x' -> '#/moi?from=x'; null when the hash is already where it belongs.
export function redirectedHash(hash) {
  const path = normalise(hash)
  const target = REDIRECTS[path]
  if (!target) return null
  const raw = (hash ?? '').replace(/^#/, '')
  const q = raw.indexOf('?')
  return `#${target}${q === -1 ? '' : raw.slice(q)}`
}

function currentPath() {
  return resolve(normalise(window.location.hash))
}

function canonicalise() {
  const next = redirectedHash(window.location.hash)
  if (next) window.history.replaceState(window.history.state, '', next)
}

// ---------------------------------------------------------------- navigation, with its motion

// One hashchange listener for the app: it plays the move between the two screens as a View Transition
// (lib/motion.js, theme/motion.css) and keeps each screen's scroll. Without View Transitions the screen changes at
// once, as before.
const listeners = new Set()
let shownPath = null
let traversal = false
let lastEnter = null // {from, key}: the element that grew into a screen, to shrink back into on the way back
let preparer = null
const scrolls = new Map()
const PREPARE_MAX_MS = 400

// App.jsx registers how to fetch a route's chunk: a move waits for it at most 400 ms, never longer.
export function setRoutePreparer(fn) {
  preparer = fn
}

// The path the screens are drawn for: it follows the address only when the move is played, so a render that
// happens while a transition waits for its chunk never shows the next screen early.
let drawnPath = null
function notify() {
  drawnPath = shownPath
  listeners.forEach((l) => l())
}

function prepare(route) {
  if (!preparer) return Promise.resolve()
  return Promise.race([Promise.resolve(preparer(route)).catch(() => {}), new Promise((r) => window.setTimeout(r, PREPARE_MAX_MS))])
}

// Where a screen opens: back where it was left on the way back and on a tab, else at the top.
function scrollTarget(to, back) {
  const saved = scrolls.get(to)
  return back || depthOf(matchRoute(to).name) === 0 ? (saved ?? 0) : 0
}

function placeScroll(to, back) {
  window.scrollTo(0, scrollTarget(to, back))
}

// Whether the screen being drawn opens at its top. Opened lower (a tab or the way back to where it was scrolled), what
// lies below its fold may be what the eye sees, and the page must be tall enough for the scroll to land: AfterMove
// draws it at once.
let landing = 0
export const opensAtTop = () => landing === 0

function clearNames(els) {
  for (const el of els) if (el?.style) el.style.viewTransitionName = ''
}

// After a move, a screen reader lands on the new screen's heading, unless the screen already put the focus inside
// itself (an answer field, a dialog). The heading takes the focus without scrolling and without a ring.
export function focusScreen(doc = globalThis.document) {
  const main = doc?.querySelector?.('#root > main')
  if (!main) return
  const active = doc.activeElement
  if (active && active !== doc.body && main.contains(active)) return
  const target = main.querySelector('h1') ?? main
  if (!target.hasAttribute('tabindex')) target.setAttribute('tabindex', '-1')
  target.focus?.({ preventScroll: true })
}

// A measure in the page's performance timeline (the QoS tab test reads them); never in the way.
function measure(name, start, end) {
  try {
    performance.measure(name, { start, end })
  } catch {
    // an old browser: no measure
  }
}

// The move being played: an older one ending (skipped by a fast second tap) never clears the newer one's kind.
let navToken = 0
let moving = null // the View Transition being played, if any

// Runs `fn` once the move being played has ended (at once when none is): a screen's fresh data is drawn after the
// slide, never in the middle of it (a long frame mid-slide).
export const isNavigating = () => moving !== null

export function afterNavigation(fn) {
  if (!moving) return fn()
  moving.finished.catch(() => {}).finally(() => fn())
}

function onHashChange() {
  canonicalise()
  const to = currentPath()
  const from = shownPath
  const back = traversal
  traversal = false
  if (from === null || from === to) {
    shownPath = to
    notify() // the same screen (a query changed): it reads the hash again
    return
  }
  scrolls.set(from, window.scrollY)
  shownPath = to
  landing = scrollTarget(to, back)
  const fromName = matchRoute(from).name
  const toName = matchRoute(to).name
  const type = navType(fromName, toName, { traversal: back })
  // Under reduced motion nothing morphs: the screens only cross-fade (theme/motion.css).
  const still = reducedMotion()
  const taken = type === 'enter' ? takeTapped() : null
  const tapped = still ? null : taken
  if (type === 'enter') lastEnter = tapped ? { from, key: tapped.key } : null

  if (!canTransition() || document.visibilityState === 'hidden') {
    flushSync(notify) // drawn now, so the scroll and the focus apply to the new screen
    placeScroll(to, back)
    focusScreen()
    return
  }
  const named = []
  const html = document.documentElement
  const token = ++navToken
  html.dataset.nav = type
  // Entering: the tapped card grows into the new screen. Going back: the screen shrinks into the card it came from.
  if (tapped && onScreen(tapped.el)) {
    tapped.el.style.viewTransitionName = 'activity'
    named.push(tapped.el)
  }
  const returning = !still && type === 'back' && lastEnter && lastEnter.from === to ? lastEnter : null
  const oldMain = returning ? document.querySelector('#root > main') : null
  if (oldMain) {
    oldMain.style.viewTransitionName = 'activity'
    named.push(oldMain)
  }
  const t0 = performance.now()
  const update = async () => {
    await prepare(matchRoute(to))
    const t1 = performance.now()
    clearNames(named)
    flushSync(notify)
    placeScroll(to, back)
    measure('akane:nav-render', t1, performance.now()) // the new screen's render: the slide waits for it
    if (named.length && tapped) {
      const main = document.querySelector('#root > main')
      if (main) {
        main.style.viewTransitionName = 'activity'
        named.push(main)
      }
    }
    if (returning) {
      const card = findByKey(returning.key)
      if (card && onScreen(card)) {
        card.style.viewTransitionName = 'activity'
        named.push(card)
      }
      lastEnter = null
    }
  }
  let transition
  try {
    transition = document.startViewTransition(update)
  } catch {
    delete html.dataset.nav
    clearNames(named)
    flushSync(notify)
    focusScreen()
    return
  }
  moving = transition
  // The focus once the slide has started: focusing asks the browser for the new screen's style and layout at once,
  // which the frame of the snapshot computes anyway (docs/qualite-de-service.md, troisième passe).
  transition.ready
    .then(() => measure('akane:nav-ready', t0, performance.now()))
    .catch(() => {})
    .finally(() => {
      if (token === navToken) focusScreen()
    })
  transition.finished
    .catch(() => {})
    .finally(() => {
      if (moving === transition) moving = null
      clearNames(named)
      if (token === navToken) delete html.dataset.nav
    })
}

let installed = false
function install() {
  if (installed || typeof window === 'undefined') return
  installed = true
  canonicalise()
  shownPath = currentPath()
  drawnPath = shownPath
  installTapMemory()
  // The browser's back and forward (Navigation API, where there is one): the move plays the other way, and the
  // screen comes back where it was scrolled. Elsewhere every move counts as going forward.
  window.navigation?.addEventListener?.('navigate', (event) => {
    traversal = event.navigationType === 'traverse'
  })
  window.addEventListener('hashchange', onHashChange)
  if ('scrollRestoration' in window.history) window.history.scrollRestoration = 'manual'
}

function subscribe(callback) {
  install()
  listeners.add(callback)
  return () => listeners.delete(callback)
}

let lastPath = null
let lastRoute = null

function getSnapshot() {
  const path = drawnPath ?? currentPath()
  if (path !== lastPath) {
    lastPath = path
    lastRoute = matchRoute(path)
  }
  return lastRoute
}

export function useRoute() {
  return useSyncExternalStore(subscribe, getSnapshot, () => matchRoute('/'))
}

// go('/story/matin') navigates to #/story/matin
export function go(path) {
  window.location.hash = path.startsWith('/') ? path : `/${path}`
}
