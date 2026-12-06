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
// when the account allows it, and only when its own screen is in this build: `routeName(href)` (the router's
// parsePath(href).name) must be exactly `route`, so a catch-all or a redirect never draws it. level_offer comes with
// the beginners' path (branch `debutants`): GET /api/me says `level_offer: true` when the offer stands; until that
// field is exactly true and a route named `bienvenue` exists, the action is never drawn.
export const ACTIONS = {
  level_offer: {
    label: 'news.action.level_offer',
    href: '#/bienvenue',
    route: 'bienvenue',
    available: (me) => me?.level_offer === true,
  },
}

// The action of an entry to draw, or null.
export function actionFor(entry, me, routeName = () => null) {
  const action = entry?.action && Object.hasOwn(ACTIONS, entry.action) ? ACTIONS[entry.action] : null
  if (!action || !action.available(me) || routeName(action.href) !== action.route) return null
  return action
}

// After POST /api/news/seen: Home's kept answer forgets its count, so going back to Home does not show the line again
// until the fresh answer says so.
export function forgetHomeCount(storage) {
  const kept = readHomeCache(undefined, storage)
  if (!kept?.data?.me?.news_unseen) return
  saveHomeCache({ ...kept.data, me: { ...kept.data.me, news_unseen: 0 } }, storage)
}
