const MINUTE = 60
const HOUR = 3600
const DAY = 86400

function plural(n, one, many) {
  return `${n} ${n > 1 ? many : one}`
}

// Seconds until the next review, as a short French label ("10 min", "2 jours", "3 mois").
export function formatInterval(seconds) {
  if (seconds == null || !Number.isFinite(seconds)) return ''
  const minutes = Math.max(1, Math.round(seconds / MINUTE))
  if (minutes < 60) return `${minutes} min`
  const hours = Math.round(seconds / HOUR)
  if (hours < 24) return `${hours} h`
  const days = Math.round(seconds / DAY)
  if (days < 30) return plural(days, 'jour', 'jours')
  const months = Math.round(days / 30)
  if (months < 12) return `${months} mois`
  return plural(Math.round(days / 365), 'an', 'ans')
}

// French count with plural: 0 and 1 take the singular ("0 révision", "2 révisions").
export function count(n, one, many) {
  return plural(n, one, many)
}
