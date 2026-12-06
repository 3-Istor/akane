// Le monde's calls, kept out of api.js so they load with the world's chunk only.
import { request } from '../api.js'

// -> {locked: true} before the day's session, else {locked: false, version, zone, daypart, player, quests,
// inventory, flags, words, debug}; 403 when the Labo switch is off.
export const getMonde = () => request('GET', '/monde')
export const getMondeContent = () => request('GET', '/monde/content')
export const putPosition = (zone, x, y, facing) => request('PUT', '/monde/position', { zone, x, y, facing })
// -> {ok, reply: [line], answer, miss, next: step id | null, done, granted, rewards, inventory, offer, flags}
export const postStep = (quest, step, answer = null) =>
  request('POST', `/monde/quests/${encodeURIComponent(quest)}/steps/${encodeURIComponent(step)}`, { answer })
// The house's whole layout ([{id, x, y, rot}]); what is not in it goes back to the bag -> {room, pieces}
export const putHouse = (pieces) => request('PUT', '/monde/house', { pieces })
// The `monde` pack's new words met in a quest, to the reviews (three a day from tomorrow) -> {added, words}
export const postWords = (slugs) => request('POST', '/monde/words', { slugs })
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
