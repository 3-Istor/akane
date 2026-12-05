import { sentenceRange } from './lire.js'

// Pure helpers for the story reader: word gestures, sentence controls, lookup dedupe, looked-up words.

export const IDLE = Object.freeze({ reading: -1, gloss: -1 })

// A segment reacts to gestures when it has a reading or a gloss.
export function isInteractive(segment) {
  return Boolean(segment && (segment.r || segment.g))
}

// A word tapped, clicked, or activated with Enter or Space, on segment `index`, whether the story is
// being heard or not. state: {reading, gloss} (indexes, -1 for none).
// A word with a gloss opens it at once (its reading shows above the word too); the same word again
// closes it. A word without gloss only shows its reading, and hides it on a second tap.
// Returns {state, opened}: opened is 'reading', 'meaning' or null, for the lookup log.
export function activateWord(state, index, segment) {
  const current = state ?? IDLE
  if (!isInteractive(segment)) return { state: current, opened: null }
  if (current.gloss === index) return { state: IDLE, opened: null }
  if (segment.g) return { state: { reading: segment.r ? index : -1, gloss: index }, opened: 'meaning' }
  if (current.reading === index) return { state: IDLE, opened: null }
  return { state: { reading: index, gloss: -1 }, opened: 'reading' }
}

// The click handler of the story's words, the same while the story is heard: a word never starts,
// stops or moves the audio (each sentence has its own play button for that), and its click never
// reaches the text around it. current() -> {reading, gloss} now; apply(result, {index, segment, anchor}).
export function wordClick({ current, apply }) {
  return (segment, event, index) => {
    event?.stopPropagation?.()
    const result = activateWord(current(), index, segment)
    apply(result, { index, segment, anchor: event?.currentTarget ?? null })
    return result
  }
}

// Where each sentence's small control goes: {segmentIndex: sentenceIndex}, after the sentence's
// last segment that is not a bare line break (and never past the text). sentences: [[start, end, name]].
export function sentencePlayButtons(sentences, segments) {
  const out = {}
  if (!Array.isArray(sentences) || !Array.isArray(segments) || segments.length === 0) return out
  sentences.forEach(([start, end], i) => {
    let at = Math.min(end, segments.length - 1)
    while (at > start && !String(segments[at]?.t ?? '').trim()) at -= 1
    if (at >= start && at >= 0) out[at] = i
  })
  return out
}

// The segment range [start, end] of the sentence that holds segment `index`, for the gloss to leave in
// sight: from the story's audio sentences when there are some, else cut at 。！？ and line breaks
// (lib/lire.js sentenceRange). null for an index outside the text.
export function glossSentence(index, sentences, segments) {
  const list = segments ?? []
  if (!Number.isInteger(index) || index < 0 || index >= list.length) return null
  if (Array.isArray(sentences)) {
    const found = sentences.find(([start, end]) => index >= start && index <= end)
    if (found) return [found[0], Math.min(found[1], list.length - 1)]
  }
  return sentenceRange(list, index)
}

// Tap outside any word: everything hides.
export function tapOutside() {
  return IDLE
}

// Once per segment and kind for one opening of a story. seen is a Set kept by the caller.
// Returns true the first time (and remembers it), false afterwards.
export function firstLookup(seen, kind, index) {
  const key = `${kind}:${index}`
  if (seen.has(key)) return false
  seen.add(key)
  return true
}

// Words looked up in the story, for the end-of-story list: only segments with a vocabulary slug `s`,
// once per slug, in text order. indexes: iterable of looked-up segment indexes.
export function lookedUpWords(segments, indexes, dictionary) {
  const list = segments ?? []
  const sorted = [...new Set(indexes ?? [])].filter((i) => Number.isInteger(i)).sort((a, b) => a - b)
  const seenSlugs = new Set()
  const words = []
  for (const i of sorted) {
    const segment = list[i]
    if (!segment?.s || seenSlugs.has(segment.s)) continue
    seenSlugs.add(segment.s)
    const entry = dictionary?.[segment.s]
    words.push(
      entry
        ? { slug: segment.s, jp: entry.jp, reading: entry.reading, gloss: entry.meaning_fr }
        : { slug: segment.s, jp: segment.t, reading: segment.r ?? '', gloss: segment.g ?? '' },
    )
  }
  return words
}

// Body of POST /api/lookups for a story segment.
export function lookupBody(kind, storySlug, index, segment) {
  const body = { kind, story_slug: storySlug, segment_index: index }
  if (segment?.s) body.item_slug = segment.s
  return body
}

// The keyboard path into a gloss that holds buttons ("Voir le kanji"): the gloss comes after the whole text in
// the page, so Tab would skip it. From its word, Tab goes to the gloss's first button ('first'); Shift+Tab on
// that first button goes back to the word ('anchor'); Tab on the last button goes on to the word after it
// ('after': focus the word, and let the browser's Tab move on from there). null: the browser's own Tab.
// `at`: 'anchor', the index of the focused gloss button, or null (focus elsewhere).
export function glossTab(at, count, shift) {
  if (!count || at == null) return null
  if (at === 'anchor') return shift ? null : 'first'
  if (shift && at === 0) return 'anchor'
  if (!shift && at === count - 1) return 'after'
  return null
}

// The reader's sentences: [{start, end, tr, whole, audio}] (whole: tr is the whole line's translation), from the story's own list (GET /api/stories/{slug}
// `sentences`, cut as the audio files, with their translation), each matched to its audio file (index in
// /audio/stories.json, -1 when it has none). Without the story's list, the audio's sentences, untranslated.
export function readerLines(storyLines, audioLines) {
  const audio = Array.isArray(audioLines) ? audioLines : []
  if (!Array.isArray(storyLines) || storyLines.length === 0) {
    return audio.map(([start, end], i) => ({ start, end, tr: null, whole: false, audio: i }))
  }
  const sameLength = storyLines.length === audio.length
  return storyLines.map((line, i) => {
    let found = audio.findIndex(([start, end]) => start === line.start && end === line.end)
    if (found < 0 && sameLength) found = i
    return { start: line.start, end: line.end, tr: line.tr ?? null, whole: Boolean(line.whole), audio: found }
  })
}

// The line whose audio is file `audioIndex`, or -1.
export function lineOfAudio(lines, audioIndex) {
  if (!Array.isArray(lines) || audioIndex < 0) return -1
  return lines.findIndex((line) => line.audio === audioIndex)
}

const KANJI = /[㐀-䶿一-鿿々]/

// A looked-up word can be "known by ear, the kanji to learn" only when it is written with kanji.
export const hasKanji = (text) => KANJI.test(String(text ?? ''))

// The end-of-story choice for each looked-up word: 'new' (a new word: its meaning card), 'kanji' (known by ear:
// its reading card only) or nothing (not added). choices: Map slug -> 'new' | 'kanji'.
// -> {wordSlugs, kanjiSlugs, picks: [{slug, jp, reading, gloss, kind}]}, in the list's order.
export function pickedWords(words, choices) {
  const picks = []
  for (const word of words ?? []) {
    let kind = choices?.get?.(word.slug)
    if (kind === 'kanji' && !hasKanji(word.jp)) kind = 'new'
    if (kind === 'new' || kind === 'kanji') picks.push({ ...word, kind })
  }
  return {
    wordSlugs: picks.filter((p) => p.kind === 'new').map((p) => p.slug),
    kanjiSlugs: picks.filter((p) => p.kind === 'kanji').map((p) => p.slug),
    picks,
  }
}

// One tap on a choice picks it; a tap on the one already picked takes it back (the word is not added).
export function toggleChoice(choices, slug, kind) {
  const next = new Map(choices)
  if (next.get(slug) === kind) next.delete(slug)
  else next.set(slug, kind)
  return next
}

// "Furigana" in a story, kept on the device (the reader's button and Réglages). v2: furigana everywhere is now off by
// default, so an earlier "on" is forgotten once.
const FURIGANA_KEY = 'akane.furigana.v2'

export function readFurigana(storage = globalThis.localStorage) {
  try {
    return storage?.getItem(FURIGANA_KEY) === '1'
  } catch {
    return false
  }
}

export function saveFurigana(on, storage = globalThis.localStorage) {
  try {
    storage?.setItem(FURIGANA_KEY, on ? '1' : '0')
  } catch {
    // Private mode: the choice lasts until the page is reloaded.
  }
}
