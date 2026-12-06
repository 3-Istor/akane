// Débutants: the two-minute kana check of the placement, adaptive by rows (docs/superpowers/specs/2026-12-06-debutants-
// design.md). Pure: the screen keeps the state. In a row, two kana are asked; both right, a third: three right, the
// whole row is read. A miss among them: every other kana of the row is asked, each one counts for itself. Both first
// ones missed: the row is not read. Two such rows in a row, or MAX_QUESTIONS asked, and the check ends.
export const MAX_QUESTIONS = 40
const SAMPLE = 2

// A fixed order inside each row (a shuffle seeded by the row), so the same learner sees the same check.
function order(kana, seed) {
  const out = kana.map((k, i) => ({ k, w: Math.sin(seed * 997 + i * 31) }))
  return out.sort((a, b) => a.w - b.w).map((x) => x.k)
}

export function startCheck(rows) {
  return {
    rows: rows.map((row, i) => ({ id: row.id, kana: order(row.kana, i + 1) })),
    row: 0,
    asked: [], // [{k, ok}] of the current row
    read: [], // kana read, in the order found
    missedRows: 0,
    count: 0,
    done: rows.length === 0,
  }
}

export function currentQuestion(state) {
  if (state.done) return null
  const row = state.rows[state.row]
  return row?.kana[state.asked.length] ?? null
}

function nextRow(state, read, rowMissed) {
  const missedRows = rowMissed ? state.missedRows + 1 : 0
  const row = state.row + 1
  return {
    ...state,
    row,
    asked: [],
    read: [...state.read, ...read],
    missedRows,
    done: row >= state.rows.length || missedRows >= 2 || state.count >= MAX_QUESTIONS,
  }
}

export function answerCheck(state, ok) {
  const q = currentQuestion(state)
  if (!q) return state
  const asked = [...state.asked, { k: q.k, ok: Boolean(ok) }]
  const s = { ...state, asked, count: state.count + 1 }
  const row = s.rows[s.row]
  const right = asked.filter((a) => a.ok)
  const allRight = right.length === asked.length
  if (asked.length === SAMPLE && right.length === 0) return nextRow(s, [], true)
  if (asked.length === SAMPLE + 1 && allRight) return nextRow(s, row.kana.map((k) => k.k), false)
  if (asked.length === row.kana.length) return nextRow(s, right.map((a) => a.k), right.length === 0)
  if (s.count >= MAX_QUESTIONS) return { ...nextRow(s, right.map((a) => a.k), false), done: true }
  return s
}
