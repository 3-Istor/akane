// Le cap JLPT: pure helpers for the JLPT screens (estimate display, question text, sessions).
// The math lives on the server (backend/app/services/jlpt_cat.py); this file only shows it.

export const PATH = ['N5', 'N4', 'N3', 'N2']
export const SECTIONS = ['vocab', 'grammar', 'reading']
export const ALL_SECTIONS = [...SECTIONS, 'listening']
// Kanji of each section's seal.
export const SECTION_SEAL = { vocab: '語', grammar: '文', reading: '読', listening: '聴' }

// Level cuts in logits, as the server's (CUTS in jlpt_cat.py); used only to place marks on the band.
const CUTS = { N5: -2.0, N4: -0.7, N3: 0.7, N2: 2.0 }
const LEVEL_GAP = 1.35 // mean distance between two neighbouring cuts
const Z90 = 1.645
// The band runs from 1 logit under N5 to 1 logit over N2.
const SCALE_MIN = CUTS.N5 - 1
const SCALE_MAX = CUTS.N2 + 1

// Logit -> 0..100 % along the band.
export function bandPercent(theta) {
  if (typeof theta !== 'number' || Number.isNaN(theta)) return null
  const x = (theta - SCALE_MIN) / (SCALE_MAX - SCALE_MIN)
  return Math.round(Math.min(1, Math.max(0, x)) * 1000) / 10
}

export const cutPercent = (level) => bandPercent(CUTS[level])

// Ends of the 90 % interval in logits: the server's posterior range (lo, hi) when the estimate has it,
// else theta +- 1.645 se (results stored before lo and hi existed).
function ends(estimate) {
  if (typeof estimate.lo === 'number' && typeof estimate.hi === 'number') return [estimate.lo, estimate.hi]
  const se = Math.max(0, Number(estimate.se) || 0)
  return [estimate.theta - Z90 * se, estimate.theta + Z90 * se]
}

// The 90 % interval of an estimate, as % of the band: {from, to, at}.
export function bandRange(estimate) {
  if (!estimate || typeof estimate.theta !== 'number') return null
  const [lo, hi] = ends(estimate)
  return { from: bandPercent(lo), to: bandPercent(hi), at: bandPercent(estimate.theta) }
}

// Half-width of the 90 % interval in levels, by halves, at least a half: 0.5, 1, 1.5...
// Takes an estimate ({theta, se, lo?, hi?}) or, as before, a standard error.
export function plusMinusLevels(estimateOrSe) {
  let half
  if (estimateOrSe && typeof estimateOrSe === 'object') {
    const [lo, hi] = ends(estimateOrSe)
    half = Math.max(0, hi - lo) / 2
  } else {
    half = Z90 * Math.max(0, Number(estimateOrSe) || 0)
  }
  return Math.max(0.5, Math.round((half / LEVEL_GAP) * 2) / 2)
}

// "N5 solide, N4 en cours": the measured levels worth naming, in order. A level "not yet" is named only
// when it is the first one not reached and nothing before it is "in progress".
export function statusParts(estimate) {
  const levels = estimate?.levels ?? {}
  const out = []
  for (const level of ['N5', 'N4', 'N3']) {
    const s = levels[level]?.status
    if (!s) continue
    if (s === 'not_yet') {
      if (!out.some((p) => p.status === 'in_progress')) out.push({ level, status: s })
      break
    }
    out.push({ level, status: s })
  }
  // Keep the last solid level only: "N4 solide, N3 en cours", not "N5 solide, N4 solide, ...".
  const lastSolid = out.map((p) => p.status).lastIndexOf('solid')
  return out.filter((p, i) => p.status !== 'solid' || i === lastSolid)
}

// The status of each step of the path N5 -> N2 for the seals: solid | in_progress | not_yet | unmeasured.
export function pathStatus(estimate) {
  const levels = estimate?.levels ?? {}
  return PATH.map((level) => ({ level, status: levels[level]?.status ?? 'unmeasured' }))
}

// The section to train: the one the server names, else vocabulary.
export const drillSection = (overview) => (SECTIONS.includes(overview?.weakest) ? overview.weakest : 'vocab')

// Is the retest suggested yet? nextTestAt: ISO string or null.
export function retestDue(nextTestAt, now = new Date()) {
  if (!nextTestAt) return true
  const t = new Date(nextTestAt)
  return Number.isNaN(t.getTime()) || t.getTime() <= now.getTime()
}

// A stem cut for display: [{text, kind: 'text' | 'target' | 'blank' | 'star' | 'gap'}].
export function stemParts(stem, target) {
  if (!stem) return []
  const out = []
  const re = /(＿★＿|＿＿|（　）)/g
  let last = 0
  const push = (text) => {
    if (!text) return
    if (target && text.includes(target)) {
      const i = text.indexOf(target)
      if (i > 0) out.push({ text: text.slice(0, i), kind: 'text' })
      out.push({ text: target, kind: 'target' })
      const rest = text.slice(i + target.length)
      if (rest) out.push({ text: rest, kind: 'text' })
    } else {
      out.push({ text, kind: 'text' })
    }
  }
  for (const m of stem.matchAll(re)) {
    push(stem.slice(last, m.index))
    out.push({ text: m[0], kind: m[0] === '＿★＿' ? 'star' : m[0] === '＿＿' ? 'blank' : 'gap' })
    last = m.index + m[0].length
  }
  push(stem.slice(last))
  return out
}

// Official sessions in France, as the research gives them (docs/research/2026-12-02-jlpt.md, 1.4).
// To be checked on jlpt.jp and inalco.fr: shown with that warning.
export const SESSIONS = [
  { id: 'dec2026', date: '2026-12-06', place: 'arcueil', closed: true }, // registration closed in October
  { id: 'jul2027', date: null, month: '2027-07', place: 'inalco' },
]
export const OFFICIAL_LINKS = {
  jlpt: 'https://www.jlpt.jp/e/',
  inalco: 'https://inalco.fr/en/registration-jlpt-japanese-language-proficiency-test',
}

// Sessions with `past` set from today's date, and `next` on the first one still open for registration.
export function sessionsFrom(now = new Date()) {
  const today = now.toISOString().slice(0, 10)
  const out = SESSIONS.map((s) => ({ ...s, past: s.date !== null && s.date < today, next: false }))
  const next = out.find((s) => !s.past && !s.closed)
  if (next) next.next = true
  return out
}

// 0.5 -> "½", 1 -> "1", 1.5 -> "1½".
export function formatHalves(n) {
  const whole = Math.floor(n)
  const half = n - whole >= 0.5
  return `${whole > 0 ? whole : ''}${half ? '½' : ''}` || '0'
}

// An ISO timestamp -> its day in Paris, "YYYY-MM-DD" (for formatDay).
export function parisDay(iso) {
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return null
  return new Intl.DateTimeFormat('sv-SE', { timeZone: 'Europe/Paris' }).format(d)
}

// ---------------------------------------------------------------- listening (drills only)
// The sections that can be drilled: listening too, never in the test (too few items for an estimate).
export const DRILL_SECTIONS = [...SECTIONS, 'listening']

// The audio of a listening item, made offline by tools/voice (akane_voice.py build --only jlpt). Played at x1:
// exam conditions, whatever the speed chosen for the stories.
export const listeningUrl = (id) => `/audio/jlpt/${encodeURIComponent(id)}.m4a`

// /audio/jlpt/index.json: the ids whose audio is there and said right (tools/voice/make_index.py). Until it is
// loaded, and when it cannot be, no listening item is offered: never a broken button. A failure is tried again.
let listeningPromise = null
export function loadListeningIndex(fetcher = globalThis.fetch) {
  if (!listeningPromise) {
    listeningPromise = Promise.resolve()
      .then(() => fetcher('/audio/jlpt/index.json'))
      .then((response) => {
        const type = response?.headers?.get?.('content-type') ?? ''
        if (!response?.ok || type.includes('text/html')) throw new Error('jlpt/index.json missing')
        return response.json()
      })
      .then((list) => (Array.isArray(list) ? list.filter((id) => typeof id === 'string' && /^[a-z0-9-]{1,40}$/.test(id)) : []))
      .catch(() => {
        listeningPromise = null
        return []
      })
  }
  return listeningPromise
}

export function resetListeningIndex() {
  listeningPromise = null
}

// The `audio` parameter of GET /api/jlpt/drill?section=listening: the ids the app may play, comma-separated.
export const audioParam = (ids) => (Array.isArray(ids) ? ids.join(',') : '')

// One listening question: the choices show once the audio was heard to the end at least once (or would not play,
// so the learner is never stuck), and stay. Replays are free. -> {heard, playing, failed}
export function listenStep(state, event) {
  const s = state ?? { heard: false, playing: false, failed: false }
  if (event === 'play') return { ...s, playing: true, failed: false }
  if (event === 'end') return { ...s, playing: false, heard: true }
  if (event === 'stop') return { ...s, playing: false }
  if (event === 'error') return { ...s, playing: false, failed: true, heard: true }
  return s
}

// One answer at a time: a double tap fires the handler twice before React has re-rendered the disabled button, so
// the `sending` state alone lets the second through. run(fn) runs fn only when no earlier run is still on its way
// (-> its promise), else returns null and does nothing. The server is idempotent too (one answer per item and test).
export function oneAtATime() {
  let busy = false
  return {
    run(fn) {
      if (busy) return null
      busy = true
      return Promise.resolve()
        .then(fn)
        .finally(() => {
          busy = false
        })
    },
    get busy() {
      return busy
    },
  }
}
