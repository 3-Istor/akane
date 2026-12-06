// Soft sound effects, made on the spot with the Web Audio API: no file, no outside service.
// A wooden "tok" on a tap, two rising marimba notes when right, one low muted note when wrong,
// a slightly different tok per FSRS button, a paper whisper when a card turns, a small wind chime
// at the end of the session and a hanko thump with a bell when a seal falls; on Home, the omikuji sticks shaken
// in their box, a wooden clack when an ema tag is opened, and a warm glow when the day's lantern lights.
//
// Soft but heard on a phone (peaks at about -10.5 dBFS, a gentle compressor keeps overlapping chimes under
// 0 dBFS), never over the Japanese audio (a sound asked while lib/audio.js
// plays is skipped, and one already sounding is hushed when the Japanese audio starts), and nothing
// at all when the learner switched sounds off (profile setting `sound_effects`, PATCH /api/me/settings,
// cached on the device for the first screen). The AudioContext is built on the first sound, which
// always comes from a tap or a key: iOS only lets audio start from a user gesture.
import { getSnapshot, subscribe as subscribeAudio } from './audio.js'

export const PEAK = 0.3 // about -10.5 dBFS (it was -18 dBFS: too quiet on a phone speaker)
const STORAGE_KEY = 'akane.sfx'

// FSRS rating (1..4) -> its sound.
export const RATE_SOUNDS = { 1: 'again', 2: 'hard', 3: 'good', 4: 'easy' }

// ---------------------------------------------------------------- the setting

function readStored() {
  try {
    return globalThis.localStorage?.getItem(STORAGE_KEY) !== '0'
  } catch {
    return true
  }
}

let enabled = readStored()
const listeners = new Set()

export const soundEnabled = () => enabled

export function setSoundEnabled(on) {
  const value = Boolean(on)
  try {
    globalThis.localStorage?.setItem(STORAGE_KEY, value ? '1' : '0')
  } catch {
    // Private mode: the choice lasts until the page is reloaded (the server keeps it too).
  }
  if (value === enabled) return
  enabled = value
  if (!value) hush()
  listeners.forEach((fn) => fn())
}

// GET /api/me and PATCH /api/me/settings answer with `sound_effects`: the server's word wins.
export function adoptServerSound(data) {
  if (data && typeof data === 'object' && typeof data.sound_effects === 'boolean') setSoundEnabled(data.sound_effects)
  return data
}

export function subscribeSound(fn) {
  listeners.add(fn)
  return () => listeners.delete(fn)
}

// ---------------------------------------------------------------- the context

let ctx = null
let master = null
let unsubscribeAudio = null

function context() {
  if (!ctx) {
    const Ctx = globalThis.AudioContext ?? globalThis.webkitAudioContext
    if (typeof Ctx !== 'function') return null
    ctx = new Ctx()
    master = ctx.createGain()
    master.gain.value = 1
    // A soft limiter: when several bells ring together, their sum stays well under 0 dBFS, without pumping.
    const limiter = ctx.createDynamicsCompressor?.()
    if (limiter) {
      limiter.threshold.value = -12
      limiter.knee.value = 10
      limiter.ratio.value = 4
      limiter.attack.value = 0.003
      limiter.release.value = 0.2
      master.connect(limiter)
      limiter.connect(ctx.destination)
    } else master.connect(ctx.destination)
    // The Japanese audio comes first: a sound still ringing when it starts is hushed at once.
    unsubscribeAudio = subscribeAudio(() => {
      if (getSnapshot().status === 'playing') hush()
    })
  }
  if (ctx.state !== 'running' && ctx.state !== 'closed') ctx.resume?.()?.catch?.(() => {})
  return ctx
}

let hushed = []
function hush() {
  for (const voice of hushed) {
    try {
      voice.stop()
    } catch {
      // already over
    }
  }
  hushed = []
}

// iOS (and Chrome's autoplay rule) only let Web Audio start inside a user gesture, and a sound may come
// after an answer was checked by the server, outside the tap. So the first tap, click or key of a visit
// wakes the one shared context and plays one silent sample in it (what iOS needs), and any later gesture
// wakes it again after iOS suspended or interrupted it (a call, the app in the background).
// Nothing happens while sounds are off: no context is made for a learner who never hears them.
const UNLOCK_EVENTS = ['pointerdown', 'touchend', 'keydown']
const unlockTargets = new WeakSet()

// Making the context costs 40 to 70 ms at CPU x4: on a tap of the tab bar (no sound follows it) it is made once the
// move has had its moment, where a context may start after any earlier gesture of the page (Chrome, Firefox: sticky
// activation). WebKit (Safari, every browser on iOS) lets audio start only inside the gesture itself: there it is made
// on the tap as before, or the sounds would wait for a second tap.
const LATER_MS = 700
let later = 0

export function startsOnlyInGesture(nav = globalThis.navigator) {
  const ua = String(nav?.userAgent ?? '')
  return /AppleWebKit/.test(ua) && !/Chrome\/|Chromium\/|Android/.test(ua)
}

export function unlockAudio(event) {
  if (!enabled) return false
  if (ctx && ctx.state === 'running') return true
  if (!ctx && event?.target?.closest?.('.tabbar') && !startsOnlyInGesture()) {
    if (!later) later = setTimeout(() => ((later = 0), unlockAudio()), LATER_MS)
    return false
  }
  try {
    const c = context()
    if (!c) return false
    const src = c.createBufferSource()
    src.buffer = c.createBuffer(1, 1, c.sampleRate || 22050)
    src.connect(c.destination)
    src.start(0)
    return true
  } catch {
    return false
  }
}

export function installUnlock(target = globalThis.document) {
  if (!target?.addEventListener || unlockTargets.has(target)) return
  unlockTargets.add(target)
  UNLOCK_EVENTS.forEach((type) => target.addEventListener(type, unlockAudio, { capture: true, passive: true }))
}

// For the tests: forget the context and read the stored setting again.
export function resetSfx() {
  clearTimeout(later)
  later = 0
  hush()
  unsubscribeAudio?.()
  unsubscribeAudio = null
  ctx = null
  master = null
  enabled = readStored()
}

// ---------------------------------------------------------------- the instruments

// An envelope: silent, up to `peak` in `attack` s, then down to silence in `decay` s.
function envelope(c, at, peak, attack, decay) {
  const g = c.createGain()
  g.gain.setValueAtTime(0.0001, at)
  g.gain.linearRampToValueAtTime(Math.min(peak, PEAK), at + attack)
  g.gain.exponentialRampToValueAtTime(0.0001, at + attack + decay)
  g.connect(master)
  return g
}

function tone(c, at, { freq, to, type = 'sine', peak, attack = 0.004, decay, filter }) {
  const osc = c.createOscillator()
  osc.type = type
  osc.frequency.setValueAtTime(freq, at)
  if (to) osc.frequency.exponentialRampToValueAtTime(to, at + attack + decay * 0.6)
  const g = envelope(c, at, peak, attack, decay)
  if (filter) {
    const f = c.createBiquadFilter()
    f.type = 'lowpass'
    f.frequency.setValueAtTime(filter, at)
    osc.connect(f)
    f.connect(g)
  } else osc.connect(g)
  osc.start(at)
  osc.stop(at + attack + decay + 0.02)
  hushed.push(osc)
}

// A whisper of noise through a band-pass filter: the wood of a tok, the paper of a card.
function noise(c, at, { freq, q = 1, peak, decay }) {
  const length = Math.max(1, Math.floor(c.sampleRate * (decay + 0.02)))
  const buffer = c.createBuffer(1, length, c.sampleRate)
  const data = buffer.getChannelData(0)
  for (let i = 0; i < length; i += 1) data[i] = Math.random() * 2 - 1
  const src = c.createBufferSource()
  src.buffer = buffer
  const f = c.createBiquadFilter()
  f.type = 'bandpass'
  f.frequency.setValueAtTime(freq, at)
  f.Q.setValueAtTime(q, at)
  src.connect(f)
  f.connect(envelope(c, at, peak, 0.002, decay))
  src.start(at)
  src.stop(at + decay + 0.02)
  hushed.push(src)
}

// A wooden tok: a short falling sine and a click of filtered noise.
function tok(c, at, freq, peak = PEAK * 0.6) {
  tone(c, at, { freq, to: freq * 0.72, peak, attack: 0.002, decay: 0.07 })
  noise(c, at, { freq: freq * 3, q: 4, peak: peak * 0.35, decay: 0.025 })
}

// A marimba-like note: the fundamental and its fourth harmonic, which dies faster.
function bar(c, at, freq, peak = PEAK * 0.7, decay = 0.17) {
  tone(c, at, { freq, peak, attack: 0.003, decay })
  tone(c, at, { freq: freq * 4, peak: peak * 0.18, attack: 0.002, decay: decay * 0.35 })
}

// A small bell: an inharmonic partial gives the chime its shimmer.
function bell(c, at, freq, peak, decay) {
  tone(c, at, { freq, peak, attack: 0.003, decay })
  tone(c, at, { freq: freq * 2.76, peak: peak * 0.25, attack: 0.002, decay: decay * 0.4 })
}

const RECIPES = {
  tap: (c, at) => tok(c, at, 520),
  // Two rising notes, a fourth apart (E5, A5): about 260 ms in all.
  ok: (c, at) => {
    bar(c, at, 659.25, PEAK * 0.6, 0.12)
    bar(c, at + 0.085, 880, PEAK * 0.7, 0.17)
  },
  // One low, muted note (G3 through a soft low-pass): a sigh, not a buzzer.
  ko: (c, at) => tone(c, at, { freq: 196, to: 185, type: 'triangle', peak: PEAK * 0.8, attack: 0.01, decay: 0.24, filter: 520 }),
  // The four FSRS buttons: the same tok, a little higher from "Again" to "Easy".
  again: (c, at) => tok(c, at, 330),
  hard: (c, at) => tok(c, at, 392),
  good: (c, at) => tok(c, at, 466),
  easy: (c, at) => tok(c, at, 554),
  // A card turns: paper, soft.
  flip: (c, at) => {
    noise(c, at, { freq: 2200, q: 0.7, peak: PEAK * 0.45, decay: 0.08 })
    noise(c, at + 0.03, { freq: 1300, q: 0.9, peak: PEAK * 0.25, decay: 0.06 })
  },
  // The session is over: a few chimes of a wind bell, pentatonic, unhurried.
  done: (c, at) => {
    const notes = [1318.5, 1568, 1760, 2093, 1568]
    notes.forEach((freq, i) => bell(c, at + i * 0.11 + (i % 2) * 0.03, freq, PEAK * (0.45 - i * 0.04), 0.9))
  },
  // A seal falls: a soft hanko thump, then one bell.
  seal: (c, at) => {
    tone(c, at, { freq: 150, to: 90, peak: PEAK * 0.8, attack: 0.003, decay: 0.12, filter: 400 })
    noise(c, at, { freq: 500, q: 1.2, peak: PEAK * 0.3, decay: 0.05 })
    bell(c, at + 0.16, 1760, PEAK * 0.4, 0.7)
  },
}

// Home and around it.
Object.assign(RECIPES, {
  // The omikuji: bamboo sticks shaken in their wooden box, then the paper slip unfolds.
  omikuji: (c, at) => {
    const knocks = [880, 1040, 760, 980, 820, 1120]
    knocks.forEach((freq, i) => tok(c, at + i * 0.065 + (i % 2) * 0.012, freq, PEAK * (0.42 + (i % 3) * 0.06)))
    noise(c, at + 0.48, { freq: 1800, q: 0.6, peak: PEAK * 0.4, decay: 0.12 })
    noise(c, at + 0.6, { freq: 2600, q: 0.7, peak: PEAK * 0.3, decay: 0.09 })
    bell(c, at + 0.72, 1568, PEAK * 0.35, 0.8)
  },
  // An ema tag of "Et maintenant ?": a small wooden plaque knocks against its neighbour.
  ema: (c, at) => {
    tok(c, at, 300, PEAK * 0.65)
    tok(c, at + 0.075, 410, PEAK * 0.45)
  },
  // The day's lantern lights: a short, warm glow (a low fifth, low-passed), nothing bright. It used to end
  // with a bell at 1568 Hz (and its partial near 4.3 kHz) ringing past 1.2 s: heard sharp on Home after a story.
  lantern: (c, at) => {
    tone(c, at, { freq: 392, type: 'triangle', peak: PEAK * 0.4, attack: 0.08, decay: 0.42, filter: 900 })
    tone(c, at + 0.03, { freq: 587.33, type: 'sine', peak: PEAK * 0.2, attack: 0.08, decay: 0.36 })
  },
  // Le calendrier d'Akane, the living session button: the shrine's suzu shaken (three small bells), the taiko struck.
  suzu: (c, at) => [0, 0.06, 0.13].forEach((d, i) => bell(c, at + d, 2093 + i * 140, PEAK * 0.3, 0.4)),
  taiko: (c, at) => {
    tone(c, at, { freq: 96, to: 62, peak: PEAK * 0.9, attack: 0.004, decay: 0.32, filter: 300 })
    noise(c, at, { freq: 180, q: 0.8, peak: PEAK * 0.35, decay: 0.06 })
  },
})

export const SOUNDS = Object.keys(RECIPES)

// Plays a sound by name. Returns true when it was played, false when skipped (switched off, no
// Web Audio, Japanese audio playing, unknown name, or the browser refused). Never throws.
// { gesture: false } for a sound that may come without a tap (a seal falling as a screen loads):
// it plays only once an earlier tap has woken the audio, so no browser warns about it.
export function sfx(name, { gesture = true } = {}) {
  if (!enabled) return false
  const recipe = RECIPES[name]
  if (!recipe) return false
  if (getSnapshot().status === 'playing') return false
  if (!gesture && !ctx) return false
  try {
    const c = context()
    if (!c) return false
    recipe(c, c.currentTime + 0.005)
    hushed = hushed.slice(-40)
    return true
  } catch {
    return false
  }
}

installUnlock()

// Right or wrong, for an exercise's answer.
export const sfxVerdict = (right) => sfx(right ? 'ok' : 'ko')
