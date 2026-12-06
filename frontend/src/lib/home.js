// Home in one request and at once (docs/superpowers/specs/2026-12-05-fluidite-design.md).
// GET /api/home brings everything Home shows. index.html sends it before the app's code arrives
// (window.__akaneHome); takeHome() picks that request up, or sends its own. The last answer is kept on the device
// (localStorage, per learner, with the Paris day it is for and a version), so Home is drawn from it at once and
// updated in place when the fresh answer comes. An answer of another day is never shown as today's: its
// day-dependent parts wait for the fresh one.
import { ApiError } from '../api.js'
import { getLanguage } from '../i18n/index.js'
import { parisDay } from './vigil.js'

export const HOME_VERSION = 2 // the `v` of GET /api/home this app reads (2: `calendar`)
export const CACHE_PREFIX = 'akane.home.'
export const LAST_KEY = 'akane.home.last'
// Set once a second learner opened Home on this device (a shared phone): the html knows nobody before the answer
// comes, so drawing the last learner's Home at once could show it to someone else. From then on Home waits for its
// own answer and nothing of a learner's Home is kept on the device.
export const SHARED_KEY = 'akane.home.shared'
export const LATER_KEY = 'akane.placementLater'
export const DOJO_KEY = 'akane.dojoAudio'
const RELOAD_KEY = 'akane.ssoReload'
const RELOAD_GAP_MS = 30_000
const EARLY_MAX_AGE_MS = 15_000

function storageOf(storage) {
  try {
    return storage === undefined ? globalThis.localStorage : storage
  } catch {
    return null
  }
}

function read(storage, key) {
  try {
    return storageOf(storage)?.getItem(key) ?? null
  } catch {
    return null
  }
}

function write(storage, key, value) {
  try {
    storageOf(storage)?.setItem(key, value)
  } catch {
    // Private mode or full: Home is simply drawn from the network next time.
  }
}

function remove(storage, key) {
  try {
    storageOf(storage)?.removeItem?.(key)
  } catch {
    // Nothing to do: at worst an old answer stays, never drawn (see readHomeCache).
  }
}

export const readLater = (storage) => read(storage, LATER_KEY) === '1'
export const saveLater = (storage) => write(storage, LATER_KEY, '1')
export const readDojoAudio = (storage) => read(storage, DOJO_KEY) === '1'
export const saveDojoAudio = (found, storage) => write(storage, DOJO_KEY, found ? '1' : '0')

// The query of GET /api/home, from what only the device knows. Kept identical to the inline script of index.html.
export function homeQuery(storage) {
  return `?placement_later=${readLater(storage)}&dojo_audio=${readDojoAudio(storage)}`
}

// A well-formed answer of the version this app reads.
export function isHome(data) {
  return Boolean(data && typeof data === 'object' && data.v === HOME_VERSION && data.me && typeof data.day === 'string')
}

// -> {data, sameDay} for the learner seen last on this device, or null (always on a shared device).
export function readHomeCache(today = parisDay(), storage) {
  if (read(storage, SHARED_KEY) === '1') return null
  const user = read(storage, LAST_KEY)
  if (!user) return null
  try {
    const data = JSON.parse(read(storage, CACHE_PREFIX + user) ?? 'null')
    if (!isHome(data) || String(data.user) !== user) return null
    return { data, sameDay: data.day === today }
  } catch {
    return null
  }
}

export function saveHomeCache(data, storage) {
  if (!isHome(data)) return
  const user = String(data.user)
  const last = read(storage, LAST_KEY)
  if (read(storage, SHARED_KEY) === '1' || (last && last !== user)) {
    // Another learner on this device: forget the Home kept for the previous one and keep none from now on.
    write(storage, SHARED_KEY, '1')
    if (last) remove(storage, CACHE_PREFIX + last)
    remove(storage, CACHE_PREFIX + user)
    remove(storage, LAST_KEY)
    return
  }
  write(storage, CACHE_PREFIX + user, JSON.stringify(data))
  write(storage, LAST_KEY, user)
}

// The company login (SSO) answers a request of an expired session with a redirect, a 401 or its HTML page: the
// page is reloaded once, which goes through the login and back. A second time within 30 s, the error is shown
// instead (the banner offers to reload), never a loop.
export function reloadForLogin(win = globalThis.window, now = Date.now()) {
  let last = 0
  try {
    last = Number(win.sessionStorage.getItem(RELOAD_KEY) ?? 0)
  } catch {
    last = 0
  }
  if (now - last < RELOAD_GAP_MS) return false
  try {
    win.sessionStorage.setItem(RELOAD_KEY, String(now))
  } catch {
    return false // without sessionStorage a reload could loop: show the banner instead
  }
  win.location.reload()
  return true
}

// A Response of GET /api/home -> its data, or an ApiError (401 for anything the login sent instead).
export async function readHomeResponse(res) {
  if (!res || res.type === 'opaqueredirect' || res.status === 401 || (res.status >= 300 && res.status < 400)) {
    throw new ApiError(401, 'session')
  }
  const type = res.headers?.get?.('content-type') ?? ''
  if (res.ok && !type.includes('json')) throw new ApiError(401, 'session') // the login page, served as 200
  const text = await res.text()
  let data = null
  try {
    data = text ? JSON.parse(text) : null
  } catch {
    throw new ApiError(res.ok ? 401 : res.status, 'session')
  }
  if (!res.ok) throw new ApiError(res.status, data?.detail ?? res.statusText)
  if (!isHome(data)) throw new ApiError(500, 'home')
  return data
}

function send(query) {
  return fetch(`/api/home${query}`, {
    credentials: 'same-origin',
    redirect: 'manual',
    headers: { Accept: 'application/json', 'Accept-Language': getLanguage() },
  })
}

// The request index.html sent, if it fits (same query and language, recent) and was not taken yet.
function takeEarly(query, win = globalThis.window) {
  const early = win?.__akaneHome
  if (!early) return null
  win.__akaneHome = null
  if (early.q !== query || early.lang !== getLanguage() || Date.now() - early.at > EARLY_MAX_AGE_MS) return null
  return early.p ?? null
}

// GET /api/home -> data. The first call of a visit takes the request index.html sent; an expired login reloads.
export async function takeHome({ storage, win = globalThis.window } = {}) {
  const query = homeQuery(storage)
  let res
  try {
    res = await (takeEarly(query, win) ?? send(query))
  } catch {
    throw new ApiError(0, 'offline')
  }
  try {
    return await readHomeResponse(res)
  } catch (error) {
    if (error?.status === 401 && reloadForLogin(win)) return new Promise(() => {}) // the page goes away
    throw error
  }
}
