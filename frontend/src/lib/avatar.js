// The avatar, composed in the browser from layers: a background scene, the character (whose
// neck cloth takes the CSS variable --bandana) and one accessory placed at the character's anchor.
// Pure functions, tested in avatar.test.js.
import { t } from '../i18n/index.js'
import { daypart, sceneName, season } from './universe.js'

// The avatar box, in the units of avatar-<id>.svg and avatar-anchors.json.
export const BOX = { width: 200, height: 240 }

// Same colours as the server's catalogue (services/cosmetics.py BANDANAS); the catalogue's `hex`
// wins when it is there.
export const BANDANA_HEX = {
  vermillon: '#c63a22',
  indigo: '#1d2a4a',
  matcha: '#7a9a3a',
  sakura: '#e8a0b4',
  kaki: '#e0752d',
  fuji: '#8a6bb0',
  sumi: '#2b2b33',
  kin: '#c9a13b',
}

// Where each accessory sits (see src/art/README.md).
export const ACCESSORY_SLOT = {
  hachimaki: 'top',
  mugiwara: 'top',
  bonnet: 'top',
  sakura: 'top',
  momiji: 'top',
  megane: 'eyes',
  kitsune: 'eyes',
  sensu: 'hand',
  higasa: 'hand',
  chochin: 'hand',
  chawan: 'hand',
  ramen: 'hand',
}

const FALLBACK_CHARACTER = 'kon'

const pct = (value, total) => `${Math.round((value / total) * 100000) / 1000}%`

// {left, top, width} in percent of the 200x240 box: the accessory is as wide as the slot and its
// centre sits on the slot point (the caller adds translate(-50%, -50%)). An unknown character
// falls back to Kon's anchors; an unknown slot gives null.
export function accessoryStyle(anchors, charId, slot) {
  const own = anchors?.[charId] ?? anchors?.[FALLBACK_CHARACTER]
  const point = own?.[slot]
  if (!point) return null
  const [x, y, w] = point
  return { left: pct(x, BOX.width), top: pct(y, BOX.height), width: pct(w, BOX.width) }
}

export function bandanaHex(id, catalog) {
  const fromCatalog = catalog?.find?.((b) => b.id === id)?.hex
  return fromCatalog ?? BANDANA_HEX[id] ?? BANDANA_HEX.vermillon
}

// The scene drawn behind the avatar. `sanctuaire` follows the season and the hour, a season is
// shown by day, `nuit` is the current season at night.
export function backgroundScene(id, now = new Date()) {
  if (id === 'printemps' || id === 'ete' || id === 'automne' || id === 'hiver') return sceneName(id, 'jour')
  if (id === 'nuit') return sceneName(season(now), 'nuit')
  if (id === 'cuisine') return 'scene-cuisine'
  return sceneName(season(now), daypart(now))
}

// The part of the 1180x820 scene shown behind the avatar, same 5:6 shape as the box: at the shrine
// the torii and the sky, stopping short of Kon on the steps (he would stand behind every avatar);
// in the kitchen the calendar, the ladles and the steam, between the grandmother and Kon.
const CROPS = { 'scene-cuisine': '440 100 350 420' }
const SHRINE_CROP = '400 110 350 420'

export function sceneCrop(scene) {
  return CROPS[scene] ?? SHRINE_CROP
}

// One line per cosmetic an achievement unlocks: "Nouveau : chapeau de paille" / "New: straw hat".
// Common nouns (accessories, backgrounds) take a small letter after the colon; names keep theirs.
// The server sends the label in the request's language, in `label_fr`.
export function unlockLine(unlock) {
  const label = unlock?.label_fr ?? ''
  if (unlock?.kind === 'bandana') return t('unlock.bandana', { label })
  if (unlock?.kind === 'accessory' || unlock?.kind === 'background') {
    return t('unlock.thing', { label: `${label.charAt(0).toLowerCase()}${label.slice(1)}` })
  }
  return t('unlock.thing', { label })
}

// Achievement groups as sent by the server, in display order; headings in the dictionaries (group.<id>).
export const GROUPS = ['premiers-pas', 'mots', 'lectures', 'semaines', 'histoires', 'pieges', 'moments']

// [{group, title, items}] keeping the server's order inside a group; unknown groups go last.
export function groupAchievements(list = []) {
  const groups = new Map()
  for (const a of list) {
    if (!groups.has(a.group)) groups.set(a.group, [])
    groups.get(a.group).push(a)
  }
  const rank = (g) => (GROUPS.includes(g) ? GROUPS.indexOf(g) : GROUPS.length)
  return [...groups.entries()]
    .sort(([a], [b]) => rank(a) - rank(b))
    .map(([group, items]) => ({ group, title: GROUPS.includes(group) ? t(`group.${group}`) : group, items }))
}

// The profile body to send: an empty or blank nickname means "use the account name" (null).
export function profileBody(draft) {
  const nickname = (draft.nickname ?? '').trim()
  return {
    nickname: nickname === '' ? null : nickname,
    character: draft.character,
    bandana: draft.bandana,
    accessory: draft.accessory ?? null,
    background: draft.background,
  }
}

// Catalogue entries of the draft that are not unlocked yet: [{kind, id, label_fr, unlock_title_fr}].
const KINDS = [
  ['character', 'characters'],
  ['bandana', 'bandanas'],
  ['accessory', 'accessories'],
  ['background', 'backgrounds'],
]

export function lockedChoices(draft, catalog) {
  if (!catalog) return []
  const out = []
  for (const [kind, list] of KINDS) {
    const id = draft[kind]
    if (id == null) continue
    const entry = catalog[list]?.find((c) => c.id === id)
    if (entry && !entry.unlocked) out.push({ kind, ...entry })
  }
  return out
}

// Picker order: what can be worn first, then what is still locked, each in catalogue order.
export function unlockedFirst(entries = []) {
  return [...entries.filter((e) => e.unlocked), ...entries.filter((e) => !e.unlocked)]
}

// Message for a refused PUT /api/profile (422). The server says "Locked character: mike" or
// "Unknown accessory: x" for a cosmetic; anything else (validation list) is about the nickname.
export function profileSaveError(detail) {
  if (typeof detail === 'string' && /^(Locked|Unknown) /.test(detail)) return t('profile.lockedSave')
  if (JSON.stringify(detail ?? '').includes('cannot hold an @')) return t('profile.nicknameAt')
  return t('profile.badNickname')
}
