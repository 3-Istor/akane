// Les nouveautés (#/nouveautes, screens/News.jsx): pure helpers. The entries come from GET /api/news
// (backend/content/news.json), newest first. Design: docs/superpowers/specs/2026-12-06-nouveautes-design.md.
import { readHomeCache, saveHomeCache } from './home.js'

export const KINDS = ['nouveau', 'a_tester', 'correction', 'japon']

// [{version, date, entries}] in the order of the list: one block per version, dated by its newest entry.
export function byVersion(entries) {
  const out = []
  for (const entry of entries ?? []) {
    const last = out[out.length - 1]
    if (last && last.version === entry.version) last.entries.push(entry)
    else out.push({ version: entry.version, date: entry.date, entries: [entry] })
  }
  return out
}

// "6 décembre" / "December 6": the entry's day, read as a calendar day (no time zone shift).
export function formatNewsDay(day, lang = 'fr') {
  const d = new Date(`${day}T12:00:00Z`)
  if (Number.isNaN(d.getTime())) return day
  return new Intl.DateTimeFormat(lang === 'en' ? 'en-GB' : 'fr-FR', { day: 'numeric', month: 'long', timeZone: 'UTC' }).format(d)
}

// The offers an entry may carry (`action`, checked by app/content/news.py against the same ids). Each one is drawn only
// when the account allows it, and only when its screen exists in this build: `route` is checked by the screen against
// the router. level_offer comes with the beginners' path (branch `debutants`): GET /api/me says `level_offer` when
// the offer stands; until that field exists, the action is never drawn.
export const ACTIONS = {
  level_offer: {
    label: 'news.action.level_offer',
    href: '#/bienvenue',
    available: (me) => Boolean(me && 'level_offer' in me && me.level_offer),
  },
}

// The action of an entry to draw, or null. `routeExists(href)` tells whether this build has the screen.
export function actionFor(entry, me, routeExists = () => true) {
  const action = entry?.action ? ACTIONS[entry.action] : null
  if (!action || !action.available(me) || !routeExists(action.href)) return null
  return action
}

// After POST /api/news/seen: Home's kept answer forgets its count, so going back to Home does not show the line again
// until the fresh answer says so.
export function forgetHomeCount(storage) {
  const kept = readHomeCache(undefined, storage)
  if (!kept?.data?.me?.news_unseen) return
  saveHomeCache({ ...kept.data, me: { ...kept.data.me, news_unseen: 0 } }, storage)
}
