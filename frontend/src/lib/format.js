import { t } from '../i18n/index.js'

const MINUTE = 60
const HOUR = 3600
const DAY = 86400

// Seconds until the next review, as a short label ("10 min", "2 jours" / "2 days", "3 mois").
export function formatInterval(seconds) {
  if (seconds == null || !Number.isFinite(seconds)) return ''
  const minutes = Math.max(1, Math.round(seconds / MINUTE))
  if (minutes < 60) return t('interval.minutes', { n: minutes })
  const hours = Math.round(seconds / HOUR)
  if (hours < 24) return t('interval.hours', { n: hours })
  const days = Math.round(seconds / DAY)
  if (days < 30) return t('interval.days', { n: days })
  const months = Math.round(days / 30)
  if (months < 12) return t('interval.months', { n: months })
  return t('interval.years', { n: Math.round(days / 365) })
}
