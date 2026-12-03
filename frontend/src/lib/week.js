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

// The day's lantern lights on Home once the session is done: its glow is heard once a day on this device.
const LANTERN_KEY = 'akane.lantern'

export function lanternHeard(today) {
  try {
    return globalThis.localStorage?.getItem(LANTERN_KEY) === today
  } catch {
    return false
  }
}

export function markLanternHeard(today) {
  try {
    globalThis.localStorage?.setItem(LANTERN_KEY, today)
  } catch {
    // Private mode: it may be heard again after a reload.
  }
}

// Should Home play the lantern's glow now? Today's lantern is lit and its glow was not heard today.
export const lanternChimeDue = (days, todayIndex, today) => Boolean(days?.[todayIndex]) && !lanternHeard(today)
