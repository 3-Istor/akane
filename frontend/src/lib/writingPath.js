// Écrire, le parcours (docs/superpowers/specs/2026-12-06-ecrire-parcours-design.md): the day's writing slot, pure and
// tested without a browser. The server (GET /api/writing/today) gives the queue: the handwriting cards due, then a few
// new items of the path. The device keeps the time spent writing in the slot, whether it was begun and whether it was
// closed, per Paris day (`akane.writing.slot`); the server also keeps a slot closed today (`closed`, POST
// /api/writing/today/close), so neither a reload nor another device offers it again.

const KEY = 'akane.writing.slot'
export const MINUTES = [0, 5, 10, 15]
export const DEFAULT_MINUTES = 15
// An item whose card comes back within this many ms after its rating (Again or Hard while learning) is written once
// more at the end of the slot: "several rounds if needed", once at most.
export const REQUEUE_MS = 10 * 60 * 1000
// Rough time per item, to say "about N min" before starting (never a promise, never a score).
const ITEM_SECONDS = { kanji: { new: 70, other: 25 }, word: { new: 90, other: 35 }, expression: { new: 100, other: 45 }, sentence: { new: 120, other: 60 } }

export function parisDay(date = new Date()) {
  return new Intl.DateTimeFormat('en-CA', { timeZone: 'Europe/Paris', year: 'numeric', month: '2-digit', day: '2-digit' }).format(date)
}

// {day, ms, closed, started} of today, a fresh one for another day or nothing kept. `started`: "Écrire" was tapped in
// the session today (a reload goes on writing instead of offering again).
export function readSlot(day = parisDay(), storage = globalThis.localStorage) {
  try {
    const kept = JSON.parse(storage?.getItem(KEY) ?? 'null')
    if (kept && kept.day === day) {
      return { day, ms: Math.max(0, Number(kept.ms) || 0), closed: Boolean(kept.closed), started: Boolean(kept.started) }
    }
  } catch {
    // Private mode or a broken value: start afresh.
  }
  return { day, ms: 0, closed: false, started: false }
}

export function saveSlot(slot, storage = globalThis.localStorage) {
  try {
    const value = { day: slot.day, ms: Math.round(slot.ms), closed: Boolean(slot.closed), started: Boolean(slot.started) }
    storage?.setItem(KEY, JSON.stringify(value))
  } catch {
    // Private mode: the slot lasts as long as the page.
  }
}

const minutesOf = (data) => (MINUTES.includes(data?.minutes) ? data.minutes : DEFAULT_MINUTES)

// Does the session offer the slot? The switch on (the server answered), a budget, something to write, not closed
// today (here or on another device), and time left in today's budget.
export function slotOpen(data, kept = readSlot()) {
  const minutes = minutesOf(data)
  if (!data || !Array.isArray(data.items) || !data.items.length || minutes === 0 || data.closed) return false
  return !kept.closed && kept.ms < minutes * 60000
}

// Does the session show the slot in this phase? After the cards ('end'); once the day is recorded ('done', the day is
// recorded as the slot starts) only to go on with a slot begun today, never to offer it.
export const slotInPhase = (phase, kept = readSlot()) => phase === 'end' || (phase === 'done' && kept.started)

// Seconds this item may take, to say "about N min" before the slot.
export function itemSeconds(item) {
  const row = ITEM_SECONDS[item?.kind] ?? ITEM_SECONDS.word
  return item?.stage === 'new' ? row.new : row.other
}

// "About N min": the queue's estimate, never above what is left of the budget, at least 1.
export function estimateMinutes(items, leftMs = Infinity) {
  const s = (items ?? []).reduce((sum, item) => sum + itemSeconds(item), 0)
  return Math.max(1, Math.min(Math.round(s / 60), Math.ceil(leftMs / 60000)))
}

// What waits, for the offer: {due, kinds: {kanji, expression, sentence, word}} of the new items.
export function summary(items) {
  const kinds = {}
  let due = 0
  for (const item of items ?? []) {
    if (item.stage === 'new') kinds[item.kind] = (kinds[item.kind] ?? 0) + 1
    else due += 1
  }
  return { due, kinds }
}

// After a rating: the queue to write next. An item whose card comes back within REQUEUE_MS (still learning) goes once
// more to the end of the queue, as a learning item written from memory, unless it already came back.
export function afterRating(queue, index, result, now = Date.now()) {
  const item = queue[index]
  if (!item || item.again) return queue
  const due = Date.parse(result?.due ?? '')
  if (!Number.isFinite(due) || due - now > REQUEUE_MS) return queue
  const stage = result.stage === 'review' ? 'review' : 'learning'
  return [...queue, { ...item, stage, intervals: result.intervals ?? item.intervals, again: true }]
}

// Is the budget spent? Checked between items, never in the middle of one.
export const overBudget = (ms, minutes) => minutes > 0 && ms >= minutes * 60000

// Whole minutes written, for the clock line ("Écrire · 3 min sur 15").
export const minutesWritten = (ms) => Math.floor(Math.max(0, ms) / 60000)
