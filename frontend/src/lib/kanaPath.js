// Le chemin des kana (débutants): the order of a day's kana on the screen, from GET /api/kana. Reviews first (sound,
// then writing), then each new row: taught, then each of its kana asked; then every new kana asked once more, mixed
// (two right answers make a kana read); then the first writings of kana read since yesterday. A miss comes back at the
// end, twice at most.
const MAX_BACK = 2

function shuffled(list, seed) {
  return list
    .map((x, i) => ({ x, w: Math.sin((seed + 1) * 7919 + i * 104729) }))
    .sort((a, b) => a.w - b.w)
    .map((e) => e.x)
}

const sound = (q, seed = 0) => ({ type: 'sound', q, options: seed ? shuffled(q.options, seed) : q.options, back: 0 })
const write = (q) => ({ type: 'write', q, back: 0 })

export function buildQueue(data) {
  const questions = data?.questions ?? []
  const lessons = data?.lessons ?? []
  const out = []
  for (const q of questions) if (!q.is_new) out.push(q.mode === 'write' ? write(q) : sound(q))
  const fresh = questions.filter((q) => q.is_new && q.mode === 'sound')
  for (const lesson of lessons) {
    const mine = fresh.filter((q) => q.lesson === lesson.id)
    if (!mine.length) continue
    out.push({ type: 'teach', lesson })
    for (const q of mine) out.push(sound(q))
  }
  shuffled(fresh, 3).forEach((q, i) => out.push(sound(q, i + 11)))
  for (const q of questions) if (q.is_new && q.mode === 'write') out.push(write(q))
  return out
}

// After a miss at `index`: the same question again at the end of the queue, options in another order.
export function requeue(queue, index) {
  const s = queue[index]
  if (!s || s.type === 'teach' || s.back >= MAX_BACK) return queue
  const again = s.type === 'sound' ? { ...s, options: shuffled(s.options, queue.length), back: s.back + 1 } : { ...s, back: s.back + 1 }
  return [...queue, again]
}
