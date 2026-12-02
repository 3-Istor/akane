// Helpers of the review flow (session screen), kept pure for the tests.

export const RATINGS = [
  { value: 1, label: 'À revoir' },
  { value: 2, label: 'Difficile' },
  { value: 3, label: 'Bien' },
  { value: 4, label: 'Facile' },
]

export const VERDICTS = {
  correct: 'Exact',
  close: 'Presque',
  wrong: 'Pas cette fois',
}

// Verdict of a typed reading -> the rating preselected after the flip (null: none).
export function preselectFor(verdict) {
  return { correct: 3, close: 2, wrong: 1 }[verdict] ?? null
}

export function ratingLabel(value) {
  return RATINGS.find((r) => r.value === value)?.label ?? ''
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

// Mouse and keyboard: the typing field is shown at once. Touch: "dans ma tête", with a Taper button.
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
  return isReadingCard(card) ? `La lecture de ${jp} est maintenant retenue.` : `${jp} est maintenant un mot retenu.`
}

// Clamp a setting stepper value.
export function clampSetting(value, min, max) {
  const n = Math.round(Number(value))
  if (!Number.isFinite(n)) return min
  return Math.min(max, Math.max(min, n))
}
