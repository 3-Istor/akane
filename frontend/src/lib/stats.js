import { getLanguage, t } from '../i18n/index.js'

export const RETENTION_TARGET = 0.9

// 0.876 -> "88 %" in French (narrow no-break space), "88%" in English; null or not a number -> null.
export function formatPercent(ratio, lang = getLanguage()) {
  if (ratio == null || !Number.isFinite(ratio)) return null
  const clamped = Math.min(1, Math.max(0, ratio))
  return lang === 'fr' ? `${Math.round(clamped * 100)}\u202f%` : `${Math.round(clamped * 100)}%`
}

// "2026-11-30" -> {day: 30, month: 11}, read as a calendar date (no time zone shift).
export function parseDay(iso) {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso ?? '')
  if (!m) return null
  return { year: Number(m[1]), month: Number(m[2]), day: Number(m[3]) }
}

// "2026-11-30" -> "30 novembre" / "November 30" ("1er décembre" in French), via Intl.
// Made once: building an Intl.DateTimeFormat costs about 0.2 ms (CPU x4: a village of 60 dates spent 11 ms on them).
const FORMATS = {}
const dateFormat = (locale, options) => (FORMATS[locale] ??= new Intl.DateTimeFormat(locale, options))

export function formatDay(iso, lang = getLanguage()) {
  const d = parseDay(iso)
  if (!d) return ''
  const date = new Date(Date.UTC(d.year, d.month - 1, d.day))
  if (lang === 'fr') {
    const month = dateFormat('fr-FR', { month: 'long', timeZone: 'UTC' }).format(date)
    return `${d.day === 1 ? '1er' : d.day} ${month}`
  }
  return dateFormat('en-US', { month: 'long', day: 'numeric', timeZone: 'UTC' }).format(date)
}

// per_day [{day, reviews}] (oldest first, the last one is today) -> bars with heights in [0, 1].
export function chartBars(perDay) {
  const days = Array.isArray(perDay) ? perDay : []
  const max = days.reduce((m, d) => Math.max(m, d.reviews || 0), 0)
  return days.map((d, i) => {
    const reviews = Math.max(0, d.reviews || 0)
    return {
      day: d.day,
      reviews,
      label: String(parseDay(d.day)?.day ?? ''),
      ratio: max > 0 ? reviews / max : 0,
      today: i === days.length - 1,
    }
  })
}

// Short spoken summary of the chart, for its aria-label.
export function chartSummary(perDay) {
  const bars = chartBars(perDay)
  if (bars.length === 0) return t('chart.empty')
  const total = bars.reduce((s, b) => s + b.reviews, 0)
  const today = bars[bars.length - 1]
  return t('chart.summary', {
    first: formatDay(bars[0].day),
    last: formatDay(today.day),
    list: bars.map((b) => b.reviews).join(', '),
    total: t('count.reviews', { n: total }),
    today: today.reviews,
  })
}

// stats -> {reading, meaning, top} for "What you look up", or null when nothing was looked up in 30 days
// (or the server does not send the figures yet). top: the 5 most looked-up words.
export function lookupSummary(stats) {
  const reading = Math.max(0, Number(stats?.lookups_30d?.reading) || 0)
  const meaning = Math.max(0, Number(stats?.lookups_30d?.meaning) || 0)
  if (reading === 0 && meaning === 0) return null
  const top = Array.isArray(stats?.top_lookups) ? stats.top_lookups.slice(0, 5) : []
  return { reading, meaning, top }
}
