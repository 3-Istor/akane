// Les kanji: pure helpers for the kanji screen and its tracing pad, tested without a browser.
// Strokes are KanjiVG SVG paths in a 109 x 109 box; the matcher compares a drawn stroke with the
// expected one after resampling both along their length (direction, place, then shape).

export const BOX = 109
export const POINTS = 16
// Tolerances in box units (the box is 109 wide): generous, a finger on a phone is not a brush.
const PLACE_TOL = 20
const SHAPE_TOL = 12
const MIN_RATIO = 0.3

const isKanji = (ch) => /[一-鿿㐀-䶿]/.test(ch)

// The kanji of a text, each once, in order.
export function kanjiIn(text) {
  return [...new Set([...(text ?? '')].filter(isKanji))]
}

const TOKEN = /[A-Za-z]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?/g

function cubic(p0, p1, p2, p3, out, steps = 12) {
  for (let i = 1; i <= steps; i += 1) {
    const t = i / steps
    const u = 1 - t
    out.push([
      u * u * u * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t * t * t * p3[0],
      u * u * u * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t * t * t * p3[1],
    ])
  }
}

// A polyline along an SVG path: M, L, H, V, C, S, Z, absolute or relative (what KanjiVG writes).
export function pathPoints(d) {
  const tokens = String(d ?? '').match(TOKEN) ?? []
  const pts = []
  let i = 0
  let cmd = null
  let cur = [0, 0]
  let start = cur
  let ctrl = null
  const num = () => Number(tokens[i++])
  while (i < tokens.length) {
    if (/[A-Za-z]/.test(tokens[i])) {
      cmd = tokens[i++]
      if (cmd === 'Z' || cmd === 'z') {
        cur = start
        pts.push(cur)
        ctrl = null
        continue
      }
    }
    if (!cmd) throw new Error(`path without a command: ${d}`)
    const rel = cmd === cmd.toLowerCase()
    const [ox, oy] = rel ? cur : [0, 0]
    const c = cmd.toUpperCase()
    if (c === 'M') {
      cur = [ox + num(), oy + num()]
      start = cur
      pts.push(cur)
      cmd = rel ? 'l' : 'L'
      ctrl = null
    } else if (c === 'L') {
      cur = [ox + num(), oy + num()]
      pts.push(cur)
      ctrl = null
    } else if (c === 'H') {
      cur = [(rel ? cur[0] : 0) + num(), cur[1]]
      pts.push(cur)
      ctrl = null
    } else if (c === 'V') {
      cur = [cur[0], (rel ? cur[1] : 0) + num()]
      pts.push(cur)
      ctrl = null
    } else if (c === 'C' || c === 'S') {
      const p1 = c === 'C' ? [ox + num(), oy + num()] : ctrl ? [2 * cur[0] - ctrl[0], 2 * cur[1] - ctrl[1]] : cur
      const p2 = [ox + num(), oy + num()]
      const p3 = [ox + num(), oy + num()]
      cubic(cur, p1, p2, p3, pts)
      ctrl = p2
      cur = p3
    } else {
      throw new Error(`unsupported path command ${cmd}`)
    }
  }
  return pts
}

const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1])

export function pathLength(points) {
  let total = 0
  for (let k = 1; k < points.length; k += 1) total += dist(points[k - 1], points[k])
  return total
}

// n points evenly spaced along the polyline.
export function resample(points, n = POINTS) {
  if (!points.length) return []
  const total = pathLength(points)
  if (points.length === 1 || total === 0) return Array.from({ length: n }, () => [...points[0]])
  const out = []
  let k = 0
  let acc = 0
  for (let j = 0; j < n; j += 1) {
    const target = (total * j) / (n - 1)
    let seg = dist(points[k], points[k + 1])
    while (k < points.length - 2 && acc + seg < target) {
      acc += seg
      k += 1
      seg = dist(points[k], points[k + 1])
    }
    const t = seg === 0 ? 0 : Math.min(1, Math.max(0, (target - acc) / seg))
    const [a, b] = [points[k], points[k + 1]]
    out.push([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t])
  }
  out[n - 1] = [...points.at(-1)]
  return out
}

// {ok, reason}: reason 'short' (a tap, or much shorter than the stroke), 'direction' (drawn backwards),
// 'place' (starts or ends far from the stroke) or 'shape' (right ends, wrong path). Both in box units.
export function matchStroke(drawn, expected) {
  const wanted = pathLength(expected)
  const length = pathLength(drawn)
  if (drawn.length < 2 || length < Math.max(3, wanted * MIN_RATIO)) return { ok: false, reason: 'short' }
  const a = resample(drawn)
  const b = resample(expected)
  const startGap = dist(a[0], b[0])
  const endGap = dist(a.at(-1), b.at(-1))
  const reversed = dist(a[0], b.at(-1)) + dist(a.at(-1), b[0])
  if (reversed < startGap + endGap && dist(a[0], b.at(-1)) < PLACE_TOL && dist(a.at(-1), b[0]) < PLACE_TOL) {
    return { ok: false, reason: 'direction' }
  }
  if (startGap > PLACE_TOL || endGap > PLACE_TOL) return { ok: false, reason: 'place' }
  const mean = a.reduce((sum, p, k) => sum + dist(p, b[k]), 0) / a.length
  if (mean > SHAPE_TOL) return { ok: false, reason: 'shape' }
  return { ok: true, reason: null }
}

// A pointer position (clientX, clientY) in the 109 box of an element drawn at `rect`.
export function toBox(clientX, clientY, rect) {
  return [((clientX - rect.left) / rect.width) * BOX, ((clientY - rect.top) / rect.height) * BOX]
}

// The tracing pad's state: the stroke to trace, misses on it, whether the hint shows, hints given (for the
// measure only: there is no score), the last feedback, done.
export const TRACE_START = { index: 0, total: 0, misses: 0, hint: false, hints: 0, feedback: null, done: false }

export function traceReducer(state, action) {
  if (action.type === 'reset') return { ...TRACE_START, total: action.total }
  if (action.type !== 'stroke' || state.done) return state
  if (action.ok) {
    const index = state.index + 1
    return { ...state, index, misses: 0, hint: false, feedback: 'good', done: index >= state.total }
  }
  const misses = state.misses + 1
  const hint = misses >= 2
  return { ...state, misses, hint, hints: state.hints + (hint && !state.hint ? 1 : 0), feedback: action.reason }
}

// How a family reads: {same, near, other, total} from the server's counts.
export function familyCount({ same, near, total }) {
  return { same, near, other: total - same - near, total }
}

// Apple Pencil and other styluses: while a pen is on or near the pad (and for a moment after its last event),
// a touch is a palm resting on the glass, not a stroke. A pen that lands while a touch stroke is going on
// takes over: the palm landed first.
export const PALM_MS = 1000

// What to do with a pointerdown: 'start' a stroke, 'ignore' it, or 'replace' the stroke in progress.
// `drawing`: the stroke in progress ({id, type}) or null; `penAt`: time of the last pen event (or -Infinity).
export function pointerDown({ drawing, penAt }, { pointerType, button }, now) {
  if (pointerType === 'mouse' && button !== 0) return 'ignore'
  if (pointerType === 'pen') return drawing?.type === 'touch' ? 'replace' : drawing ? 'ignore' : 'start'
  if (drawing) return 'ignore'
  if (pointerType === 'touch' && now - penAt < PALM_MS) return 'ignore'
  return 'start'
}

const stripMarks = (s) => s.normalize('NFD').replace(/[゙゚]/g, '').normalize('NFC')

// The kun readings worth showing: KANJIDIC lists は.れ and は.れ- apart (the same, shown), and suffix forms
// with a dakuten (-ば.れ of 秋晴れ, -どき of 時) that only repeat another reading.
export function uniqueKun(kun) {
  const bare = (k) => k.replace(/^-|-$/g, '')
  const plainOf = new Set(kun.filter((k) => !k.startsWith('-')).map((k) => stripMarks(bare(k))))
  const kept = kun.filter((k) => !(k.startsWith('-') && plainOf.has(stripMarks(bare(k)))))
  return [...new Map(kept.map((k) => [bare(k), k])).values()]
}
