// The queue of seals waiting to be shown by <Unlocked />. Any screen hands a response's
// `unlocked` list to announceUnlocked(); the toast shows them one after the other.
let queue = []
const listeners = new Set()

function emit() {
  for (const fn of listeners) fn()
}

// Adds the achievements not already waiting (a catch-up and an action can report the same one).
export function announceUnlocked(list) {
  if (!Array.isArray(list) || list.length === 0) return
  const known = new Set(queue.map((a) => a.key))
  const fresh = []
  for (const a of list) {
    if (!a?.key || known.has(a.key)) continue
    known.add(a.key)
    fresh.push(a)
  }
  if (fresh.length === 0) return
  queue = [...queue, ...fresh]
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
