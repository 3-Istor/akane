// Japanese audio (VOICEVOX:四国めたん), served as static files under /audio/.
// Words and examples are found by convention; story sentences come from /audio/stories.json,
// fetched once, the first time a story asks for it: {slug: [[segStart, segEnd, "NN"], ...]}.
// One shared <audio> element plays everything, so two sounds never overlap.

const BASE = '/audio'

export const wordUrl = (slug) => `${BASE}/words/${encodeURIComponent(slug)}.m4a`
export const exampleUrl = (slug) => `${BASE}/examples/${encodeURIComponent(slug)}.m4a`
export const sentenceUrl = (storySlug, name) => `${BASE}/stories/${encodeURIComponent(storySlug)}/${encodeURIComponent(name)}.m4a`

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

// ---------------------------------------------------------------- player

let element = null
let handlers = {}
let snapshot = { url: null, status: 'idle' } // idle | playing | paused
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
    missing.add(snapshot.url)
    const { onError } = handlers
    finish()
    onError?.()
  })
  return element
}

// Plays url from the start, stopping whatever was playing (its onEnd is not called).
// Call it from a user gesture (a tap, a key): browsers refuse audio before one.
export function play(url, { onEnd, onError } = {}) {
  const audio = player()
  handlers = { onEnd, onError }
  emit(url, 'playing')
  audio.src = url
  const started = audio.play()
  started?.catch?.((error) => {
    if (snapshot.url !== url || error?.name === 'AbortError') return // replaced by another play or a stop
    const { onError: failed } = handlers
    finish()
    failed?.(error)
  })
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
