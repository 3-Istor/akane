const MONTHS = [
  'janvier',
  'février',
  'mars',
  'avril',
  'mai',
  'juin',
  'juillet',
  'août',
  'septembre',
  'octobre',
  'novembre',
  'décembre',
]

export const RETENTION_TARGET = 0.9

// 0.876 -> "88 %" (French spacing, narrow no-break space); null or not a number -> null.
export function formatPercent(ratio) {
  if (ratio == null || !Number.isFinite(ratio)) return null
  const clamped = Math.min(1, Math.max(0, ratio))
  return `${Math.round(clamped * 100)} %`
}

// "2026-11-30" -> {day: 30, month: 11}, read as a calendar date (no time zone shift).
export function parseDay(iso) {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso ?? '')
  if (!m) return null
  return { year: Number(m[1]), month: Number(m[2]), day: Number(m[3]) }
}

// "2026-11-30" -> "30 novembre"
export function frenchDate(iso) {
  const d = parseDay(iso)
  if (!d) return ''
  return `${d.day === 1 ? '1er' : d.day} ${MONTHS[d.month - 1]}`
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
  if (bars.length === 0) return 'Pas encore de révisions à afficher'
  const total = bars.reduce((s, b) => s + b.reviews, 0)
  const today = bars[bars.length - 1]
  const first = frenchDate(bars[0].day)
  const last = frenchDate(today.day)
  const list = bars.map((b) => b.reviews).join(', ')
  const totalText = `${total} ${total > 1 ? 'révisions' : 'révision'}`
  return `Révisions par jour du ${first} au ${last} : ${list}. ${totalText} en tout, ${today.reviews} aujourd'hui.`
}

// stats -> {reading, meaning, top} for "Ce que tu cherches", or null when nothing was looked up in 30 days
// (or the server does not send the figures yet). top: the 5 most looked-up words.
export function lookupSummary(stats) {
  const reading = Math.max(0, Number(stats?.lookups_30d?.reading) || 0)
  const meaning = Math.max(0, Number(stats?.lookups_30d?.meaning) || 0)
  if (reading === 0 && meaning === 0) return null
  const top = Array.isArray(stats?.top_lookups) ? stats.top_lookups.slice(0, 5) : []
  return { reading, meaning, top }
}
