import { useSyncExternalStore } from 'react'

const ROUTES = [
  { name: 'home', pattern: /^\/$/ },
  { name: 'session', pattern: /^\/session$/ },
  { name: 'placement', pattern: /^\/placement$/ },
  { name: 'stories', pattern: /^\/stories$/ },
  { name: 'story', pattern: /^\/story\/([^/]+)$/, keys: ['slug'] },
  { name: 'progress', pattern: /^\/progress$/ },
  { name: 'pitfalls', pattern: /^\/pieges$/ },
  { name: 'profile', pattern: /^\/profil$/ },
  { name: 'labo', pattern: /^\/labo$/ },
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
  { name: 'twins', pattern: /^\/jumeaux$/ },
  { name: 'twin', pattern: /^\/jumeaux\/([^/]+)$/, keys: ['key'] },
  { name: 'scenes', pattern: /^\/scenes$/ },
  { name: 'scene', pattern: /^\/scenes\/([^/]+)$/, keys: ['slug'] },
  { name: 'bilan', pattern: /^\/bilan$/ },
  { name: 'bilanView', pattern: /^\/bilan\/(familles|mots|journal)$/, keys: ['view'] },
  { name: 'bilanWord', pattern: /^\/bilan\/mot\/([^/]+)$/, keys: ['slug'] },
  { name: 'monde', pattern: /^\/monde$/ },
]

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

// Pure: the route for a location hash such as '#/story/matin'.
export function parsePath(hash) {
  return matchRoute(normalise(hash))
}

function currentPath() {
  return normalise(window.location.hash)
}

function subscribe(callback) {
  window.addEventListener('hashchange', callback)
  return () => window.removeEventListener('hashchange', callback)
}

let lastPath = null
let lastRoute = null

function getSnapshot() {
  const path = currentPath()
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
