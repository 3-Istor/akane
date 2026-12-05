// "Mes erreurs" (Pratiquer › Mes erreurs): the learner's mistakes of every kind on one page, and one button that
// runs the practice each kind already has, one after the other: the words (traps and words that resist) come back as
// cards now, Kon's notebook, the twin groups due, the kanji missed in writing. What was launched today is kept on the
// device for the Paris day, so the button goes on with the next kind.
import { pitfallSlugs } from './pitfalls.js'
import { twinHref } from './twins.js'

// The dictation of the words that contain these kanji (as MissedKanji's button).
export const practiseHref = (chars) => `#/ecrire/dictee?kanji=${encodeURIComponent(chars.slice(0, 10).join(','))}`

export const STEPS = ['words', 'kon', 'twins', 'kanji']
const KEY = 'akane.mistakes.done'
const WEAK_TAGS = ['leech', 'confused']

// Words that resist (Mon bilan rows tagged leech or confused), each once.
export function weakWords(page) {
  return (page?.rows ?? []).filter((r) => r?.slug && (r.tags ?? []).some((tag) => WEAK_TAGS.includes(tag)))
}

// The slugs whose cards come back now: the traps first, then the words that resist; 20 at most (the server's limit).
export const MAX_WORDS = 20
export function wordSlugs(pitfalls, weak) {
  const out = pitfallSlugs(pitfalls)
  for (const r of weak ?? []) if (!out.includes(r.slug)) out.push(r.slug)
  return out.slice(0, MAX_WORDS)
}

export const dueTwins = (twins) => (twins?.groups ?? []).filter((g) => g?.due_now)

// Every kind with something to practise, in order: {id, count, href?, slugs?}.
export function mistakeSteps({ pitfalls = null, weak = [], kon = null, twins = null, misses = null } = {}) {
  const steps = []
  const slugs = wordSlugs(pitfalls, weak)
  if (slugs.length) steps.push({ id: 'words', count: slugs.length, slugs })
  if (kon) steps.push({ id: 'kon', count: 1 })
  const due = dueTwins(twins)
  if (due.length) steps.push({ id: 'twins', count: due.length, href: twinHref(due[0].key) })
  const kanji = (misses?.kanji ?? []).map((k) => k.char).filter(Boolean)
  if (kanji.length) steps.push({ id: 'kanji', count: kanji.length, href: practiseHref(kanji) })
  return steps
}

// The step the button launches: the first not done today, else null (all done).
export function nextStep(steps, done = []) {
  return steps.find((s) => !done.includes(s.id)) ?? null
}

export function readDone(day, storage = globalThis.sessionStorage) {
  try {
    const data = JSON.parse(storage?.getItem(KEY) ?? 'null')
    if (data?.day !== day || !Array.isArray(data.ids)) return []
    return data.ids.filter((id) => STEPS.includes(id))
  } catch {
    return []
  }
}

export function saveDone(day, ids, storage = globalThis.sessionStorage) {
  try {
    storage?.setItem(KEY, JSON.stringify({ day, ids: ids.filter((id) => STEPS.includes(id)) }))
  } catch {
    // Private mode: the run starts again from the first kind.
  }
}
