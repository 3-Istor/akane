// Le monde: light, hops, camera and the season's particles as numbers. Pure, tested in motion.test.js; the engine
// (engine.js) only applies them. Durations follow docs/superpowers/specs/2026-12-05-mouvement.md.

export const SPEED = 4 // tiles a second
export const HOP_HEIGHT = 5 // world px
export const HOP_PX = 32 // one hop a tile (about 250 ms at 4 tiles/s)
export const TURN_MS = 120 // the paper card turning over
export const CAMERA_LERP = 0.12 // per 60 fps frame

// The light of the hour, as in the Home shrine (tools/art/scenes.py): a tint over the drawings (matin golden, jour
// neutral, soir orange, nuit blue and dim), actors a little less (they stay readable, as if lit by the lanterns),
// the lanterns' halos (alpha, 0 by day), and the vignette.
export const LIGHT = {
  matin: { scene: 0xfff0dc, actors: 0xfff6ea, halo: 0, vignette: 0.16, mist: 0.55 },
  jour: { scene: 0xffffff, actors: 0xffffff, halo: 0, vignette: 0.12, mist: 0 },
  soir: { scene: 0xf2c4a6, actors: 0xf8dcc8, halo: 0.42, vignette: 0.24, mist: 0.15 },
  nuit: { scene: 0x7a86b4, actors: 0xa8b2d4, halo: 0.7, vignette: 0.4, mist: 0 },
}

export function light(daypart) {
  return LIGHT[daypart] ?? LIGHT.jour
}

// The vertical offset (negative is up) and squash of a hop, from the distance walked since the walk started.
// One arc a tile; landing squashes a little (scaleY 0.92, scaleX 1.06) for the last eighth of the arc.
export function hop(distance, height = HOP_HEIGHT) {
  const phase = (distance % HOP_PX) / HOP_PX
  const lift = Math.sin(Math.PI * phase)
  const land = phase > 0.875 ? (phase - 0.875) / 0.125 : 0
  const squash = Math.sin(Math.PI * land)
  return { y: -height * lift, sx: 1 + 0.06 * squash, sy: 1 - 0.08 * squash, shadow: 1 - 0.28 * lift }
}

// The horizontal scale while turning toward `target` (1 or -1) from `from`, t in [0, 1]: through 0 like a card.
export function turn(from, target, t) {
  const k = Math.min(1, Math.max(0, t))
  return from + (target - from) * k
}

// The camera's next centre: eased toward the target, frame-rate independent; `jump` for reduced motion.
export function follow(current, target, dtMs, jump = false) {
  if (jump) return target
  const k = 1 - Math.pow(1 - CAMERA_LERP, dtMs / (1000 / 60))
  return current + (target - current) * k
}

// The camera centre kept inside the zone; a zone smaller than the view is centred.
export function clampCamera(center, view, size) {
  if (view >= size) return size / 2
  return Math.min(size - view / 2, Math.max(view / 2, center))
}

// Zoom levels: 'proche' shows about 11 tiles across (capped on large screens), 'large' the whole zone's width.
export function zoomFor(level, screenW, screenH, zoneW, zoneH) {
  if (level === 'large') return Math.max(0.4, Math.min(screenW / zoneW, 1.2))
  return Math.min(2.2, Math.max(1, screenW / (11 * 32)), Math.max(1, screenH / (9 * 32)))
}

// The season's particles: kind, how many (at most 60, none under reduced motion), and their motion.
export function particles(season, daypart, { reduced = false, economy = false } = {}) {
  if (reduced) return { kind: 'none', count: 0 }
  const night = daypart === 'nuit' || daypart === 'soir'
  let spec
  if (season === 'hiver') spec = { kind: 'snow', count: 56, fall: [14, 30], sway: 10, colors: [0xffffff, 0xf2f6fa] }
  else if (season === 'printemps') spec = { kind: 'petal', count: 26, fall: [12, 22], sway: 26, colors: [0xf4b6c2, 0xf9dbe2, 0xee9fb0] }
  else if (season === 'automne') spec = { kind: 'leaf', count: 18, fall: [16, 26], sway: 30, colors: [0xc63a22, 0xe2632f, 0xe98a3a, 0xb8301c] }
  else if (night) spec = { kind: 'firefly', count: 22, fall: [-4, 4], sway: 14, colors: [0xfff3a0] }
  else spec = { kind: 'mote', count: 12, fall: [-3, 5], sway: 16, colors: [0xfffbe6] }
  return economy ? { ...spec, count: Math.ceil(spec.count / 2) } : spec
}

// Economy mode (monde.md 12.3): three seconds in a row under 40 fps. Feed it frame times; it says when to switch.
export function makeFpsWatch({ floor = 40, span = 3000 } = {}) {
  let below = 0
  let frames = 0
  let elapsed = 0
  let fps = 60
  return {
    frame(dtMs) {
      frames += 1
      elapsed += dtMs
      if (elapsed >= 500) {
        fps = (frames * 1000) / elapsed
        below = fps < floor ? below + elapsed : 0
        frames = 0
        elapsed = 0
      }
      return below >= span
    },
    get fps() {
      return fps
    },
  }
}

// A deterministic little random for decorations (same day, same snow).
export function seeded(seed) {
  let s = seed >>> 0 || 1
  return () => {
    s ^= s << 13
    s ^= s >>> 17
    s ^= s << 5
    return (s >>> 0) / 4294967296
  }
}

// The ground texture's resolution for a zone of w x h world px (see createEngine).
export function groundResolution(texRes, w, h, nav = globalThis.navigator) {
  const small = nav?.deviceMemory && nav.deviceMemory <= 4
  const [pixels, side] = small ? [3e6, 2048] : [6e6, 4096]
  return Math.max(1, Math.min(texRes, Math.sqrt(pixels / (w * h)), side / Math.max(w, h)))
}
