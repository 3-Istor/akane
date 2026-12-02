// Pure helpers for the story reader: tap gestures, lookup dedupe, looked-up words.

export const IDLE = Object.freeze({ reading: -1, gloss: -1 })

// A segment reacts to gestures when it has a reading or a gloss.
export function isInteractive(segment) {
  return Boolean(segment && (segment.r || segment.g))
}

// Touch gesture on segment `index`. state: {reading, gloss} (indexes, -1 for none).
// First tap shows the reading, a second tap on the same word opens the gloss, a third closes the gloss.
// A word without reading opens its gloss at once; a word without gloss only shows its reading.
// Returns {state, opened}: opened is 'reading', 'meaning' or null, for the lookup log.
export function tapSegment(state, index, segment) {
  const current = state ?? IDLE
  if (!isInteractive(segment)) return { state: current, opened: null }
  if (current.gloss === index) return { state: { reading: segment.r ? index : -1, gloss: -1 }, opened: null }
  const readingShown = current.reading === index || !segment.r
  if (readingShown && segment.g) return { state: { reading: segment.r ? index : -1, gloss: index }, opened: 'meaning' }
  if (segment.r) return { state: { reading: index, gloss: -1 }, opened: current.reading === index ? null : 'reading' }
  return { state: current, opened: null }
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
