// Japanese audio (VOICEVOX:四国めたん), served as static files under /audio/.
// Words and examples are found by convention; story sentences come from /audio/stories.json,
// fetched once, the first time a story asks for it: {slug: [[segStart, segEnd, "NN"], ...]}.
// One shared <audio> element plays everything, so two sounds never overlap.

const BASE = '/audio'

export const wordUrl = (slug) => `${BASE}/words/${encodeURIComponent(slug)}.m4a`
export const exampleUrl = (slug) => `${BASE}/examples/${encodeURIComponent(slug)}.m4a`
export const sentenceUrl = (storySlug, name) => `${BASE}/stories/${encodeURIComponent(storySlug)}/${encodeURIComponent(name)}.m4a`

// ---------------------------------------------------------------- versions
// nginx keeps /audio/ files a week in the phone's cache, and a regenerated file (a misreading fixed) keeps its name.
// /audio/versions.json (tools/voice/make_index.py) gives each file a short hash of its content, nested by folder:
// {"words": {"ame": "1a2b3c4d"}, "stories": {"<slug>": {"01": ...}}, "slow": {...}, "jlpt": {...}, "dojo": {...}}.
// Every file is played as /audio/<path>.m4a?v=<hash>: a changed file is a new url, fetched at once; an unchanged one
// stays cached. Loaded once a visit, revalidated (no-cache, and the service worker asks the network first); until
// then, or for a file it does not list, the plain url. A load that fails (no network, a login in the way) is tried
// again later: by itself after 30 s, then 1, 2 and 4 min, and at a play once that wait is over; never more often.
let versions = null
let versionsPromise = null
let versionsFetcher = null // the fetcher of the last load, for the retries
let failures = 0 // loads failed in a row
let failedAt = 0
let retryTimer = null
const RETRY_MS = 30 * 1000
const RETRY_TIMERS = 4 // retries by timer after a failure; then only at a play, every 10 min at most
const RETRY_MAX_MS = 10 * 60 * 1000

// The wait after `n` failures in a row: 30 s, 1, 2, 4, 8 min, then 10 min.
export const retryGap = (n) => Math.min(RETRY_MS * 2 ** Math.max(0, n - 1), RETRY_MAX_MS)

export function loadAudioVersions(fetcher = globalThis.fetch) {
  if (versions) return Promise.resolve(versions)
  versionsFetcher = fetcher
  if (!versionsPromise) {
    versionsPromise = Promise.resolve()
      .then(() => fetcher(`${BASE}/versions.json`, { cache: 'no-cache' }))
      .then((response) => {
        const type = response?.headers?.get?.('content-type') ?? ''
        if (!response?.ok || type.includes('text/html')) throw new Error('versions.json missing')
        return response.json()
      })
      .then((data) => {
        versions = data && typeof data === 'object' && !Array.isArray(data) ? data : {}
        failures = 0
        clearTimeout(retryTimer)
        retryTimer = null
        return versions
      })
      .catch(() => {
        failures += 1
        failedAt = Date.now()
        if (failures <= RETRY_TIMERS && retryTimer === null && typeof setTimeout === 'function') {
          retryTimer = setTimeout(() => {
            retryTimer = null
            if (!versions) loadAudioVersions(versionsFetcher)
          }, retryGap(failures))
        }
        return null
      })
      .finally(() => {
        versionsPromise = null
      })
  }
  return versionsPromise
}

// At a play: the index is tried again when its last load failed and the wait after it is over (never hammered).
export function retryAudioVersions(now = Date.now()) {
  if (versions || versionsPromise || failures === 0 || !versionsFetcher) return
  if (now - failedAt < retryGap(failures)) return
  loadAudioVersions(versionsFetcher)
}

export function resetAudioVersions() {
  versions = null
  versionsPromise = null
  versionsFetcher = null
  failures = 0
  failedAt = 0
  clearTimeout(retryTimer)
  retryTimer = null
}

// '/audio/words/ame.m4a' -> '/audio/words/ame.m4a?v=1a2b3c4d' when versions.json knows the file; else the url as is.
export function versioned(url, index = versions) {
  if (!index || typeof url !== 'string' || !url.startsWith(`${BASE}/`) || !url.endsWith('.m4a') || url.includes('?')) return url
  let node = index
  try {
    for (const part of url.slice(BASE.length + 1, -'.m4a'.length).split('/')) {
      node = node?.[decodeURIComponent(part)]
    }
  } catch {
    return url // a malformed escape
  }
  return typeof node === 'string' && /^[0-9a-f]{4,16}$/.test(node) ? `${url}?v=${node}` : url
}

// Index of the sentence that covers segment `index`; a segment between two sentences (a line break)
// belongs to the next one. -1 past the last sentence or for a bad index.
export function sentenceForSegment(sentences, index) {
  if (!Array.isArray(sentences) || !Number.isInteger(index) || index < 0) return -1
  for (let i = 0; i < sentences.length; i += 1) {
    if (index <= sentences[i][1]) return i
  }
  return -1
}

// Segment indexes [start..end] (inclusive) of one sentence, as a Set.
export function sentenceSegments(sentence) {
  const out = new Set()
  if (!sentence) return out
  for (let i = sentence[0]; i <= sentence[1]; i += 1) out.add(i)
  return out
}

// Sentences of a story, or null when it has no audio. A failed fetch is tried again next time.
let indexPromise = null
export function storySentences(slug, fetcher = globalThis.fetch) {
  if (!indexPromise) {
    indexPromise = fetcher(`${BASE}/stories.json`)
      .then((response) => {
        if (!response.ok) throw new Error(`stories.json ${response.status}`)
        return response.json()
      })
      .catch((error) => {
        indexPromise = null
        throw error
      })
  }
  return indexPromise.then((index) => {
    const list = index?.[slug]
    return Array.isArray(list) && list.length > 0 ? list : null
  })
}

export function resetStoryIndex() {
  indexPromise = null
}

// Words that have their audio: /audio/words.json, a sorted list of slugs written by tools/voice/make_index.py.
// Until it is loaded, and when it cannot be, no word shows a "listen" button: never a broken button.
let wordIndex = null // Set of slugs, once loaded
let wordPromise = null
const wordListeners = new Set()

export function loadWordIndex(fetcher = globalThis.fetch) {
  if (wordIndex) return Promise.resolve(wordIndex)
  if (!wordPromise) {
    wordPromise = Promise.resolve()
      .then(() => fetcher(`${BASE}/words.json`))
      .then((response) => {
        const type = response?.headers?.get?.('content-type') ?? ''
        if (!response?.ok || type.includes('text/html')) throw new Error('words.json missing')
        return response.json()
      })
      .then((list) => {
        wordIndex = new Set(Array.isArray(list) ? list.filter((s) => typeof s === 'string') : [])
        wordListeners.forEach((listener) => listener())
        return wordIndex
      })
      .catch(() => null)
      .finally(() => {
        wordPromise = null
      })
  }
  return wordPromise
}

export const hasWordAudio = (slug) => Boolean(slug && wordIndex?.has(slug))
export const getWordIndex = () => wordIndex

export function subscribeWordIndex(listener) {
  wordListeners.add(listener)
  return () => wordListeners.delete(listener)
}

export function resetWordIndex() {
  wordIndex = null
  wordPromise = null
}

// Files known to be missing (404, or the SPA page answered instead): their buttons are hidden.
const missing = new Set()
export const isMissing = (url) => missing.has(url)

// A file is there when the server answers 2xx with something that is not the SPA's HTML page.
export function looksLikeAudio(response) {
  if (!response?.ok) return false
  const type = response.headers?.get?.('content-type') ?? ''
  return !type.includes('text/html')
}

// Asks once per url whether the file exists (HEAD, cached by the browser). Resolves true or false;
// a network failure counts as present, so the button stays and the tap reports it.
const probes = new Map()
export function probe(url, fetcher = globalThis.fetch) {
  if (missing.has(url)) return Promise.resolve(false)
  if (!probes.has(url)) {
    probes.set(
      url,
      fetcher(url, { method: 'HEAD' })
        .then((response) => {
          const ok = looksLikeAudio(response)
          if (!ok) missing.add(url)
          return ok
        })
        .catch(() => {
          probes.delete(url)
          return true
        }),
    )
  }
  return probes.get(url)
}

// ---------------------------------------------------------------- speed
// The learner's speed for the spoken audio (story sentences, words, examples), kept on the device. The ear dojo
// and the JLPT listening call play() without a rate: always x1. The pitch is preserved (the voice stays the same).

export const RATES = [0.75, 1, 1.25, 1.5]
const RATE_KEY = 'akane.audio.rate'
const rateListeners = new Set()

function storedRate() {
  try {
    const value = Number(window.localStorage.getItem(RATE_KEY))
    return RATES.includes(value) ? value : 1
  } catch {
    return 1
  }
}

let rate = typeof window === 'undefined' ? 1 : storedRate()

export const getRate = () => rate
export function subscribeRate(listener) {
  rateListeners.add(listener)
  return () => rateListeners.delete(listener)
}

export function setRate(value) {
  if (!RATES.includes(value)) return
  rate = value
  try {
    window.localStorage.setItem(RATE_KEY, String(value))
  } catch {
    // Private mode: the choice lasts until the page is reloaded.
  }
  // The sound being heard changes speed at once.
  if (element && current.spoken) applyRate(element, current.src === current.url ? value : snapRate(value / (slowIndex?.ratio || 1)))
  rateListeners.forEach((listener) => listener())
}

// Close to x1 is x1; never below x0.5 or above x2 (browsers mute outside about 0.25 to 4).
export function snapRate(value) {
  if (!Number.isFinite(value) || value <= 0) return 1
  const clamped = Math.min(2, Math.max(0.5, value))
  return Math.abs(clamped - 1) < 0.06 ? 1 : Math.round(clamped * 100) / 100
}

// The slow variant (tools/voice akane_voice.py build --slow): /audio/slow/index.json lists its files and the ratio of
// its speed to the normal files'. Said slower by the voice engine, it sounds natural, unlike stretching.
let slowIndex = null
let slowPromise = null

export function loadSlowIndex(fetcher = globalThis.fetch) {
  if (slowIndex) return Promise.resolve(slowIndex)
  if (!slowPromise) {
    slowPromise = Promise.resolve()
      .then(() => fetcher(`${BASE}/slow/index.json`))
      .then((response) => {
        const type = response?.headers?.get?.('content-type') ?? ''
        if (!response?.ok || type.includes('text/html')) throw new Error('slow/index.json missing')
        return response.json()
      })
      .then((data) => {
        const ratio = Number(data?.ratio)
        if (!(ratio > 0 && ratio < 1)) throw new Error('slow/index.json without ratio')
        const stories = {}
        for (const [slug, names] of Object.entries(data?.stories ?? {})) {
          if (Array.isArray(names)) stories[slug] = new Set(names)
        }
        slowIndex = { ratio, words: new Set(Array.isArray(data?.words) ? data.words : []), stories }
        return slowIndex
      })
      .catch(() => null)
  }
  return slowPromise
}

export function resetSlowIndex() {
  slowIndex = null
  slowPromise = null
  slowBroken.clear()
}

const slowBroken = new Set() // slow files that would not play: the normal file instead

const WORD_RE = /^\/audio\/words\/([^/]+)\.m4a$/
const SENTENCE_RE = /^\/audio\/stories\/([^/]+)\/([^/]+)\.m4a$/

// What to play for `url` at `wanted` speed: below x1, the slow file when there is one (at the rate that makes up
// the difference, x1 when close), else the normal file stretched. -> {src, rate}
export function spokenSource(url, wanted, slow = slowIndex) {
  if (wanted < 1 && slow?.ratio) {
    const word = WORD_RE.exec(url ?? '')
    const sentence = SENTENCE_RE.exec(url ?? '')
    let src = null
    if (word && slow.words.has(decodeURIComponent(word[1]))) src = `${BASE}/slow/words/${word[1]}.m4a`
    if (sentence && slow.stories[decodeURIComponent(sentence[1])]?.has(decodeURIComponent(sentence[2]))) {
      src = `${BASE}/slow/stories/${sentence[1]}/${sentence[2]}.m4a`
    }
    if (src && !slowBroken.has(src)) return { src, rate: snapRate(wanted / slow.ratio) }
  }
  return { src: url, rate: wanted }
}

function applyRate(audio, value) {
  audio.defaultPlaybackRate = value
  audio.playbackRate = value
  // Keep the voice's pitch and timbre (older Safari and Firefox spell it their way).
  audio.preservesPitch = true
  audio.webkitPreservesPitch = true
  audio.mozPreservesPitch = true
}

// ---------------------------------------------------------------- player

let element = null
let handlers = {}
let snapshot = { url: null, status: 'idle' } // idle | playing | paused
let current = { url: null, src: null, spoken: false } // the file really playing (the slow one, sometimes)
let plays = 0 // counts play() calls: a promise of an older one is ignored
const listeners = new Set()

function emit(url, status) {
  snapshot = { url, status }
  listeners.forEach((listener) => listener())
}

function finish() {
  handlers = {}
  emit(null, 'idle')
}

function player() {
  if (element) return element
  element = new Audio()
  element.preload = 'auto'
  element.addEventListener('ended', () => {
    const { onEnd } = handlers
    finish()
    onEnd?.()
  })
  element.addEventListener('error', () => {
    if (!snapshot.url) return
    if (fallBack()) return
    missing.add(snapshot.url)
    const { onError } = handlers
    finish()
    onError?.()
  })
  return element
}

// Plays url from the start, stopping whatever was playing (its onEnd is not called).
// Call it from a user gesture (a tap, a key): browsers refuse audio before one.
// rate: x1 unless given. spoken: the learner's speed applies (see playSpoken); `src` is then the file really played.
export function play(url, { onEnd, onError, rate: playRate = 1, src = url, spoken = false } = {}) {
  const audio = player()
  const token = ++plays
  handlers = { onEnd, onError }
  current = { url, src, spoken }
  emit(url, 'playing')
  retryAudioVersions() // this play takes the plain url; the next ones the versioned one
  audio.src = versioned(src)
  applyRate(audio, playRate)
  const started = audio.play()
  started?.catch?.((error) => {
    // Replaced by another play (the same url again too, as the fallback below) or a stop.
    if (token !== plays || snapshot.url !== url || error?.name === 'AbortError') return
    if (error?.name === 'NotSupportedError' && fallBack()) return
    const { onError: failed } = handlers
    finish()
    failed?.(error)
  })
}

// The slow file would not play (the promise or the error event, whichever comes first): the normal one, stretched,
// and that slow file is not tried again in this visit. Never a broken button. -> true when it took over.
function fallBack() {
  if (!(current.spoken && current.src !== current.url)) return false
  slowBroken.add(current.src)
  const { onEnd, onError } = handlers
  play(current.url, { onEnd, onError, rate, spoken: true })
  return true
}

// Spoken audio (story sentences, words, examples) at the learner's speed, from the slow variant when there is one.
export function playSpoken(url, options = {}) {
  const { src, rate: playRate } = spokenSource(url, rate)
  play(url, { ...options, src, rate: playRate, spoken: true })
}

// Plays urls one after the other (the example words of a kanji); a file that fails is skipped. Another sound
// started meanwhile ends the sequence, since a replaced sound's onEnd is never called.
export function playSequence(urls, { onDone, player = play } = {}) {
  const list = urls.filter(Boolean)
  const step = (i) => {
    if (i >= list.length) {
      onDone?.()
      return
    }
    const next = () => step(i + 1)
    player(list[i], { onEnd: next, onError: next })
  }
  step(0)
}

export function stop() {
  if (!element) return
  handlers = {}
  element.pause()
  if (snapshot.status !== 'idle') emit(null, 'idle')
}

export function pause() {
  if (!element || snapshot.status !== 'playing') return
  element.pause()
  emit(snapshot.url, 'paused')
}

export function resume() {
  if (!element || snapshot.status !== 'paused') return
  emit(snapshot.url, 'playing')
  element.play()?.catch?.(() => {})
}

export function subscribe(listener) {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

export const getSnapshot = () => snapshot

// "Écoute automatique": the word is heard as the card turns. On by default.
const AUTO_KEY = 'akane.audio.auto'

export function readAutoListen() {
  try {
    return window.localStorage.getItem(AUTO_KEY) !== '0'
  } catch {
    return true
  }
}

export function saveAutoListen(on) {
  try {
    window.localStorage.setItem(AUTO_KEY, on ? '1' : '0')
  } catch {
    // Private mode: the choice lasts until the page is reloaded.
  }
}
