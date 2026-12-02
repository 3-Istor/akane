// Pure helpers of "Lire mieux" (docs/superpowers/specs/2026-12-02-lire-mieux-design.md): furigana that
// fade, words guessed before reading, the quiz's result, and finding a story's sentences.

const ENDS = new Set(['。', '！', '？', '\n'])

// [first, last] segment indexes of the sentence holding segment i (a line break is a sentence of its own).
export function sentenceRange(segments, i) {
  const list = segments ?? []
  if (list.length === 0) return [0, -1]
  const at = Math.min(Math.max(0, i), list.length - 1)
  let start = at
  while (start > 0 && !ENDS.has(list[start - 1].t)) start -= 1
  let end = at
  while (end < list.length - 1 && !ENDS.has(list[end].t)) end += 1
  return [start, end]
}

export function rangeSet(range) {
  const out = new Set()
  if (!range) return out
  for (let i = range[0]; i <= range[1]; i += 1) out.add(i)
  return out
}

// fade: {slug: 'pale' | 'gone'} from the API -> Map(segment index -> level), for segments with a reading.
export function fadeByIndex(segments, fade) {
  const map = new Map()
  if (!segments || !fade) return map
  segments.forEach((segment, i) => {
    const level = segment?.s && segment.r ? fade[segment.s] : undefined
    if (level === 'pale' || level === 'gone') map.set(i, level)
  })
  return map
}

export const isGone = (map, index) => map?.get(index) === 'gone'

// How many words of the story lost or paled their furigana.
export function fadeSummary(fade) {
  const values = Object.values(fade ?? {})
  return { gone: values.filter((v) => v === 'gone').length, pale: values.filter((v) => v === 'pale').length }
}

// Segment indexes of the words guessed in the pre-test: they get a small mark in the text.
export function huntIndexes(segments, pretest) {
  const words = new Set((pretest ?? []).map((q) => q.word))
  const out = new Set()
  ;(segments ?? []).forEach((segment, i) => {
    if (segment?.s && words.has(segment.s)) out.add(i)
  })
  return out
}

// The questions answered wrong, with their right answer and where to read it.
export function missed(quiz, choices) {
  return (quiz ?? [])
    .map((q, index) => ({ q, index, chosen: choices?.[index] }))
    .filter(({ q, chosen }) => chosen !== q.answer)
    .map(({ q, index }) => ({ index, q: q.q, answer: q.choices[q.answer], seg: q.seg }))
}

// 'all' | 'one' | 'some': the warm sentence of the result, never a score as points.
export function quizVerdict(right, total) {
  if (right >= total) return 'all'
  if (right === total - 1) return 'one'
  return 'some'
}

// French typography: a no-break space before ? ! : ; » and after «, so a question mark never starts a line.
export function nbsp(text) {
  if (typeof text !== 'string') return text
  return text.replace(/ ([?!:;»])/g, ' $1').replace(/« /g, '« ')
}
