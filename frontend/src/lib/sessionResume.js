// The day's session, resumed where it was. POST /api/session/start is the source of truth: called again the same
// Paris day (the browser's back, a reload, the service worker's update, another device), it gives only what is left
// to answer (`due`, `new`), how many cards were answered today and are done (`done_today`), and the week once the day
// is recorded (`week`). This turns that answer into the screen's state.

// data: the answer of POST /api/session/start; kept: the week kept by `saveSessionDone` in this tab (an older backend
// gives no `week`).
export function resumeSession(data, kept = null) {
  const cards = [...(data?.due ?? []), ...(data?.new ?? [])]
  const before = Math.max(0, Number(data?.done_today) || 0)
  const completedToday = Boolean(data?.completed_today)
  if (cards.length > 0) return { cards, before, completedToday, phase: 'cards', week: null }
  const week = Array.isArray(data?.week?.days) ? data.week : kept
  // Finished today (here or on another device): its end screen, as it was left.
  if (week && (completedToday || kept)) return { cards, before, completedToday, phase: 'done', week }
  return { cards, before, completedToday, phase: 'end', week: null }
}

// Where the counter and Kon's path stand: the cards answered before this visit count as done.
export function progressOf(before, index, total) {
  return { position: before + index + 1, done: before + index, total: before + total }
}

// Cards answered today, in this visit or before it: the end says how many, Kon's notebook comes after them.
export const answeredToday = (before, total) => before + total
