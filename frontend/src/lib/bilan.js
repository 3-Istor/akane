// Mon bilan: pure helpers for the screen (screens/Bilan.jsx). The server computes the numbers
// (GET /api/bilan, /words, /words/{slug}, /journal); this file filters, words and draws them.
import { getLanguage, t } from '../i18n/index.js'
import { formatDay, formatPercent } from './stats.js'

export const VIEWS = ['overview', 'families', 'words', 'journal']
export const VIEW_PATH = { overview: '#/bilan', families: '#/bilan/familles', words: '#/bilan/mots', journal: '#/bilan/journal' }
export const PATH_VIEW = { familles: 'families', mots: 'words', journal: 'journal' }
export const FILTERS = ['all', 'leech', 'confused', 'looked_up', 'sound_not_kanji', 'slow', 'golden']
export const FAMILY_ADVICE = ['days', 'counters', 'numbers', 'relative']

// {n, ok} -> ok or null when there is nothing to show.
export const rateOf = (r) => (r && r.n > 0 && r.ok != null ? r.ok : null)

export function pct(ratio) {
  return formatPercent(ratio) ?? '-'
}

// Rows of GET /api/bilan/words, keeping those with the tag (all of them for 'all').
export function filterWords(rows, filter) {
  const list = Array.isArray(rows) ? rows : []
  if (!filter || filter === 'all') return list
  return list.filter((r) => Array.isArray(r.tags) && r.tags.includes(filter))
}

export function filterCounts(rows) {
  const out = Object.fromEntries(FILTERS.map((f) => [f, 0]))
  for (const r of Array.isArray(rows) ? rows : []) {
    out.all += 1
    for (const tag of r.tags ?? []) if (tag in out) out[tag] += 1
  }
  return out
}

// A family or theme of words by its id: "Les jours de la semaine", "Cuisine et boissons"...
export function familyName(id) {
  const key = `bilan.family.${id}`
  const name = t(key)
  return name === key ? id : name
}

// One sentence of advice from the server's code ({code, ...}).
export function adviceText(a) {
  if (!a || typeof a !== 'object') return ''
  switch (a.code) {
    case 'family':
      return FAMILY_ADVICE.includes(a.id)
        ? t(`bilan.advice.family.${a.id}`)
        : t('bilan.advice.family.other', { name: familyName(a.id) })
    case 'looked_up':
    case 'leech':
    case 'sound_not_kanji':
    case 'golden':
      return t(`bilan.advice.${a.code}`, { n: a.n })
    case 'retention_low':
      return t('bilan.advice.retention_low', { ok: pct(a.ok) })
    case 'peak':
      return t('bilan.advice.peak', { n: a.n, day: formatDay(a.day) })
    default:
      return ''
  }
}

// One sentence for a reason a word carries a tag ({code, n?, with?, kind?, ms?, usual?}).
export function reasonText(r) {
  if (!r || typeof r !== 'object') return ''
  if (r.code === 'confused') return t('bilan.reason.confused', { with: (r.with ?? []).join(', ') })
  if (r.code === 'slow') {
    return t('bilan.reason.slow', {
      kind: t(`bilan.kind.${r.kind}`),
      s: seconds(r.ms),
      usual: seconds(r.usual),
    })
  }
  const key = `bilan.reason.${r.code}`
  const text = t(key, { n: r.n ?? 0 })
  return text === key ? '' : text
}

// 2400 -> "2,4 s" / "2.4 s".
export function seconds(ms, lang) {
  if (ms == null || !Number.isFinite(ms)) return '-'
  const value = Math.round(ms / 100) / 10
  const text = (lang ?? getLanguage()) === 'fr' ? String(value).replace('.', ',') : String(value)
  return `${text} s`
}

// Stability in days, short: 0.4 -> "< 1 j", 3.2 -> "3 j", 45 -> "45 j".
export function stabilityText(s) {
  if (s == null || !Number.isFinite(s)) return '-'
  if (s < 1) return t('bilan.lessThanDay')
  return t('bilan.days', { n: Math.round(s) })
}

// The words that need the most care first (the server sorts by its trouble score already).
export function topWords(rows, n = 5) {
  return (Array.isArray(rows) ? rows : []).filter((r) => (r.trouble ?? 0) > 0).slice(0, n)
}

// ---------------------------------------------------------------- chart geometry

// Values (null = no data) -> points of a polyline in a box; max defaults to the largest value.
export function linePoints(values, { width, height, top = 10, bottom = 20, left = 0, right = 0, max, min = 0 } = {}) {
  const list = Array.isArray(values) ? values : []
  const real = list.filter((v) => v != null && Number.isFinite(v))
  const hi = max ?? Math.max(1, ...real)
  const span = hi - min || 1
  const plot = height - top - bottom
  const step = list.length > 1 ? (width - left - right) / (list.length - 1) : 0
  return list.map((v, i) => ({
    x: left + (list.length > 1 ? i * step : (width - left - right) / 2),
    y: v == null || !Number.isFinite(v) ? null : top + plot - ((Math.min(hi, Math.max(min, v)) - min) / span) * plot,
    value: v,
  }))
}

// Points -> SVG path, broken where a value is missing.
export function pathOf(points) {
  let d = ''
  let open = false
  for (const p of points) {
    if (p.y == null) {
      open = false
      continue
    }
    d += `${open ? 'L' : 'M'}${p.x.toFixed(1)},${p.y.toFixed(1)}`
    open = true
  }
  return d
}

// [{value, part?}] -> bars with heights in [0, 1] of the largest value (part: the share drawn in vermilion).
export function bars(rows, valueKey = 'value', partKey = null) {
  const list = Array.isArray(rows) ? rows : []
  const max = list.reduce((m, r) => Math.max(m, Number(r[valueKey]) || 0), 0)
  return list.map((r) => {
    const value = Math.max(0, Number(r[valueKey]) || 0)
    const part = partKey ? Math.min(value, Math.max(0, Number(r[partKey]) || 0)) : 0
    return { ...r, value, part, ratio: max ? value / max : 0, partRatio: max ? part / max : 0 }
  })
}

// Stages of the cards ({new, short, week, month, solid}) -> segments with their share of the whole.
export const STAGES = ['new', 'short', 'week', 'month', 'solid']
export function stageSegments(stages) {
  const total = STAGES.reduce((s, k) => s + (Number(stages?.[k]) || 0), 0)
  return STAGES.map((k) => ({ key: k, n: Number(stages?.[k]) || 0, share: total ? (Number(stages?.[k]) || 0) / total : 0 }))
}

// "2026-11-30" (a Monday) -> "30/11".
export function shortDay(iso) {
  const m = /^\d{4}-(\d{2})-(\d{2})$/.exec(iso ?? '')
  return m ? `${Number(m[2])}/${Number(m[1])}` : ''
}

// An ISO date-time -> "3 déc., 10:05" in the learner's language (Paris time).
export function dateTime(iso, lang) {
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return ''
  return new Intl.DateTimeFormat((lang ?? getLanguage()) === 'fr' ? 'fr-FR' : 'en-GB', {
    day: 'numeric',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
    timeZone: 'Europe/Paris',
  }).format(d)
}

// The kanji of a word, to link each to its page.
export function kanjiOf(jp) {
  return [...new Set([...(jp ?? '')].filter((c) => /[一-鿿㐀-䶿]/.test(c)))]
}

// Temps passé: the chart stacks five groups (more colours would not read); the table lists every activity.
export const TIME_GROUPS = ['session', 'story', 'writing', 'practice', 'other']
const GROUP_OF = { session: 'session', story: 'story', writing: 'writing', other: 'other' }
export const timeGroupOf = (activity) => GROUP_OF[activity] ?? 'practice'

// {day, total, by: {activity: seconds}} -> {day, minutes, segments: [{key, minutes}]} in TIME_GROUPS order.
export function timeDay(row) {
  const groups = Object.fromEntries(TIME_GROUPS.map((g) => [g, 0]))
  for (const [activity, s] of Object.entries(row?.by ?? {})) groups[timeGroupOf(activity)] += Number(s) || 0
  return {
    day: row?.day ?? '',
    minutes: Math.round((Number(row?.total) || 0) / 60),
    segments: TIME_GROUPS.map((key) => ({ key, minutes: groups[key] / 60 })),
  }
}

// Per activity this week and last week (minutes), only those with time in one or the other, and the totals.
export function timeWeeks(time) {
  const activities = Array.isArray(time?.activities) ? time.activities : []
  const min = (s) => Math.round((Number(s) || 0) / 60)
  const rows = activities
    .map((a) => ({ activity: a, now: min(time.this_week?.[a]), before: min(time.last_week?.[a]) }))
    .filter((r) => r.now > 0 || r.before > 0)
  const sum = (week) => min(activities.reduce((s, a) => s + (Number(week?.[a]) || 0), 0))
  return { rows, total: { now: sum(time?.this_week), before: sum(time?.last_week) } }
}
