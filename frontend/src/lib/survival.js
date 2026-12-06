// L'expédition survie (Labo flag survival): helpers of the survival screen, and its texts (i18n/survival.js).
import { addTexts } from '../i18n/index.js'
import texts from '../i18n/survival.js'

addTexts(texts)

export const LOG_WORD_MAX = 20
export const LOG_NOTE_MAX = 200

const words = (pack) => (pack?.groups ?? []).flatMap((g) => g.words ?? [])

// The first kit: the words of the first night in the game.
export const firstNight = (pack) => words(pack).filter((w) => w.first_night)

export const notInReviews = (list) => (list ?? []).filter((w) => !w.in_reviews).map((w) => w.slug)

export function groupCounts(group) {
  const list = group?.words ?? []
  return { added: list.filter((w) => w.in_reviews).length, total: list.length }
}

// The words of a log entry as sent: trimmed, empty ones dropped, three at most, 20 characters each.
export function cleanLogWords(list) {
  return (Array.isArray(list) ? list : [])
    .map((w) => String(w ?? '').trim().slice(0, LOG_WORD_MAX))
    .filter(Boolean)
    .slice(0, 3)
}
