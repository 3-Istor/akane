// L'atelier des composants (Labo switch `atelier`): kanji learned by their parts. The server builds the lessons and
// rounds (GET /api/atelier/today, /api/atelier/<component>) and judges every answer (POST /api/atelier/check and
// /api/atelier/rounds); this holds the small pure helpers of the screens.

export const INTERVALS = [1, 3, 7, 14, 30]
const DAY_MS = 86_400_000

export function isAtelierRound(r) {
  return Boolean(
    r &&
      r.component &&
      typeof r.component.char === 'string' &&
      (r.kind === 'lesson' || r.kind === 'review') &&
      typeof r.seed === 'string' &&
      Array.isArray(r.kanji) &&
      Array.isArray(r.questions) &&
      r.questions.length >= 1,
  )
}

export const atelierHref = (char, kind) =>
  `#/atelier/${encodeURIComponent(char)}${kind ? `?kind=${kind}` : ''}`

// The steps of a lesson (the component, its kanji, the practice) and of a review round (a reminder, the practice).
export const stepsOf = (kind) => (kind === 'lesson' ? ['intro', 'kanji', 'ask', 'result'] : ['intro', 'ask', 'result'])

export function nextStep(kind, step) {
  const steps = stepsOf(kind)
  return steps[Math.min(steps.indexOf(step) + 1, steps.length - 1)]
}

// "氵 eau + 毎 chaque": a kanji's parts with their keywords; the sound element marked by `soundMark`.
export function partsText(parts, soundMark = '') {
  return (parts ?? []).map((p) => `${p.char} ${p.keyword}${p.phonetic && soundMark ? ` ${soundMark}` : ''}`).join(' + ')
}

export const labelOf = (question, id) => question?.choices?.find((c) => c.id === id)?.label ?? ''

// Is stroke `i` one of the component's? `highlight` null: no stroke groups, the whole kanji stays in ink.
export const strokeIsFocus = (highlight, i) => Array.isArray(highlight) && highlight.includes(i)

// The body of POST /api/atelier/check and /api/atelier/rounds for a round.
export const checkBody = (round, question, choice) => ({
  component: round.component.char,
  seed: round.seed,
  kind: round.kind,
  id: question.id,
  choice,
})

export const roundBody = (round, source, answers) => ({
  component: round.component.char,
  seed: round.seed,
  kind: round.kind,
  source,
  answers: answers.map((a) => ({ id: a.id, choice: a.choice })),
})

// What the server would answer when the round cannot be saved (offline): the first time, 3 days or 1.
export function localResult(answers, step = null) {
  const correct = answers.filter((a) => a.ok).length
  const perfect = correct === answers.length
  const next = step === null ? (perfect ? 1 : 0) : perfect ? Math.min(step + 1, INTERVALS.length - 1) : 0
  return { correct, total: answers.length, step: next, interval_days: INTERVALS[next] }
}

export function dueLabel(row, now = new Date()) {
  if (!row.learned) return { key: 'atelier.row.new' }
  if (row.due_now || !row.due) return { key: 'atelier.row.dueNow' }
  const n = Math.max(1, Math.ceil((new Date(row.due).getTime() - now.getTime()) / DAY_MS))
  return { key: 'atelier.row.dueIn', n }
}
