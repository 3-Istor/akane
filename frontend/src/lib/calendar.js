// Le calendrier d'Akane: which backdrop and which living session button Home shows (design
// docs/superpowers/specs/2026-12-06-calendrier-design.md, "Rotation"). Pure functions over the `calendar` block of
// GET /api/home and the device's part of the day (lib/universe.js daypart). Read only by the lazy chunk of Home's
// decor (components/calendar/), never by Home itself: the main chunk stays as it was.

// The event whose decor shows: none with "Décor des fêtes" off.
export function decorEvent(calendar) {
  return calendar?.decor && calendar.event ? calendar.event : null
}

const NIGHT = new Set(['soir', 'nuit'])

// One of 'A' (nuit de lanternes), 'B' (asanoha et nuages d'or), 'C-<season>' (collines de papier), 'C-hanami',
// 'C-momiji'. A festival brings its own (B for New Year and the celebrations, A for the lantern nights); else the
// evening and the night are A, the day C of the sekki's season.
export function backdropKind(calendar, part) {
  if (!calendar) return null
  const event = decorEvent(calendar)
  if (event?.backdrop) return event.backdrop
  if (NIGHT.has(part)) return 'A'
  return `C-${calendar.season}`
}

// The backdrop's layers, back to front: tiles of tools/art/calendrier.py in /calendrier/fond/ (never precached).
export function backdropLayers(kind, eventId = null) {
  if (!kind) return []
  if (kind === 'A') {
    const layers = ['stars', 'garland', 'hills-nuit']
    return eventId === 'tanabata' ? ['stars', 'milky', 'hills-nuit'] : layers
  }
  if (kind === 'B') return ['asanoha', 'clouds', 'hills-nuit']
  const season = kind.slice(2)
  return [`sprinkle-${season}`, `hills-${season}`]
}

// The living session button: { kind, branch?, event? }. A festival's own (the suzu for New Year, Kon's mask for
// hatsu-uma, the taiko for setsubun and Children's Day, the floating lantern for tanabata and obon, the round window
// for tsukimi, the sun for the winter solstice, the branch of its flower for hanami, hinamatsuri, tsuyu and momiji);
// else the branch of the sekki by morning and day, the sun at evening, the round window at night.
export function buttonConcept(calendar, part) {
  if (!calendar) return null
  const event = decorEvent(calendar)
  if (event) return { kind: event.button, branch: event.branch ?? calendar.branch, event: event.id }
  if (part === 'soir') return { kind: 'sun', event: null }
  if (part === 'nuit') return { kind: 'window', event: null }
  return { kind: 'branch', branch: calendar.branch, event: null }
}

// What drifts down now and then (never a loop): petals in spring, a leaf in autumn, a snowflake in winter.
export function idleParticle(concept, season) {
  if (concept?.kind !== 'branch') return null
  if (['sakura', 'ume', 'momo'].includes(concept.branch)) return 'petal'
  if (concept.branch === 'momiji') return 'flower-momiji'
  if (season === 'hiver') return 'flower-snow'
  return null
}

// The sound of a tap on the button (lib/sfx.js; it stays silent when sounds are off).
export const TAP_SOUND = { branch: 'flip', sun: 'lantern', window: 'tap', lantern: 'lantern', suzu: 'suzu', taiko: 'taiko', mask: 'ema' }

// The done ceremony is played once a Paris day; after it, the done state is simply drawn.
const DONE_KEY = 'akane.calendar.done'
export function ceremonyDue(day, storage = globalThis.localStorage) {
  try {
    return storage?.getItem(DONE_KEY) !== day
  } catch {
    return false
  }
}
export function ceremonyPlayed(day, storage = globalThis.localStorage) {
  try {
    storage?.setItem(DONE_KEY, day)
  } catch {
    // private mode: it may play again, nothing worse
  }
}
