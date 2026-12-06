// From one kanji of a word to the next (先生: 先 then 生), in the kanji sheet and on a kanji page reached from a word
// (#/kanji/<char>?mot=<word>). Pure: the component (components/kanji/KanjiNav.jsx) draws it.
import { useRef } from 'react'

// The kanji of a text, each once, in order (as kanjiIn of lib/kanji.js, which this small module does not pull in).
const kanjiIn = (text) => [...new Set([...(text ?? '')].filter((ch) => /[一-鿿㐀-䶿]/.test(ch)))]

// The word's kanji in order, each once; null when there is nothing to move between (one kanji, or `char` not in it).
export function wordKanji(word, char) {
  const chars = kanjiIn(word)
  if (chars.length < 2 || (char != null && !chars.includes(char))) return null
  return chars
}

// The kanji one step before (-1) or after (+1) `char`, or null at either end (no wrapping: the ends are told).
export function stepKanji(chars, char, dir) {
  const i = chars?.indexOf(char) ?? -1
  if (i < 0) return null
  return chars[i + dir] ?? null
}

// A horizontal swipe: -1 (finger to the left: the next kanji), 1 (to the right: the previous one) or 0. It must be
// long enough and clearly more horizontal than vertical, so scrolling the sheet never changes the kanji.
export const SWIPE_MIN = 48
export function swipeDirection(dx, dy) {
  if (Math.abs(dx) < SWIPE_MIN || Math.abs(dx) < 1.5 * Math.abs(dy)) return 0
  return dx < 0 ? -1 : 1
}

// Arrow keys move between the kanji, except where they already mean something (a field, a slider, a list of choices).
export function arrowStep(event) {
  if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return 0
  const target = event.target
  const tag = target?.tagName
  if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || target?.isContentEditable) return 0
  if (target?.closest?.('[role="slider"], [role="radiogroup"], [role="listbox"], [data-noswipe]')) return 0
  if (event.key === 'ArrowLeft') return -1
  if (event.key === 'ArrowRight') return 1
  return 0
}

// The word carried by a kanji page's address: #/kanji/生?mot=先生 -> '先生'.
export function wordFromHash(hash) {
  const query = String(hash ?? '').split('?')[1] ?? ''
  return new URLSearchParams(query).get('mot') || null
}

export const kanjiHref = (char, word) =>
  `#/kanji/${encodeURIComponent(char)}${word ? `?mot=${encodeURIComponent(word)}` : ''}`

// Where a finger draws (the tracing pad) a swipe is a stroke, never a move.
const NO_SWIPE = '.trace-pad, [data-noswipe]'

// Touch handlers for the element holding the kanji: a horizontal swipe to the left shows the next kanji, to the right
// the previous one. And the arrow keys (the same rule as the buttons).
export function useKanjiSteps(chars, current, onStep) {
  const start = useRef(null)
  const step = (dir) => {
    const to = stepKanji(chars, current, dir)
    if (to) onStep(to, dir)
  }
  if (!chars) return {}
  return {
    onTouchStart: (e) => {
      const touch = e.touches[0]
      start.current = e.touches.length === 1 && !e.target.closest?.(NO_SWIPE) ? { x: touch.clientX, y: touch.clientY } : null
    },
    onTouchEnd: (e) => {
      const from = start.current
      start.current = null
      const touch = e.changedTouches[0]
      if (!from || !touch) return
      const dir = swipeDirection(touch.clientX - from.x, touch.clientY - from.y)
      if (dir) step(-dir)
    },
    onKeyDown: (e) => {
      const dir = arrowStep(e)
      if (!dir) return
      e.preventDefault()
      step(dir)
    },
  }
}
