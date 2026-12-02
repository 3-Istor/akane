// The village, la place and the idea box: catalogues and pure helpers (tested in village.test.js).
import { t } from '../i18n/index.js'
import { formatDay } from './stats.js'
import { dayKey } from './universe.js'

// Same ids as the server (backend/app/services/stickers.py); pictures in src/art/sticker-<id>.svg,
// spoken names in the dictionaries (sticker.<id>).
export const STICKERS = [
  'kon-wave', 'kon-tea', 'kon-stamp',
  'ken-eat', 'yuki-clap', 'obaachan-ladle', 'gensan-lantern',
  'mike-book', 'shika-bow', 'kero-shamisen', 'tsuru-brush', 'saru-onsen', 'rai-bento', 'kuma-fish',
  'word-ganbatte', 'word-sugoi', 'word-otsukare', 'word-arigatou', 'word-ohayou', 'word-oyasumi', 'word-hatena',
]

// The six reactions to an activity: three word stickers (shown as their kana, readable at chip size) and
// three emoji (label: reaction.<id>).
export const REACTIONS = [
  { id: 'ganbatte', sticker: 'word-ganbatte', kana: 'がんばって' },
  { id: 'sugoi', sticker: 'word-sugoi', kana: 'すごい' },
  { id: 'otsukare', sticker: 'word-otsukare', kana: 'おつかれ' },
  { id: 'clap', emoji: '👏' },
  { id: 'party', emoji: '🎉' },
  { id: 'sakura', emoji: '🌸' },
]

export const MESSAGE_MAX = 500
export const IDEA_MAX = 1000
export const POLL_MS = 4000
// The place keeps at most this many messages on screen.
export const KEEP = 200

export const IDEA_STATUSES = ['nouvelle', 'prevue', 'faite', 'pas_pour_nous']
export const IDEA_CATEGORIES = ['idee', 'souci', 'contenu', 'autre']
export const IDEA_MOODS = [
  { id: 'joie', emoji: '😊' },
  { id: 'bof', emoji: '😐' },
  { id: 'gene', emoji: '😣' },
  { id: 'coeur', emoji: '❤️' },
]

// The public name, or a neutral one when the account name could not be shown.
export function publicName(person) {
  return person?.name || t('village.anon', { id: person?.id ?? '' })
}

// The messages on screen after a poll: deleted ones out, new ones in, in id order, the latest KEEP.
export function mergeMessages(current = [], page = {}) {
  const gone = new Set(page.deleted ?? [])
  const byId = new Map()
  for (const m of [...current, ...(page.messages ?? [])]) {
    if (!gone.has(m.id)) byId.set(m.id, m)
  }
  return [...byId.values()].sort((a, b) => a.id - b.id).slice(-KEEP)
}

export const lastId = (messages = []) => messages.reduce((n, m) => Math.max(n, m.id), 0)

// "à l'instant", "il y a 5 min", "il y a 3 h", "hier", "il y a 4 jours", then the date.
export function since(iso, now = new Date()) {
  const at = new Date(iso)
  if (Number.isNaN(at.getTime())) return ''
  const seconds = Math.max(0, (now - at) / 1000)
  if (seconds < 60) return t('time.now')
  if (seconds < 3600) return t('time.minutes', { n: Math.floor(seconds / 60) })
  if (seconds < 86400 && dayKey(at) === dayKey(now)) return t('time.hours', { n: Math.floor(seconds / 3600) })
  const days = Math.round((new Date(dayKey(now)) - new Date(dayKey(at))) / 86400000)
  if (days <= 1) return t('time.yesterday')
  if (days < 7) return t('time.days', { n: days })
  return formatDay(dayKey(at))
}

// The calendar day of an instant, as "2 décembre".
export const dayOf = (iso) => formatDay(dayKey(new Date(iso)))

// What someone did, in a line: "a lu 雪の東京", "a obtenu le sceau « Première séance »", "a fini sa séance".
export function activityText(activity) {
  if (activity?.kind === 'achievement') return t('village.did.achievement', { title: activity.achievement?.title_fr ?? '' })
  if (activity?.kind === 'story') return t('village.did.story', { title: activity.story?.title_jp ?? '' })
  return t('village.did.session')
}

// The reactions of an activity, one entry per reaction of the catalogue: {id, sticker?, emoji?, count, mine}.
export function reactionRow(reactions = []) {
  const by = new Map(reactions.map((r) => [r.reaction, r]))
  return REACTIONS.map((r) => ({ ...r, count: by.get(r.id)?.count ?? 0, mine: by.get(r.id)?.mine ?? false }))
}

// The village's ground: where each of the first `n` learners stands, in percent of the scene
// (two rows on the paving, the nearer one lower and in front).
export function standingSpots(n) {
  const spots = []
  const back = Math.min(n, 4)
  const front = Math.min(Math.max(n - back, 0), 4)
  const row = (count, top, z) => {
    for (let i = 0; i < count; i += 1) spots.push({ left: ((i + 1) / (count + 1)) * 100, top, z })
  }
  row(back, 69, 1)
  // The front row stands in the gaps of the back one, so nobody hides behind the one in front.
  const gaps = []
  for (let i = 0; i <= back; i += 1) gaps.push(((i + 0.5) / (back + 1)) * 100)
  const middle = gaps.slice(1, -1).length >= front ? gaps.slice(1, -1) : gaps
  const start = Math.floor((middle.length - front) / 2)
  for (let i = 0; i < front; i += 1) spots.push({ left: middle[start + i], top: 86, z: 2 })
  return spots
}

// Screen to remember with an idea: the "from" of the hash's query (#/village/idees?from=labo).
export function ideaScreen(hash = globalThis.location?.hash ?? '') {
  const q = hash.indexOf('?')
  if (q === -1) return 'village'
  const from = new URLSearchParams(hash.slice(q + 1)).get('from')
  return from && /^[a-zA-Z0-9_-]{1,40}$/.test(from) ? from : 'village'
}
