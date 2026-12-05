// Background music while studying: freely licensed tracks Brian adds himself under frontend/public/music/
// (README.md there), listed in /music/index.json. Off by default; the choices (on, track or shuffle, volume) stay on
// the device (akane.music). It starts only after a tap (iOS), fades in and out, chains or loops its tracks with a
// crossfade (no gap), pauses while the page is hidden, ducks smoothly under the Japanese audio of lib/audio.js
// (words, examples, story sentences) and goes silent on the screens where listening is the task.
// Its own AudioContext (Web Audio gains: iOS ignores <audio>.volume); lib/sfx.js keeps its own.
import { getSnapshot as audioSnapshot, subscribe as subscribeAudio } from './audio.js'

export const MANIFEST_URL = '/music/index.json'
export const BASE = '/music/'
const STORAGE_KEY = 'akane.music'

export const DUCK_LEVEL = 0.12 // under a Japanese word or sentence: still there, far behind
export const DUCK_DOWN_S = 0.25
export const DUCK_UP_S = 1.2
export const DUCK_HOLD_MS = 700 // a sentence follows another: the music stays down between them
export const FADE_IN_S = 2
export const FADE_OUT_S = 0.8
export const CROSSFADE_S = 3
export const DEFAULT_VOLUME = 0.4

// Screens where listening is the task: the music is silent (paused) there.
export const LISTENING_ROUTES = new Set(['dojo', 'jlptTest', 'jlptListening', 'writingDictation'])
export const isListeningRoute = (name) => LISTENING_ROUTES.has(name)

// ---------------------------------------------------------------- the manifest

const ID = /^[a-z0-9][a-z0-9-]{0,39}$/
const FILE = /^[A-Za-z0-9][A-Za-z0-9._-]{0,99}\.(mp3|m4a|aac|ogg|oga|opus|webm)$/
const TEXT_FIELDS = { title: 80, artist: 80, licence: 80, credit: 300 }

const text = (value, max) => typeof value === 'string' && value.trim().length > 0 && value.length <= max

// {tracks: [{id, title, artist, licence, source, file, credit, gain_db?}]} -> {tracks, errors}. A track with an error
// is left out (never a broken control), the others are kept. `url` is added to each kept track.
export function validateManifest(data) {
  const errors = []
  const tracks = []
  if (!data || typeof data !== 'object' || !Array.isArray(data.tracks)) {
    return { tracks, errors: ['the manifest must be an object with a "tracks" list'] }
  }
  const seen = new Set()
  data.tracks.forEach((track, i) => {
    const where = `tracks[${i}]`
    const problems = []
    if (!track || typeof track !== 'object') {
      errors.push(`${where}: not an object`)
      return
    }
    if (typeof track.id !== 'string' || !ID.test(track.id)) problems.push('id: lowercase letters, digits and dashes')
    else if (seen.has(track.id)) problems.push(`id "${track.id}" is used twice`)
    for (const [field, max] of Object.entries(TEXT_FIELDS)) {
      if (!text(track[field], max)) problems.push(`${field}: a text of 1 to ${max} characters`)
    }
    if (typeof track.source !== 'string' || !/^https:\/\/\S+$/.test(track.source)) problems.push('source: an https:// link')
    if (typeof track.file !== 'string' || !FILE.test(track.file)) problems.push('file: a file name beside index.json (.mp3, .m4a, .ogg, .opus, .webm)')
    if (track.gain_db !== undefined && !(typeof track.gain_db === 'number' && track.gain_db >= -20 && track.gain_db <= 6)) {
      problems.push('gain_db: a number from -20 to 6')
    }
    if (problems.length) {
      problems.forEach((p) => errors.push(`${where} ${p}`))
      return
    }
    seen.add(track.id)
    tracks.push({ ...track, url: `${BASE}${encodeURIComponent(track.file)}` })
  })
  return { tracks, errors }
}

// The tracks of /music/index.json, or [] when there is none (no manifest, the SPA page answered, a bad file).
export async function loadManifest(fetcher = globalThis.fetch) {
  try {
    const response = await fetcher(MANIFEST_URL, { cache: 'no-cache' })
    const type = response?.headers?.get?.('content-type') ?? ''
    if (!response?.ok || type.includes('text/html')) return []
    return validateManifest(await response.json()).tracks
  } catch {
    return []
  }
}

// dB -> linear gain.
export const dbToGain = (db) => (typeof db === 'number' ? 10 ** (db / 20) : 1)

// The next track: the chosen one again (it loops), or another one at random in shuffle.
export function nextTrack(tracks, choice, currentId = null, random = Math.random) {
  if (!tracks.length) return null
  if (choice && choice !== 'shuffle') {
    const chosen = tracks.find((t) => t.id === choice)
    if (chosen) return chosen
  }
  const others = tracks.length > 1 ? tracks.filter((t) => t.id !== currentId) : tracks
  return others[Math.floor(random() * others.length) % others.length]
}

// ---------------------------------------------------------------- the settings (on the device)

export const DEFAULTS = { on: false, track: 'shuffle', volume: DEFAULT_VOLUME }

export function readSettings(storage = globalThis.localStorage) {
  try {
    const raw = JSON.parse(storage?.getItem(STORAGE_KEY) ?? 'null')
    if (!raw || typeof raw !== 'object') return { ...DEFAULTS }
    return {
      on: raw.on === true,
      track: typeof raw.track === 'string' && raw.track ? raw.track : 'shuffle',
      volume: typeof raw.volume === 'number' && raw.volume >= 0 && raw.volume <= 1 ? raw.volume : DEFAULT_VOLUME,
    }
  } catch {
    return { ...DEFAULTS }
  }
}

export function saveSettings(settings, storage = globalThis.localStorage) {
  try {
    storage?.setItem(STORAGE_KEY, JSON.stringify({ on: settings.on, track: settings.track, volume: settings.volume }))
  } catch {
    // Private mode: the choice lasts until the page is reloaded.
  }
}

// ---------------------------------------------------------------- the player

let settings = readSettings()
let tracks = null // null until the manifest is read
let loading = null
let current = null // the track heard now
let status = 'off' // off | waiting (on, waiting for a tap) | playing | paused (hidden page, listening screen)
let listening = false
let hidden = false
let ducked = false
let restoreTimer = null
let ctx = null
let volumeNode = null
let duckNode = null
let decks = [] // [{el, gain}]
let active = 0 // index of the deck heard now
let crossfading = false
let gestureArmed = false
let unsubscribe = null
const listeners = new Set()
let state = null

function snapshot() {
  return {
    available: tracks === null ? null : tracks.length > 0,
    tracks: tracks ?? [],
    on: settings.on,
    choice: settings.track,
    volume: settings.volume,
    current,
    status,
    listening,
  }
}

function emit() {
  state = snapshot()
  listeners.forEach((fn) => fn())
}

export function subscribeMusic(fn) {
  listeners.add(fn)
  return () => listeners.delete(fn)
}

export function getMusicState() {
  if (!state) state = snapshot()
  return state
}

export function loadTracks(fetcher) {
  if (tracks !== null) return Promise.resolve(tracks)
  if (!loading) {
    loading = loadManifest(fetcher).then((list) => {
      tracks = list
      loading = null
      emit()
      return list
    })
  }
  return loading
}

function now() {
  return ctx ? ctx.currentTime : 0
}

// Moves a gain to `value` in `seconds`, from where it is now (never a jump).
function ramp(node, value, seconds) {
  if (!node) return
  const p = node.gain
  const t = now()
  if (typeof p.cancelScheduledValues === 'function') {
    p.cancelScheduledValues(t)
    p.setValueAtTime(p.value, t)
    p.linearRampToValueAtTime(value, t + Math.max(0.01, seconds))
  } else p.value = value
}

function makeDeck() {
  const el = new Audio()
  el.preload = 'auto'
  const deck = { el, gain: null, track: null }
  if (ctx) {
    deck.gain = ctx.createGain()
    deck.gain.gain.value = 0
    ctx.createMediaElementSource(el).connect(deck.gain)
    deck.gain.connect(volumeNode)
  }
  el.addEventListener('timeupdate', () => onTime(deck))
  el.addEventListener('ended', () => onEnded(deck))
  el.addEventListener('error', () => onError(deck))
  return deck
}

// The graph: deck gains -> volume -> duck -> speakers. Built inside a tap (iOS).
function ensureGraph() {
  if (decks.length) return true
  const Ctx = globalThis.AudioContext ?? globalThis.webkitAudioContext
  if (typeof Ctx === 'function') {
    try {
      ctx = new Ctx()
      volumeNode = ctx.createGain()
      volumeNode.gain.value = settings.volume
      duckNode = ctx.createGain()
      duckNode.gain.value = 0
      volumeNode.connect(duckNode)
      duckNode.connect(ctx.destination)
    } catch {
      ctx = null
    }
  }
  if (typeof globalThis.Audio !== 'function') return false
  decks = [makeDeck(), makeDeck()]
  unsubscribe = subscribeAudio(onJapaneseAudio)
  if (typeof document !== 'undefined') document.addEventListener('visibilitychange', onVisibility)
  return true
}

// Without Web Audio (old browsers, tests): the element's own volume, without fades.
function applyElementVolumes() {
  if (ctx) return
  const level = settings.volume * (ducked ? DUCK_LEVEL : 1) * (silenced() ? 0 : 1)
  decks.forEach((d, i) => {
    d.el.volume = Math.max(0, Math.min(1, i === active ? level * dbToGain(d.track?.gain_db) : 0))
  })
}

const silenced = () => listening || hidden
const duckTarget = () => (silenced() ? 0 : ducked ? DUCK_LEVEL : 1)

function startDeck(deck, track, fadeSeconds) {
  deck.track = track
  deck.unlocked = true
  deck.el.loop = false
  deck.el.src = track.url
  if (deck.gain) {
    deck.gain.gain.value = 0
    ramp(deck.gain, dbToGain(track.gain_db), fadeSeconds)
  }
  const started = deck.el.play()
  started?.catch?.(() => waitForTap())
}

function onTime(deck) {
  if (deck !== decks[active] || crossfading || status !== 'playing') return
  const { duration, currentTime } = deck.el
  if (!Number.isFinite(duration) || duration <= 0) return
  // A track too short to crossfade into itself loops on its own.
  if (duration < CROSSFADE_S * 3) {
    if (nextTrack(tracks, settings.track, current?.id)?.id === current?.id) deck.el.loop = true
    return
  }
  if (currentTime >= duration - CROSSFADE_S) crossfade()
}

function crossfade() {
  const next = nextTrack(tracks, settings.track, current?.id)
  if (!next) return
  crossfading = true
  const old = decks[active]
  active = 1 - active
  current = next
  startDeck(decks[active], next, CROSSFADE_S)
  if (old.gain) ramp(old.gain, 0, CROSSFADE_S)
  globalThis.setTimeout(() => {
    if (decks[active] !== old) old.el.pause()
    crossfading = false
  }, CROSSFADE_S * 1000 + 100)
  applyElementVolumes()
  emit()
}

function onEnded(deck) {
  if (deck !== decks[active] || status !== 'playing') return
  crossfade() // the crossfade did not happen (no timeupdate near the end): start the next one now
}

function onError(deck) {
  if (deck !== decks[active] || !tracks?.length) return
  // A missing file: drop it from this visit's list and go on with another one.
  tracks = tracks.filter((t) => t.id !== deck.track?.id)
  if (!tracks.length) {
    stopNow()
    emit()
    return
  }
  if (status === 'playing') crossfade()
}

function onJapaneseAudio() {
  const playing = audioSnapshot().status === 'playing'
  if (playing) {
    globalThis.clearTimeout(restoreTimer)
    restoreTimer = null
    if (!ducked) {
      ducked = true
      ramp(duckNode, duckTarget(), DUCK_DOWN_S)
      applyElementVolumes()
    }
  } else if (ducked && !restoreTimer) {
    restoreTimer = globalThis.setTimeout(() => {
      restoreTimer = null
      ducked = false
      ramp(duckNode, duckTarget(), DUCK_UP_S)
      applyElementVolumes()
    }, DUCK_HOLD_MS)
  }
}

function onVisibility() {
  hidden = document.visibilityState === 'hidden'
  if (hidden) pauseSoftly()
  else resumeSoftly()
}

// Fades out and pauses (hidden page, listening screen); the position is kept.
function pauseSoftly() {
  if (status !== 'playing') return
  status = 'paused'
  ramp(duckNode, 0, FADE_OUT_S)
  globalThis.setTimeout(() => {
    if (status === 'paused') decks.forEach((d) => d.el.pause())
  }, FADE_OUT_S * 1000)
  applyElementVolumes()
  emit()
}

function resumeSoftly() {
  if (status !== 'paused' || silenced() || !settings.on) return
  if (!decks.length) {
    status = 'off'
    start()
    return
  }
  status = 'playing'
  wake()
  const deck = decks[active]
  if (!deck.track && current) startDeck(deck, current, FADE_IN_S)
  else deck.el.play()?.catch?.(() => waitForTap())
  if (current) unlockDeck(decks[1 - active], current)
  ramp(duckNode, duckTarget(), FADE_IN_S)
  applyElementVolumes()
  emit()
}

// Wakes the Web Audio graph. Outside a tap (the page shown again, after a call or the lock screen) iOS can leave it
// suspended or interrupted: the elements would play into silence, so the next tap wakes it.
function wake() {
  if (!ctx) return
  const resumed = ctx.state === 'running' ? null : ctx.resume?.()
  Promise.resolve(resumed)
    .catch(() => {})
    .then(() => {
      if (ctx && typeof ctx.state === 'string' && ctx.state !== 'running' && status === 'playing') waitForTap()
    })
}

// Events that let a page start audio: on iOS a touch counts at its end (touchend, click), never at pointerdown.
const GESTURES = ['touchend', 'click', 'keydown']

// iOS refused to start: the next tap anywhere starts it.
function waitForTap() {
  if (gestureArmed || typeof document === 'undefined') return
  gestureArmed = true
  if (status === 'playing') {
    status = 'waiting'
    emit()
  }
  const go = () => {
    gestureArmed = false
    GESTURES.forEach((e) => document.removeEventListener(e, go, true))
    if (!settings.on) return
    if (status === 'waiting' || status === 'paused') {
      status = 'paused'
      if (!current) start()
      else resumeSoftly()
    }
  }
  GESTURES.forEach((e) => document.addEventListener(e, go, true))
}

// Starts the music: call it from a tap. Nothing happens without a track.
function start() {
  if (!tracks?.length || !ensureGraph()) return
  wake()
  if (silenced()) {
    status = 'paused'
    current = current ?? nextTrack(tracks, settings.track)
    emit()
    return
  }
  status = 'playing'
  current = nextTrack(tracks, settings.track, current?.id)
  decks.forEach((d) => d.el.pause())
  if (duckNode) duckNode.gain.value = duckTarget()
  ramp(duckNode, duckTarget(), 0.01)
  startDeck(decks[active], current, FADE_IN_S)
  unlockDeck(decks[1 - active], current)
  applyElementVolumes()
  emit()
}

// iOS lets an <audio> play later only if it was started once inside a tap: the second deck (the crossfade's) is
// started and paused at once, silent (its gain is 0).
function unlockDeck(deck, track) {
  if (deck.unlocked) return
  deck.unlocked = true
  deck.el.src = track.url
  if (!ctx) deck.el.volume = 0
  deck.el.play()?.then?.(() => {
    if (deck !== decks[active]) deck.el.pause()
  })?.catch?.(() => {
    deck.unlocked = false
  })
}

function stopNow() {
  status = 'off'
  decks.forEach((d) => d.el.pause())
}

function stopSoftly() {
  if (status === 'off') return
  status = 'off'
  ramp(duckNode, 0, FADE_OUT_S)
  globalThis.setTimeout(() => {
    if (status === 'off') decks.forEach((d) => d.el.pause())
  }, FADE_OUT_S * 1000)
  applyElementVolumes()
}

function update(patch) {
  settings = { ...settings, ...patch }
  saveSettings(settings)
}

// ---------------------------------------------------------------- what the screens call

// On or off, from a tap in the music sheet.
export function setMusicOn(on) {
  update({ on: Boolean(on) })
  if (on) start()
  else stopSoftly()
  emit()
}

// A track id or 'shuffle', from a tap: the music crossfades to it when it plays.
export function chooseTrack(choice) {
  update({ track: choice })
  if (status === 'playing' && choice !== 'shuffle' && current?.id !== choice) crossfade()
  emit()
}

export function setMusicVolume(volume) {
  const v = Math.max(0, Math.min(1, Number(volume) || 0))
  update({ volume: v })
  ramp(volumeNode, v, 0.15)
  applyElementVolumes()
  emit()
}

// App: the route changed. On a listening screen the music fades out and pauses; it comes back after.
export function setMusicRoute(name) {
  const was = listening
  listening = isListeningRoute(name)
  if (was === listening) return
  if (listening) pauseSoftly()
  else resumeSoftly()
  emit()
}

// App, at start: when the music was left on, the first tap of the visit starts it (never before a tap).
export function armMusic(fetcher) {
  if (!settings.on) return Promise.resolve()
  return loadTracks(fetcher).then((list) => {
    if (!list.length || !settings.on) return
    status = 'waiting'
    emit()
    waitForTap()
  })
}

// Tests: back to a fresh state.
export function _resetMusic(fresh = readSettings()) {
  globalThis.clearTimeout(restoreTimer)
  decks.forEach((d) => d.el.pause?.())
  unsubscribe?.()
  unsubscribe = null
  if (typeof document !== 'undefined') document.removeEventListener('visibilitychange', onVisibility)
  settings = fresh
  tracks = null
  loading = null
  current = null
  status = 'off'
  listening = false
  hidden = false
  ducked = false
  restoreTimer = null
  ctx = null
  volumeNode = null
  duckNode = null
  decks = []
  active = 0
  crossfading = false
  gestureArmed = false
  state = null
}

export const _internals = { get decks() { return decks }, get ducked() { return ducked }, get listening() { return listening } }
