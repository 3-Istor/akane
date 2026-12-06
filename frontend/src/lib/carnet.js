// Le carnet de Kon and Le petit plus de Kon (GET /api/carnet, GET /api/kon-extra): what the screens say, from the
// numbers the server counted. Pure, tested without a browser. Every number shown comes from the server's evidence,
// never from the agent's sentence.
import { addTexts } from '../i18n/index.js'
import texts from '../i18n/carnet.js'

addTexts(texts)

export const CARNET_FEATURE = 'kon_notebook'
export const EXTRA_FEATURE = 'kon_extra'
export const CODES = ['leech', 'confused', 'looked_up', 'sound_not_kanji', 'slow', 'golden', 'weak_family']
export const UNKNOWNS = ['outside', 'no_plan', 'no_findings', 'few_reviews', 'once_a_night']
export const FORMS = ['reading', 'sentence', 'meaning', 'listen']
const TRACES = ['by_ear', 'reading_looked', 'reading_card', 'reading_wrong', 'writing', 'looked_while_known']

// Only findings of a known code, with their words.
export function knownFindings(findings) {
  return (Array.isArray(findings) ? findings : []).filter((f) => f && CODES.includes(f.code) && Array.isArray(f.items))
}

const count = (x) => (typeof x === 'number' && Number.isFinite(x) ? Math.max(0, Math.round(x)) : 0)

// 9200 -> "9,2 s" (fr) / "9.2 s" (en).
export function seconds(ms, lang = 'fr') {
  if (typeof ms !== 'number' || !Number.isFinite(ms)) return null
  const s = new Intl.NumberFormat(lang === 'fr' ? 'fr-FR' : 'en-GB', { maximumFractionDigits: 1 }).format(ms / 1000)
  return `${s} s`
}

// 0.43 -> "43 %" / "43%".
export function percent(rate, lang = 'fr') {
  if (typeof rate !== 'number' || !Number.isFinite(rate)) return null
  return `${Math.round(rate * 100)}${lang === 'fr' ? ' %' : '%'}`
}

// The evidence line of one word of a finding: an i18n key and its variables, every number the server's.
export function evidence(code, word, lang = 'fr') {
  if (!word) return null
  switch (code) {
    case 'leech':
      return count(word.lapses) >= 3
        ? { key: 'carnet.ev.lapses', vars: { n: count(word.lapses) } }
        : { key: 'carnet.ev.again', vars: { n: count(word.again) } }
    case 'confused': {
      const others = (word.with ?? []).map((o) => o.jp).filter(Boolean)
      return { key: others.length ? 'carnet.ev.confused' : 'carnet.ev.confusedAlone', vars: { n: count(word.wrong), with: others.join('、') } }
    }
    case 'looked_up':
      return { key: 'carnet.ev.looked_up', vars: { n: count(word.n) } }
    case 'golden':
      return { key: 'carnet.ev.golden', vars: { n: count(word.n) } }
    case 'slow':
      return { key: 'carnet.ev.slow', vars: { time: seconds(word.ms, lang) ?? '?', usual: seconds(word.usual, lang) ?? '?' } }
    case 'sound_not_kanji': {
      const trace = (word.traces ?? []).find((x) => TRACES.includes(x?.code))
      return trace ? { key: `carnet.ev.sound.${trace.code}`, vars: { n: count(trace.n) } } : { key: 'carnet.ev.sound.plain', vars: {} }
    }
    default:
      return null
  }
}

// The line of a weak family: its "À revoir" rate over its reviews, and its lookups.
export function familyEvidence(ev, lang = 'fr') {
  if (!ev) return null
  return {
    key: 'carnet.ev.family',
    vars: { rate: percent(ev.again_rate, lang) ?? '?', n: count(ev.reviews), reviews: count(ev.reviews), lookups: count(ev.lookups), words: count(ev.words) },
  }
}

// How the focus words stand today.
export function focusCounts(focus) {
  const out = { due: 0, new: 0, later: 0 }
  for (const f of Array.isArray(focus) ? focus : []) if (f && f.state in out) out[f.state] += 1
  return out
}

// "5 sur 6" lines of yesterday's plan; null for a number that cannot be said.
export function yesterdayLines(y, lang = 'fr') {
  if (!y) return []
  const lines = []
  if (y.followed === true) lines.push({ key: 'carnet.y.followed', vars: {} })
  else if (y.followed === false) lines.push({ key: y.session_done ? 'carnet.y.partly' : 'carnet.y.notFollowed', vars: {} })
  const f = y.focus ?? {}
  if (count(f.n) > 0) {
    const others = y.others ?? {}
    lines.push(
      count(others.n) > 0
        ? { key: 'carnet.y.focus', vars: { ok: count(f.ok), n: count(f.n), others: percent(others.rate, lang) } }
        : { key: 'carnet.y.focusAlone', vars: { ok: count(f.ok), n: count(f.n) } },
    )
  } else if (count(y.focus_count) > 0) lines.push({ key: 'carnet.y.noFocusYet', vars: {} })
  if (y.story) lines.push({ key: y.story.read ? 'carnet.y.storyRead' : 'carnet.y.storyNot', vars: {} })
  return lines
}

export const unknownKeys = (list) => (Array.isArray(list) ? list : []).filter((u) => UNKNOWNS.includes(u)).map((u) => `carnet.unknown.${u}`)

// The Paris day as YYYY-MM-DD.
export function parisToday(now = new Date()) {
  return new Intl.DateTimeFormat('en-CA', { timeZone: 'Europe/Paris', year: 'numeric', month: '2-digit', day: '2-digit' }).format(now)
}

const asDate = (iso) => {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso ?? '')
  return m ? new Date(Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3]))) : null
}

// When the real review of a word stays planned: today, tomorrow, a weekday within the week, else a date.
export function realReview(due, today, lang = 'fr') {
  const d = asDate(due)
  const t = asDate(today)
  if (!d || !t) return null
  const diff = Math.round((d - t) / 86400000)
  if (diff <= 0) return { key: 'extra.due.today', vars: {} }
  if (diff === 1) return { key: 'extra.due.tomorrow', vars: {} }
  const locale = lang === 'fr' ? 'fr-FR' : 'en-GB'
  const options = diff < 7 ? { weekday: 'long', timeZone: 'UTC' } : { weekday: 'long', day: 'numeric', month: 'long', timeZone: 'UTC' }
  return { key: 'extra.due.day', vars: { day: new Intl.DateTimeFormat(locale, options).format(d) } }
}

// Answers of the petit plus, per word: {item_id: {n, ok}}.
export function results(answers) {
  const out = {}
  for (const a of Array.isArray(answers) ? answers : []) {
    if (!a || typeof a.item_id !== 'number') continue
    const r = (out[a.item_id] ??= { n: 0, ok: 0 })
    r.n += 1
    r.ok += a.ok ? 1 : 0
  }
  return out
}

// The end of the petit plus: one line per word practised, with its result and its real review left as it was.
export function endLines(words, answers, today, lang = 'fr') {
  const per = results(answers)
  return (Array.isArray(words) ? words : [])
    .filter((w) => per[w.id])
    .map((w) => ({ word: w, ok: per[w.id].ok, n: per[w.id].n, due: realReview(w.due, today, lang) }))
}

// The prompt line of an item of the petit plus.
export const promptKey = (form) => `extra.ask.${FORMS.includes(form) ? form : 'meaning'}`

// Only items the screen knows how to show: a known form, a key, at least two choices.
export function playable(items) {
  return (Array.isArray(items) ? items : []).filter(
    (i) => i && FORMS.includes(i.form) && typeof i.key === 'string' && Array.isArray(i.choices) && i.choices.length >= 2,
  )
}

// The address of a word in Mon bilan.
export const bilanWordHref = (slug) => `#/bilan/mot/${encodeURIComponent(slug)}`
