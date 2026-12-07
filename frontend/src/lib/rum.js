// Field measures (docs/qualite-de-service.md, « Mesures de terrain »): how fast Akane is on the learner's own device,
// sent as `perf` events with the usage events (lib/track.js), read by admins in Moi › Tableau de bord
// (GET /api/admin/perf). Its own small chunk, started once Home is drawn (App.jsx): nothing here is on the way of a
// first paint. Each value is in whole milliseconds, with the build it was measured on (`b`, the main chunk's hash).
//   inp         the slowest tap or key of a visit (Interaction to Next Paint), sent when the page is hidden
//   lcp         the largest paint of the page's load, sent once
//   nav         a move between screens until the new one is ready (the router's `akane:nav-ready` measure)
//   first_card  Home's tap to the session's first card (Session.jsx calls firstCard)
//   api         each API path as the browser saw it: the median of a visit, per path, sent when the page is hidden
import { setTiming } from '../api.js'
import { flush as flushTrack, track } from './track.js'

const MAX = 120_000
let build = null
let started = false
let slowest = 0
let lcp = 0
let lcpSent = false
const api = new Map() // path -> [ms]

const ms = (v) => Math.round(Math.max(0, Math.min(MAX, v)))

function send(m, v, extra) {
  if (!Number.isFinite(v)) return
  track('perf', { props: { m, v: ms(v), ...(build ? { b: build } : {}), ...extra } })
}

// /session/start, /kanji/{x}, /stories/{x}: the ids and words of a path never reach the measures.
export function pathOf(url) {
  const path = String(url).split('?')[0].replace(/^\/api/, '')
  const parts = path.split('/').map((s, i) => (i > 1 && (/\d/.test(s) || /[^\x00-\x7f]/.test(s) || s.length > 24) ? '{x}' : s))
  const short = parts.slice(0, 4).join('/')
  return short.length > 60 ? short.slice(0, 60) : short
}

export function median(values) {
  const s = [...values].sort((a, b) => a - b)
  return s.length ? s[Math.floor((s.length - 1) / 2)] : null
}

function flush() {
  if (slowest > 0) send('inp', slowest)
  slowest = 0
  if (lcp > 0 && !lcpSent) {
    send('lcp', lcp)
    lcpSent = true
  }
  for (const [p, values] of api) send('api', median(values), { p, n: values.length })
  api.clear()
  flushTrack() // the usage measures' own flush may have run first: these go now, not at the next visit
}

function observe(type, onEntry, options = {}) {
  try {
    const po = new PerformanceObserver((list) => list.getEntries().forEach(onEntry))
    po.observe({ type, buffered: true, ...options })
  } catch {
    // an older browser: that measure is simply not taken
  }
}

export function startRum({ entry } = {}) {
  if (started || typeof window === 'undefined') return
  started = true
  build = (entry && /-([\w-]{6,12})\.js$/.exec(entry)?.[1]) || null
  observe('event', (e) => {
    if (e.interactionId) slowest = Math.max(slowest, e.duration)
  }, { durationThreshold: 40 })
  observe('largest-contentful-paint', (e) => {
    lcp = e.startTime
  })
  observe('measure', (e) => {
    if (e.name === 'akane:nav-ready') send('nav', e.duration)
  })
  setTiming((path, duration) => {
    const p = pathOf(path)
    const list = api.get(p) ?? []
    if (list.length < 50) list.push(duration)
    api.set(p, list)
  })
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'hidden') flush()
  })
}

// The session's first card is on screen: `since` is the tap on Home's button when the session was started early.
export function firstCard(since) {
  if (Number.isFinite(since)) send('first_card', performance.now() - since)
}
