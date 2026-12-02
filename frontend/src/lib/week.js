import { getLanguage } from '../i18n/index.js'

const MONDAY = Date.UTC(2026, 10, 30) // any Monday
const LOCALES = { fr: 'fr-FR', en: 'en-US' }

function weekdays(lang, weekday) {
  const format = new Intl.DateTimeFormat(LOCALES[lang] ?? 'fr-FR', { weekday, timeZone: 'UTC' })
  return Array.from({ length: 7 }, (_, i) => format.format(new Date(MONDAY + i * 86400000)))
}

// Monday to Sunday: ['L', 'M', 'M', 'J', 'V', 'S', 'D'] / ['M', 'T', 'W', 'T', 'F', 'S', 'S'].
export function dayInitials(lang = getLanguage()) {
  return weekdays(lang, 'narrow').map((d) => d.toUpperCase())
}

// Monday to Sunday: ['lundi', ...] / ['Monday', ...].
export function dayNames(lang = getLanguage()) {
  return weekdays(lang, 'long')
}

// 0 = Monday ... 6 = Sunday
export function weekdayIndex(date = new Date()) {
  return (date.getDay() + 6) % 7
}
