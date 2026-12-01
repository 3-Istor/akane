// The queue of seals waiting to be shown by <Unlocked />. Any screen hands a response's
// `unlocked` list to announceUnlocked(); the toast shows them one after the other.
let queue = []
const listeners = new Set()

// More than this many at once (a catch-up after a release): one summary instead of a parade.
export const SUMMARY_OVER = 2

function emit() {
  for (const fn of listeners) fn()
}

// Adds the achievements not already waiting (a catch-up and an action can report the same one).
// A list of more than SUMMARY_OVER new seals becomes one entry
// {key: 'summary:...', summary: true, count, seals: the first 3}.
export function announceUnlocked(list) {
  if (!Array.isArray(list) || list.length === 0) return
  const known = new Set()
  for (const a of queue) {
    if (a.summary) for (const s of a.all) known.add(s.key)
    else known.add(a.key)
  }
  const fresh = []
  for (const a of list) {
    if (!a?.key || known.has(a.key)) continue
    known.add(a.key)
    fresh.push(a)
  }
  if (fresh.length === 0) return
  if (fresh.length > SUMMARY_OVER) {
    const summary = {
      key: `summary:${fresh.map((a) => a.key).join(',')}`,
      summary: true,
      count: fresh.length,
      seals: fresh.slice(0, 3),
      all: fresh,
    }
    queue = [...queue, summary]
  } else {
    queue = [...queue, ...fresh]
  }
  emit()
}

export function dismissFirst() {
  if (queue.length === 0) return
  queue = queue.slice(1)
  emit()
}

export function subscribe(fn) {
  listeners.add(fn)
  return () => listeners.delete(fn)
}

export const pending = () => queue

export function clearUnlocked() {
  queue = []
  emit()
}
