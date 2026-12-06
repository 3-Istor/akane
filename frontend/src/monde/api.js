// Le monde's calls, kept out of api.js so they load with the world's chunk only.
import { request } from '../api.js'

// -> {locked: true} before the day's session, else {locked: false, version, zone, daypart, player, quests,
// inventory, flags, words, debug}; 403 when the Labo switch is off.
export const getMonde = () => request('GET', '/monde')
export const getMondeContent = () => request('GET', '/monde/content')
export const putPosition = (zone, x, y, facing) => request('PUT', '/monde/position', { zone, x, y, facing })
// -> {ok, reply: [line], answer, miss, next: step id | null, done, granted, rewards, inventory, offer, flags}
// A `go` step's answer is where one stands, {zone, x, y}: the server takes it when it is reachable.
export const postStep = (quest, step, answer = null) =>
  request('POST', `/monde/quests/${encodeURIComponent(quest)}/steps/${encodeURIComponent(step)}`, { answer })
// The house's whole layout ([{id, x, y, rot}]); what is not in it goes back to the bag -> {room, pieces}
export const putHouse = (pieces) => request('PUT', '/monde/house', { pieces })
// The `monde` pack's new words met in a quest, to the reviews (three a day from tomorrow) -> {added, words}
export const postWords = (slugs) => request('POST', '/monde/words', { slugs })
// Les voisins (PR 4): the other travellers seen here in the last 90 s -> {zone, window, travellers: [{id, name,
// avatar, x, y, facing, emote, emote_at, house}]}; one of the six emotes; "Voyager discrètement" and the house open
// to visits ({hidden, house_public}); a house its owner opened, read only -> {owner, room, pieces}.
export const getPresence = (zone) => request('GET', `/monde/presence?zone=${encodeURIComponent(zone)}`)
export const postEmote = (emote) => request('POST', '/monde/emote', { emote })
export const getWorldSettings = () => request('GET', '/monde/settings')
export const patchWorldSettings = (body) => request('PATCH', '/monde/settings', body)
export const getHouseVisit = (id) => request('GET', `/monde/houses/${encodeURIComponent(id)}`)
// PR 5: a secret touched, asked where one stands -> {found: false} or {found: true, first, secret: {id, title_jp,
// title_fr, line, word, fact, said?}} (the server checks the hour of Paris, the place, the mist, an emote).
export const postSecret = (id, where) => request('POST', `/monde/secrets/${encodeURIComponent(id)}`, where ?? {})
// The dev server's --monde-debug only: an object in the bag (#/monde?give=<id>).
export const debugItem = (item) => request('POST', '/monde/debug/items', { item })

// The inhabitants' voices made by tools/voice/monde_voices.py: a Set of "<npc>/<key>", empty when there are none
// yet (then no line shows a ▶).
let voices = null
export function loadVoiceIndex(fetcher = globalThis.fetch) {
  if (!voices) {
    voices = Promise.resolve()
      .then(() => fetcher('/audio/monde/index.json', { cache: 'no-cache' }))
      .then((response) => {
        const type = response?.headers?.get?.('content-type') ?? ''
        if (!response?.ok || type.includes('text/html')) return new Set()
        return response.json().then((data) => {
          const index = new Set(Array.isArray(data?.lines) ? data.lines : [])
          index.credits = Array.isArray(data?.credits) ? data.credits : [] // shown in "Aller à…": they must stay visible
          return index
        })
      })
      .catch(() => new Set())
  }
  return voices
}
export const resetVoiceIndex = () => {
  voices = null
}
