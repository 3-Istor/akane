// Le monde's calls, kept out of api.js so they load with the world's chunk only.
import { request } from '../api.js'

// -> {locked: true} before the day's session, else {locked: false, version, zone, player, quests}; 403 when the
// Labo switch is off.
export const getMonde = () => request('GET', '/monde')
export const getMondeContent = () => request('GET', '/monde/content')
export const putPosition = (zone, x, y, facing) => request('PUT', '/monde/position', { zone, x, y, facing })
// -> {ok, reply: [line], answer: option id | null, next: step id | null, done}
export const postStep = (quest, step, answer = null) =>
  request('POST', `/monde/quests/${encodeURIComponent(quest)}/steps/${encodeURIComponent(step)}`, { answer })
