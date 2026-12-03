// Small card helpers that Home needs too, kept apart from lib/review.js so Home does not carry the reading judge.

export function isReadingCard(card) {
  return card?.kind === 'reading'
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
