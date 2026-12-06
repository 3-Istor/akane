// Temps passé: the active time on each activity, measured here and sent in small batches to POST /api/time.
// A second counts only while the page is visible and the learner touched it in the last minute, or while the
// Japanese audio plays (a story heard with the hands free): an open tab left alone counts nothing.
// Sent every 30 s, when the activity changes (another screen) and when the page is hidden or closed (keepalive).
// The server clamps what it gets (app/services/time_spent.py). Never shown as a score: Mon bilan, and one quiet line
// at the end of the session and of a story.
import { postTime } from '../api.js'
import { getSnapshot as audioSnapshot } from './audio.js'

export const IDLE_MS = 60_000
export const TICK_MS = 1_000
export const FLUSH_EVERY = 30 // ticks
const MAX_STEP_MS = 2_000 // a late tick (a busy phone) never counts more than this

// The activity of each route, in one place. Anything else (Home, Progress, the village, the Labo, Mon bilan...) is "other".
export const ROUTE_ACTIVITY = {
  session: 'session',
  kana: 'session', // le chemin des kana is a beginner's day of session
  story: 'story',
  episode: 'story',
  writing: 'writing',
  writingDictation: 'writing',
  writingSentence: 'writing',
  writingPath: 'writing',
  writingKanji: 'writing',
  writingExpressions: 'writing',
  dojo: 'dojo',
  twins: 'twins',
  twin: 'twins',
  jlpt: 'jlpt',
  jlptTest: 'jlpt',
  jlptDrill: 'jlpt',
  jlptListening: 'jlpt',
  scenes: 'scenes',
  scene: 'scenes',
  kanjiList: 'kanji',
  kanji: 'kanji',
  atelier: 'kanji',
  atelierLesson: 'kanji',
  vigil: 'vigil',
  survival: 'survival',
}
export const ACTIVITIES = ['session', 'story', 'writing', 'dojo', 'twins', 'jlpt', 'scenes', 'kanji', 'vigil', 'survival', 'other']
export const activityFor = (routeName) => ROUTE_ACTIVITY[routeName] ?? 'other'

const PARIS_DAY = new Intl.DateTimeFormat('en-CA', { timeZone: 'Europe/Paris', year: 'numeric', month: '2-digit', day: '2-digit' })
// '2026-12-05': the day in Paris, as the server counts days.
export const parisDay = (date = new Date()) => PARIS_DAY.format(date)

let activity = 'other'
let lastTick = 0
let lastInteraction = 0
let ticks = 0
let timer = null
let send = (entries, options) => postTime(entries, options)
let clock = () => Date.now()
const pending = new Map() // 'day|activity' -> ms

const visible = () => typeof document === 'undefined' || document.visibilityState !== 'hidden'
const audioPlaying = () => audioSnapshot().status === 'playing'

export function isActive(at = clock()) {
  return visible() && (at - lastInteraction <= IDLE_MS || audioPlaying())
}

// Counts the time since the last tick for the current activity, when active.
export function tick(at = clock()) {
  const step = Math.max(0, Math.min(MAX_STEP_MS, at - lastTick))
  lastTick = at
  if (step > 0 && isActive(at)) {
    const key = `${parisDay(new Date(at))}|${activity}`
    pending.set(key, (pending.get(key) ?? 0) + step)
  }
}

// Whole seconds waiting to be sent, per activity, for today (the end-of-day line adds them to the server's).
export function pendingToday(at = clock()) {
  const day = parisDay(new Date(at))
  const out = {}
  for (const [key, ms] of pending) {
    const [d, a] = key.split('|')
    const s = Math.floor(ms / 1000)
    if (d === day && s > 0) out[a] = (out[a] ?? 0) + s
  }
  return out
}

// Sends the whole seconds counted (the rest waits for the next batch). A batch that could not get through is put back.
export function flushTime({ keepalive = false } = {}) {
  tick()
  const entries = []
  for (const [key, ms] of pending) {
    const seconds = Math.floor(ms / 1000)
    if (seconds < 1) continue
    const [day, act] = key.split('|')
    entries.push({ day, activity: act, seconds })
    pending.set(key, ms - seconds * 1000)
  }
  if (!entries.length) return Promise.resolve(null)
  return Promise.resolve()
    .then(() => send(entries, { keepalive }))
    .catch((error) => {
      // Offline, signed out or a server error: kept for the next batch. Refused (4xx): dropped, or it would come
      // back forever.
      const status = error?.status ?? 0
      if (status !== 0 && status !== 401 && status < 500) return null
      for (const e of entries) {
        const key = `${e.day}|${e.activity}`
        pending.set(key, (pending.get(key) ?? 0) + e.seconds * 1000)
      }
      return null
    })
}

// App: the screen changed. What was counted goes to the old activity, then it is sent.
export function setTimeRoute(routeName) {
  const next = activityFor(routeName)
  if (next === activity) return
  tick()
  activity = next
  flushTime()
}

function touched() {
  lastInteraction = clock()
}

function onVisibility() {
  if (document.visibilityState === 'hidden') {
    flushTime({ keepalive: true })
  } else {
    lastTick = clock()
    touched()
  }
}

const onPageHide = () => flushTime({ keepalive: true })
const INTERACTIONS = ['pointerdown', 'keydown', 'touchstart', 'wheel', 'scroll', 'input']

// App, once: starts measuring (opening the app counts as a touch).
export function startTimeMeter(routeName) {
  if (timer) return
  activity = activityFor(routeName)
  lastTick = clock()
  touched()
  timer = setInterval(() => {
    tick()
    ticks += 1
    if (ticks % FLUSH_EVERY === 0) flushTime()
  }, TICK_MS)
  if (typeof document !== 'undefined') {
    INTERACTIONS.forEach((e) => document.addEventListener(e, touched, { capture: true, passive: true }))
    document.addEventListener('visibilitychange', onVisibility)
  }
  if (typeof window !== 'undefined') window.addEventListener('pagehide', onPageHide)
}

// Tests: stops everything, and can swap the sender and the clock.
export function _resetTimeMeter({ sender, now } = {}) {
  if (timer) clearInterval(timer)
  timer = null
  ticks = 0
  pending.clear()
  activity = 'other'
  if (typeof document !== 'undefined') {
    INTERACTIONS.forEach((e) => document.removeEventListener(e, touched, { capture: true }))
    document.removeEventListener('visibilitychange', onVisibility)
  }
  if (typeof window !== 'undefined') window.removeEventListener('pagehide', onPageHide)
  send = sender ?? ((entries, options) => postTime(entries, options))
  clock = now ?? (() => Date.now())
  lastTick = clock()
  lastInteraction = clock()
}

// "Aujourd'hui : 24 min, dont séance 11, histoire 9": total minutes and the two biggest activities of at least a minute.
// null under a minute.
export function todayParts(activities) {
  const list = Object.entries(activities ?? {}).filter(([, s]) => s > 0)
  const total = list.reduce((sum, [, s]) => sum + s, 0)
  if (total < 60) return null
  const parts = list
    .map(([a, s]) => ({ activity: a, minutes: Math.round(s / 60) }))
    .filter((p) => p.minutes >= 1)
    .sort((x, y) => y.minutes - x.minutes || ACTIVITIES.indexOf(x.activity) - ACTIVITIES.indexOf(y.activity))
    .slice(0, 2)
  const minutes = Math.max(1, Math.round(total / 60))
  // One activity that is the whole day: named alone, without "dont".
  return { minutes, parts, alone: parts.length === 1 && parts[0].minutes === minutes }
}

// Server's seconds for today plus those still waiting here.
export function mergeSeconds(a = {}, b = {}) {
  const out = { ...a }
  for (const [k, v] of Object.entries(b)) out[k] = (out[k] ?? 0) + v
  return out
}
