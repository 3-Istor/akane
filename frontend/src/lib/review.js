// Helpers of the review flow (session screen), kept pure for the tests.
import { t } from '../i18n/index.js'
import { normalizeKana, verdictFor } from './reading.js'

// Labels come from the dictionaries: ratingLabel(value).
export const RATINGS = [{ value: 1 }, { value: 2 }, { value: 3 }, { value: 4 }]

export const VERDICT_KEYS = ['correct', 'close', 'wrong']

export function verdictLabel(verdict) {
  return VERDICT_KEYS.includes(verdict) ? t(`verdict.${verdict}`) : ''
}

// Verdict of a typed reading -> the rating preselected after the flip (null: none).
export function preselectFor(verdict) {
  return { correct: 3, close: 2, wrong: 1 }[verdict] ?? null
}

// The hint codes the server may send (POST /reviews/check), each with its `hint.<code>` text.
export const HINT_CODES = ['romaji', 'long_vowel', 'small_tsu', 'dakuten', 'small_kana', 'final_n', 'one_kana']

// After a hint, even the right reading was not found alone: Hard (2) is preselected, never Good.
export function preselectAfterHint(verdict, usedHint) {
  const rating = preselectFor(verdict)
  return usedHint && rating === 3 ? 2 : rating
}

// Result of POST /reviews/check -> the hint code to show before a second try, or null (go on as usual):
// only with the hint flag on, on the first try, for a reading that is not right, with a known code.
export function hintFrom(flags, result, alreadyHinted) {
  if (!flags?.hint || alreadyHinted || !result || result.verdict === 'correct') return null
  return HINT_CODES.includes(result.hint) ? result.hint : null
}

// Test flags of the session from GET /api/me: both off unless the server sends them (an older
// backend, or no answer yet), so the card then works exactly as before.
export function sessionFlags(me) {
  const flags = me?.flags && typeof me.flags === 'object' ? me.flags : null
  return { golden: flags?.golden === true, hint: flags?.hint === true }
}

// Whether a typed reading goes to POST /reviews/check before the card turns: hint on, first try,
// and a reading that is not right (a right one turns at once, judged by the same rules as the server).
export function needsCheck(flags, alreadyHinted, verdict) {
  return Boolean(flags?.hint) && !alreadyHinted && verdict !== 'correct'
}

// The answer kept when the card is turned by a tap instead of a typed answer, or null (no answer):
// the reading being checked if a check is in flight, else the first try if a hint was shown. After a
// hint, first_typed is always set, so the server counts the hint that was shown.
export function answerOnReveal(reading, pending, hint) {
  const firstTyped = hint?.firstTyped
  if (pending?.typed) {
    return { typed: pending.typed, verdict: verdictFor(pending.typed, reading), confident: pending.confident, firstTyped }
  }
  if (firstTyped) return { typed: firstTyped, verdict: verdictFor(firstTyped, reading), firstTyped }
  return null
}

// A wrong reading typed while sure: the golden error, whose back is drawn in gold.
export function isGolden(answer) {
  return answer?.confident === true && answer.verdict === 'wrong'
}

// Answer of a reading card -> extra fields of POST /reviews: `confident` once the learner chose
// Sure or Guessing, `first_typed` (normalized like `typed`) when a hint led to a second try.
export function reviewExtras(answer) {
  const extras = {}
  if (typeof answer?.confident === 'boolean') extras.confident = answer.confident
  const first = typeof answer?.firstTyped === 'string' ? answer.firstTyped.trim() : ''
  if (first) extras.first_typed = (normalizeKana(first) || first).slice(0, 40)
  return extras
}

export function ratingLabel(value) {
  return RATINGS.some((r) => r.value === value) ? t(`rating.${value}`) : ''
}

export function isReadingCard(card) {
  return card?.kind === 'reading'
}

// A key pressed in a text field belongs to the field: no session shortcut fires.
export function isTextEntry(target) {
  if (!target || typeof target !== 'object') return false
  if (target.isContentEditable) return true
  const tag = String(target.tagName ?? '').toUpperCase()
  return tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT'
}

export const FINE_POINTER = '(hover: hover) and (pointer: fine)'

// Mouse and keyboard: the typing field is shown at once. Touch: "in your head", with a Type button.
export function prefersTyping(matchMedia = typeof window !== 'undefined' ? window.matchMedia : undefined) {
  try {
    return Boolean(matchMedia?.(FINE_POINTER).matches)
  } catch {
    return false
  }
}

// Session payload -> {reviews, readings, fresh}: meaning cards due, reading cards (due or new), new words.
export function sessionCounts(session) {
  const due = Array.isArray(session?.due) ? session.due : []
  const fresh = Array.isArray(session?.new) ? session.new : []
  const readings = [...due, ...fresh].filter(isReadingCard).length
  return {
    reviews: due.filter((c) => !isReadingCard(c)).length,
    readings,
    fresh: fresh.filter((c) => !isReadingCard(c)).length,
  }
}

// What the live region says when a card becomes solid.
export function solidAnnouncement(card) {
  const jp = card?.item?.jp ?? ''
  return t(isReadingCard(card) ? 'review.solidReading' : 'review.solidWord', { jp })
}

// Clamp a setting stepper value.
export function clampSetting(value, min, max) {
  const n = Math.round(Number(value))
  if (!Number.isFinite(n)) return min
  return Math.min(max, Math.max(min, n))
}
