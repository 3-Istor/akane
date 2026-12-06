// Le monde, PR 5 (« Le village entier »): the mist the retained words lift, the hours of the inhabitants and of the
// things that come and go (Paris time, as the server judges), the garlands lit by GET /api/map, the secrets one may
// touch. Pure functions, tested in village.test.js; the server decides everything that counts (the mist, the
// secrets, the requests of the day). Design: docs/superpowers/specs/2026-12-05-monde.md, PR 5.

export const PARIS = 'Europe/Paris'
const WEEKDAYS = { Mon: 'lun', Tue: 'mar', Wed: 'mer', Thu: 'jeu', Fri: 'ven', Sat: 'sam', Sun: 'dim' }
let clockFormat = null

// The clock of Paris at `now`: {hhmm: "12:05", mmdd: "12-07", weekday: "lun", month, hour}.
export function parisClock(now = new Date()) {
  clockFormat ??= new Intl.DateTimeFormat('en-GB', {
    timeZone: PARIS,
    hour: '2-digit',
    minute: '2-digit',
    month: '2-digit',
    day: '2-digit',
    weekday: 'short',
    hourCycle: 'h23',
  })
  const parts = Object.fromEntries(clockFormat.formatToParts(now).map((p) => [p.type, p.value]))
  const hour = Number(parts.hour) % 24
  return {
    hhmm: `${String(hour).padStart(2, '0')}:${parts.minute}`,
    mmdd: `${parts.month}-${parts.day}`,
    weekday: WEEKDAYS[parts.weekday] ?? 'lun',
    month: Number(parts.month),
    hour,
  }
}

// The same cuts as services/monde.py (daypart, season), on Paris time.
export const daypartAt = (hour) => (hour >= 5 && hour < 11 ? 'matin' : hour >= 11 && hour < 17 ? 'jour' : hour >= 17 && hour < 20 ? 'soir' : 'nuit')
export const seasonAt = (month) => (month >= 3 && month <= 5 ? 'printemps' : month >= 6 && month <= 8 ? 'ete' : month >= 9 && month <= 11 ? 'automne' : 'hiver')

// "HH:MM" in [start, end), wrapping over midnight when end comes first.
export function inHours(hhmm, [start, end]) {
  return start < end ? hhmm >= start && hhmm < end : hhmm >= start || hhmm < end
}

function inDates(mmdd, [start, end]) {
  return start <= end ? mmdd >= start && mmdd <= end : mmdd >= start || mmdd <= end
}

// A `when` that reads the clock and the sky only (an inhabitant's hours, a prop's season or weather). `sky` is
// {now, weather, fullMoon}: the weather and the full moon come from GET /api/monde.
export function clockHolds(when, sky = {}) {
  if (!when) return true
  const c = parisClock(sky.now ?? new Date())
  if (when.daypart_in && !when.daypart_in.includes(daypartAt(c.hour))) return false
  if (when.season_in && !when.season_in.includes(seasonAt(c.month))) return false
  if (when.date_between && !inDates(c.mmdd, when.date_between)) return false
  if (when.hours && !inHours(c.hhmm, when.hours)) return false
  if (when.weekday_in && !when.weekday_in.includes(c.weekday)) return false
  if (when.weather_in && !when.weather_in.includes(sky.weather)) return false
  if (when.full_moon != null && Boolean(sky.fullMoon) !== when.full_moon) return false
  return true
}

// The areas of a zone still under the mist, with what lifts it: [{id, x, y, w, h, opens_at, left, name_*}].
// `open` is GET /api/monde's areas[zone] ({id: {open, left}}); an area the state does not name stays open.
export function closedAreas(zone, open = {}) {
  return (zone?.areas ?? []).filter((a) => open[a.id] && !open[a.id].open).map((a) => ({ ...a, left: open[a.id].left }))
}

export const areaAt = (areas, x, y) => (areas ?? []).find((a) => x >= a.x && x < a.x + a.w && y >= a.y && y < a.y + a.h) ?? null

// The zone as one sees it now: the inhabitants at their hours and out of the mist, the props of the season or the
// weather, each mist's sign only while its area is closed, the snowman at its size of the day, and the mist itself.
export function zoneNow(zone, open, sky) {
  if (!zone) return zone
  const fog = closedAreas(zone, open)
  const props = (zone.props ?? [])
    .filter((p) => clockHolds(p.when, sky))
    .filter((p) => !p.fog || fog.some((a) => a.id === p.fog))
    .map((p) => (p.melt ? { ...p, scale: meltScale(p.melt, sky?.now) } : p))
  const npcs = (zone.npcs ?? []).filter((n) => clockHolds(n.when, sky) && !areaAt(fog, n.x, n.y))
  return { ...zone, props, npcs, fog }
}

// The snowman melts day by day between two dates ("MM-DD", over the new year): 1 the first day, 0.55 the last.
export function meltScale([start, end], now = new Date()) {
  const c = parisClock(now)
  const [m, d] = c.mmdd.split('-').map(Number)
  const day = (mm, dd) => (mm < 7 ? mm + 12 : mm) * 31 + dd // months after July count into the next year
  const [sm, sd] = start.split('-').map(Number)
  const [em, ed] = end.split('-').map(Number)
  const t = (day(m, d) - day(sm, sd)) / Math.max(1, day(em, ed) - day(sm, sd))
  return 1 - 0.45 * Math.min(1, Math.max(0, t))
}

// How many of a garland's `n` lanterns its district lights: its retained words over all its words (GET /api/map
// `counts.R` / `counts.total`), none when none is retained, all only when all are.
export function garlandLit(district, n) {
  const total = district?.counts?.total ?? 0
  const retained = district?.counts?.R ?? 0
  if (!total || !retained) return 0
  return Math.max(1, Math.min(n, Math.floor((n * retained) / total)))
}

// {prop id: lit} for the zone's garlands, from GET /api/map.
export function garlands(zone, map, lightsOf) {
  const byId = Object.fromEntries((map?.districts ?? []).map((d) => [d.id, d]))
  const out = {}
  for (const p of zone?.props ?? []) {
    if (p.district && byId[p.district]) out[p.id] = garlandLit(byId[p.district], lightsOf(p))
  }
  return out
}

// The secrets hidden in a touched prop or inhabitant of this zone (GET /api/monde/content `secrets`).
export function secretsOf(content, zoneId, target) {
  return (content?.secrets ?? []).filter(
    (s) => s.zone === zoneId && ((target?.kind === 'prop' && s.prop === target.id) || (target?.kind === 'npc' && s.npc === target.npc)),
  )
}

// The secrets of the places near a tile (the fireflies over the river, Suzu at midnight), to ask on arrival.
export function placeSecretsNear(content, zone, [x, y]) {
  return (content?.secrets ?? []).filter((s) => {
    if (s.zone !== zone?.id || !s.place) return false
    const place = zone.places?.find((p) => p.id === s.place)
    return place && Math.max(Math.abs(place.x - x), Math.abs(place.y - y)) <= s.radius
  })
}

// The secrets an emote may wake near the player (Shika bows back): those waiting for this emote, their inhabitant
// within reach.
export function emoteSecretsNear(content, zone, kind, [x, y]) {
  return (content?.secrets ?? []).filter((s) => {
    if (s.zone !== zone?.id || s.emote !== kind || !s.npc) return false
    const npc = zone.npcs?.find((n) => n.npc === s.npc)
    return npc && Math.max(Math.abs(npc.x - x), Math.abs(npc.y - y)) <= s.radius
  })
}

// The request of the day still to do: {quest, npc} or null (GET /api/monde `daily`).
export function dailyOpen(state, content) {
  const open = (state?.daily ?? []).find((d) => !d.done)
  const quest = open ? content?.quests?.[open.quest] : null
  return quest ? { quest, npc: content.npcs?.[quest.giver] ?? null } : null
}
