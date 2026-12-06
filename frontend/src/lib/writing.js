// Écrire pour de vrai: pure helpers of the writing pad, tested without a browser
// (docs/superpowers/specs/2026-12-03-ecrire-design.md). The recogniser itself is KanjiCanvas
// (src/vendor/kanjicanvas), loaded on demand by loadRecognizer.
import { toHiragana } from 'wanakana'
import { PALM_MS } from './kanji.js'

// A pause this long after the last stroke: the box is read and the next one becomes active.
export const AUTO_ADVANCE_MS = 1200
// How lenient the recogniser is, chosen in the game ("Je trace au : doigt / stylet / souris",
// docs/superpowers/specs/2026-12-03-ecrire-progressif-design.md): a square is right when the expected character is
// among the first N candidates. A stylus draws clean shapes; a mouse draws wobbly ones and gets the most room.
export const INPUTS = ['finger', 'stylus', 'mouse']
export const TOPS = {
  stylus: { kanji: 3, kana: 2 },
  finger: { kanji: 5, kana: 3 },
  mouse: { kanji: 10, kana: 5 },
}
// The finger's: the leniency before the choice existed.
export const TOP_KANJI = TOPS.finger.kanji
export const TOP_KANA = TOPS.finger.kana
const INPUT_KEY = 'akane.writing.input'

// Without a choice on this device: a finger on a touch screen, a mouse elsewhere.
export function defaultInput(media = globalThis.matchMedia) {
  try {
    return media?.('(pointer: coarse)')?.matches ? 'finger' : 'mouse'
  } catch {
    return 'finger'
  }
}

export function readInput(media) {
  try {
    const stored = globalThis.localStorage?.getItem(INPUT_KEY)
    if (INPUTS.includes(stored)) return stored
  } catch {
    // Private mode: no memory on this device.
  }
  return defaultInput(media)
}

export function saveInput(input) {
  if (!INPUTS.includes(input)) return
  try {
    globalThis.localStorage?.setItem(INPUT_KEY, input)
  } catch {
    // Private mode: the choice lasts until the page is reloaded.
  }
}
// The recogniser works in a 256 box; drawn points are spread evenly every RESAMPLE units of it.
export const RECOGNIZER_BOX = 256
const RESAMPLE = 4

export const isKana = (ch) => /^[ぁ-ゖァ-ヺー]$/.test(ch ?? '')
export const isKanji = (ch) => /^[一-鿿㐀-䶿々]$/.test(ch ?? '')
// What gets a box: kana (with ー) and kanji. Punctuation, quotes and spaces are printed.
export const isWritable = (ch) => isKana(ch) || isKanji(ch)

const SMALL = { ぁ: 'あ', ぃ: 'い', ぅ: 'う', ぇ: 'え', ぉ: 'お', っ: 'つ', ゃ: 'や', ゅ: 'ゆ', ょ: 'よ', ゎ: 'わ', ゕ: 'か', ゖ: 'け' }
for (const [small, large] of Object.entries({ ...SMALL })) {
  SMALL[String.fromCharCode(small.charCodeAt(0) + 0x60)] = String.fromCharCode(large.charCodeAt(0) + 0x60)
}
// Shapes the recogniser cannot tell apart (a kana and a kanji, a hiragana and a katakana): one counts for the other.
const LOOKALIKES = ['ー一', 'カ力', 'ロ口', 'エ工', 'ニ二', 'ハ八', 'タ夕', 'ト卜', 'へヘ', 'りリ', 'オ才', 'チ千']
const CANON = new Map()
for (const group of LOOKALIKES) for (const c of group) CANON.set(c, group[0])

// One character, folded: small kana as large, lookalikes as one.
export function fold(ch) {
  const large = SMALL[ch] ?? ch
  return CANON.get(large) ?? large
}

const variants = (ch) => {
  const f = fold(ch)
  const group = LOOKALIKES.find((g) => g.includes(f))
  return group ? [...group] : [f, ch]
}

// Can the recogniser read this character at all (it has a pattern for it, or for its folded form)?
export function recognisable(ch, known) {
  if (!known) return true
  return variants(ch).some((c) => known.has(c))
}

// {status: 'ok' | 'miss' | 'unknown' | 'empty', guess, sure?}: whether the expected character is among the first
// candidates for this input (TOPS), leniently. 'unknown': the recogniser has no pattern for it. `sure` (when right):
// it was the very first candidate ("reconnu à coup sûr"), else it was a near thing ("de justesse"). Never a score.
export function judge(expected, candidates, known = null, input = 'finger') {
  const list = (candidates ?? []).map((c) => (typeof c === 'string' ? c : c.char))
  if (!list.length) return { status: 'empty', guess: null }
  if (!recognisable(expected, known)) return { status: 'unknown', guess: list[0] }
  const tops = TOPS[input] ?? TOPS.finger
  const top = isKana(expected) ? tops.kana : tops.kanji
  const want = fold(expected)
  const rank = list.slice(0, top).findIndex((c) => fold(c) === want)
  return rank !== -1 ? { status: 'ok', guess: expected, sure: rank === 0 } : { status: 'miss', guess: list[0] }
}

const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1])

// Points spread evenly along a stroke, `step` apart (the first and the last kept).
export function spread(points, step = RESAMPLE) {
  if (points.length < 2) return points.map((p) => [...p])
  const out = [[...points[0]]]
  let carry = 0
  for (let k = 1; k < points.length; k += 1) {
    const [a, b] = [points[k - 1], points[k]]
    const seg = dist(a, b)
    let at = step - carry
    while (at <= seg) {
      const t = at / seg
      out.push([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t])
      at += step
    }
    carry = seg - (at - step)
  }
  const last = points.at(-1)
  if (dist(out.at(-1), last) > 0.01) out.push([...last])
  return out
}

// Strokes drawn in a box of `size` pixels -> strokes for the recogniser (its 256 box, evenly spread points,
// so a slow stroke weighs no more than a quick one).
export function forRecognizer(strokes, size) {
  const k = RECOGNIZER_BOX / (size || RECOGNIZER_BOX)
  return strokes
    .filter((s) => s.length > 0)
    .map((s) => spread(s.map(([x, y]) => [x * k, y * k])))
}

// Should a touch that moves on the pad (outside a square) be kept from scrolling the page? While a stroke is
// drawn, and for as long as a touch would be taken for a palm after the pen (PALM_MS, as the tracing pad).
export function holdScroll({ drawing, penAt }, now) {
  return Boolean(drawing) || now - (penAt ?? -Infinity) < PALM_MS
}

// The shared sound (lib/sfx.js) for a square's verdict: 'ok', 'ko', or none (unreadable, empty).
export const verdictSound = (status) => (status === 'ok' ? 'ok' : status === 'miss' ? 'ko' : null)

// ---------------------------------------------------------------- targets

// A token of a target: {t, r?, accept_kana} (a story segment or a word). Its two written forms.
export function formsOf(token) {
  const kanji = [...(token.t ?? '')].some(isKanji)
  return { kanji: token.t, kana: kanji && token.r ? token.r : token.t, both: kanji && Boolean(token.r) }
}

// Which form each token starts in: kana for a word whose kanji are not known yet when writing from memory
// (dictation, from French), the text as printed when copying.
export function defaultForms(tokens, mode) {
  return tokens.map((tok) => (mode !== 'copy' && tok.accept_kana && formsOf(tok).both ? 'kana' : 'kanji'))
}

// The boxes of a target: [{char, token, write}] in order; punctuation and spaces are printed, never written.
export function boxesFor(tokens, forms) {
  const out = []
  tokens.forEach((tok, i) => {
    const f = formsOf(tok)
    const text = forms?.[i] === 'kana' ? f.kana : f.kanji
    for (const char of text) {
      if (char === '\n') continue
      out.push({ char, token: i, write: isWritable(char) })
    }
  })
  return out
}

// The text a target asks for, in the chosen forms.
export const targetText = (tokens, forms) =>
  boxesFor(tokens, forms)
    .map((b) => b.char)
    .join('')

const PUNCT = /[\s、。！？!?.,「」『』（）()…・〜~"'«»]/g
const kanaPlain = (s) => toHiragana(String(s ?? '').normalize('NFKC').replace(PUNCT, ''), { convertLongVowelMark: false })

// The keyboard fallback: is the typed text the target, each token in either accepted form?
// (Kana are compared as hiragana: ラーメン typed as らーめん passes; punctuation is ignored.)
export function typedMatches(typed, tokens) {
  const text = kanaPlain(typed)
  const options = tokens
    .map((tok) => {
      const f = formsOf(tok)
      const list = [f.kanji]
      if (f.both && tok.accept_kana) list.push(f.kana)
      return [...new Set(list.map(kanaPlain))].filter(Boolean)
    })
    .filter((list) => list.length)
  let reach = new Set([0])
  for (const list of options) {
    const next = new Set()
    for (const at of reach) for (const o of list) if (text.startsWith(o, at)) next.add(at + o.length)
    reach = next
    if (!reach.size) return false
  }
  return reach.has(text.length)
}

// ---------------------------------------------------------------- results

// What one attempt sends: one entry per box the recogniser judged, `ok` false if it was ever red.
// Boxes not written, not readable by the tool, or answered with the keyboard are left out.
export function attemptChars(boxes, results) {
  const out = []
  boxes.forEach((box, i) => {
    const r = results[i]
    if (!box.write || !r || !['ok', 'miss'].includes(r.status)) return
    out.push({ char: box.char, ok: r.status === 'ok' && !r.missed })
  })
  return out
}

// A box's result after a new verdict: a box once red stays "missed" for the record, even if fixed.
export function nextResult(previous, verdict) {
  return { ...verdict, missed: Boolean(previous?.missed || verdict.status === 'miss') }
}

// The next box to write after `index` (wrapping), or -1 when every writable box has a verdict.
export function nextBox(boxes, results, index) {
  const n = boxes.length
  for (let k = 1; k <= n; k += 1) {
    const i = (index + k) % n
    if (boxes[i].write && !results[i]) return i
  }
  return -1
}

export function firstBox(boxes) {
  return boxes.findIndex((b) => b.write)
}

// ---------------------------------------------------------------- recogniser

let loading = null
// KanjiCanvas and its 2 357 patterns, in their own chunks, the first time a writing screen needs them.
// -> {read(strokes, size) -> [{char, distance}], known: Set}
export function loadRecognizer() {
  if (!loading) {
    loading = Promise.all([import('../vendor/kanjicanvas/recognize.js'), import('../vendor/kanjicanvas/patterns.json')])
      .then(([mod, data]) => {
        const patterns = data.default ?? data
        const known = new Set(patterns.map((p) => p[0]))
        return { read: (strokes, size) => mod.recognize(forRecognizer(strokes, size), patterns), known }
      })
      .catch((error) => {
        loading = null
        throw error
      })
  }
  return loading
}

// ---------------------------------------------------------------- écrire, pas à pas

// The steps of one written item by its stage (server: new, learning, review) and kind: traces over the shadow of
// the characters, then writings from memory. A sentence has up to 12 squares: one copy is enough. Écrire, le parcours
// (docs/superpowers/specs/2026-12-06-ecrire-parcours-design.md): a kanji alone is one square, traced twice with its
// stroke order shown; an expression (up to 12 squares) twice over its shadow, once from memory.
export const WRITING_STEPS = {
  kanji: { new: { trace: 2, recall: 2 }, learning: { trace: 0, recall: 1 }, review: { trace: 0, recall: 1 } },
  word: { new: { trace: 3, recall: 2 }, learning: { trace: 0, recall: 1 }, review: { trace: 0, recall: 1 } },
  expression: { new: { trace: 2, recall: 1 }, learning: { trace: 0, recall: 1 }, review: { trace: 0, recall: 1 } },
  sentence: { new: { trace: 1, recall: 1 }, learning: { trace: 0, recall: 1 }, review: { trace: 0, recall: 1 } },
}

// ['trace', 'trace', 'trace', 'recall', 'recall'] for a new word.
export function planSteps(stage, kind = 'word') {
  const plan = WRITING_STEPS[kind]?.[stage] ?? WRITING_STEPS.word.review
  return [...Array(plan.trace).fill('trace'), ...Array(plan.recall).fill('recall')]
}

// The shadow shown during a step from memory (the malus): the highest rating left. The server applies the same.
// New or learning: Hard (FSRS keeps it at the same learning step, it comes back soon). In review: Again (Hard would
// still push it further away).
export const SHADOW_CAP = { new: 2, learning: 2, review: 1 }

export function ratingCap(stage, shadowShown) {
  return shadowShown ? (SHADOW_CAP[stage] ?? 1) : 4
}

// Akane's suggestion after the last step (outlined, never chosen for the learner): Good when every square was
// right the first time, Again otherwise; never above the cap.
export function suggestedRating(chars, cap = 4) {
  const clean = chars.length > 0 && chars.every((c) => c.ok)
  return Math.min(clean ? 3 : 1, cap)
}

// Which steps feed "Les kanji que je rate": only steps from memory without the shadow (a trace is a copy).
export const recordsMisses = (step, shadowShown) => step === 'recall' && !shadowShown

// What a step from memory sends to "Les kanji que je rate": like attemptChars, but a square left empty is a miss
// (the learner did not know it), and so is any square not yet right when the shadow is shown (revealing the answer
// is giving up on it). A square written that the recogniser has no pattern for stays out (compared by eye); left
// empty, it is missed all the same.
export function recallChars(boxes, results) {
  const out = []
  boxes.forEach((box, i) => {
    if (!box.write) return
    const r = results[i]
    if (r?.status === 'unknown') return
    out.push({ char: box.char, ok: r?.status === 'ok' && !r.missed })
  })
  return out
}
