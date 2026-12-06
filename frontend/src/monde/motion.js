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
// The village's weather of the day (GET /api/monde `weather`, PR 5): rain falls in streaks, snow falls thicker.
export function particles(season, daypart, { reduced = false, economy = false, weather = 'clair' } = {}) {
  if (reduced) return { kind: 'none', count: 0 }
  const night = daypart === 'nuit' || daypart === 'soir'
  let spec
  if (weather === 'pluie') spec = { kind: 'rain', count: 60, fall: [520, 640], sway: 0, colors: [0xd6e4ec, 0xbcd0dc] }
  else if (weather === 'neige') spec = { kind: 'snow', count: 60, fall: [22, 40], sway: 14, colors: [0xffffff, 0xf2f6fa] }
  else if (season === 'hiver') spec = { kind: 'snow', count: 56, fall: [14, 30], sway: 10, colors: [0xffffff, 0xf2f6fa] }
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

// ---------------------------------------------------------------- the house (PR 3)

// Which atlas of the house a device takes: @3x where the drawing is shown sharper than 2 device px a world px,
// @2x on a phone with 4 GB or less (the texture caps of PR 2: half the GPU memory).
export function atlasScale(texRes, nav = globalThis.navigator) {
  const small = nav?.deviceMemory && nav.deviceMemory <= 4
  return !small && texRes > 2 ? 3 : 2
}

// A room is a diorama: its copper roof rises ROOM_ROOF world px above it, its stone footing ROOM_FOOT px below.
export const ROOM_ROOF = 60
export const ROOM_FOOT = 16
export const ROOM_HEADER = 72 // the screen's px under the header buttons

// A room is shown as wide as the screen allows (its walls to the edges), the roof and the footing above whatever
// sheet covers the bottom. A tall sheet may shrink it to 80 % of that width at most: beyond, the camera pans to
// what matters (roomCamera) rather than drawing a room too small to touch.
export function roomZoom(screenW, screenH, inset, zoneW, zoneH) {
  const wide = (screenW - 8) / zoneW
  const tall = (screenH - inset - ROOM_HEADER - 8) / (zoneH + ROOM_ROOF + ROOM_FOOT)
  const room = Math.min(wide, Math.max(tall, 0.8 * wide))
  return Math.max(0.6, Math.min(2.4, room))
}

// The camera's centre (world px) in a room. The free part of the screen lies between the header and the sheet.
// When the whole diorama fits there, it is centred in it; otherwise the focus (a world y: the ghost, the chalk, the
// avatar) is brought into the middle of it, without showing more than the diorama's own top or bottom.
export function roomCamera(screenW, screenH, inset, zoom, zoneW, zoneH, focusY = zoneH / 2) {
  const top = -ROOM_ROOF
  const size = zoneH + ROOM_ROOF + ROOM_FOOT
  const free = Math.max(1, screenH - inset - ROOM_HEADER) / zoom
  const centre = size <= free ? top + size / 2 : top + clampCamera(focusY - top, free, size)
  // The free part's middle is (inset - header) / 2 screen px below the screen's middle.
  return { x: zoneW / 2, y: centre + (inset - ROOM_HEADER) / 2 / zoom }
}

// Inside, the light of the hour is softer than outdoors (the walls keep the evening warm, the night less blue).
export const ROOM_LIGHT = {
  matin: { scene: 0xfff3e2, actors: 0xfff8ee, halo: 0.15, vignette: 0.18, mist: 0, shaft: 0xffe2a8, shaftAlpha: 0.22 },
  jour: { scene: 0xffffff, actors: 0xffffff, halo: 0, vignette: 0.14, mist: 0, shaft: 0xfff6dc, shaftAlpha: 0.16 },
  soir: { scene: 0xf6d4bc, actors: 0xfae2d0, halo: 0.55, vignette: 0.26, mist: 0, shaft: 0xffb27a, shaftAlpha: 0.18 },
  nuit: { scene: 0x9c9cc0, actors: 0xc4c2da, halo: 0.85, vignette: 0.36, mist: 0, shaft: 0xb8c8ff, shaftAlpha: 0.08 },
}
export const roomLight = (daypart) => ROOM_LIGHT[daypart] ?? ROOM_LIGHT.jour

// The sky in the window, top to bottom, and whether stars and the moon are out.
export const SKY = {
  matin: { stops: ['#f4b98e', '#fbe3c0'], stars: false },
  jour: { stops: ['#7fb8e0', '#d6ecf7'], stars: false },
  soir: { stops: ['#c9634a', '#f3b67c'], stars: false },
  nuit: { stops: ['#141c3a', '#2f3b66'], stars: true },
}
export const sky = (daypart) => SKY[daypart] ?? SKY.jour

// A wisp of steam over a cup, t in ms: rising 14 px over 2.4 s, swaying, fading in then out.
export function steam(t, phase = 0) {
  const k = ((t / 2400 + phase) % 1 + 1) % 1
  return { y: -14 * k, x: 2.2 * Math.sin(k * Math.PI * 2 + phase * 6), alpha: 0.55 * Math.sin(Math.PI * k), scale: 0.6 + 0.8 * k }
}

// La lisière (tools/art/monde/lisiere.py): the wood beyond the map, drawn behind an outdoor zone only on a screen in
// landscape (a PC, a tablet), where the view shows more than the zone; a phone in portrait never loads it.
export const LISIERE_TILE = 256 // world px, the side of its seamless tile
export const LISIERE_DIM = 0.6 // the wood is darker than the zone: scenery, never a place to walk
export function lisiereWanted(screenW, screenH, room = false) {
  return !room && screenW > screenH
}

// A colour (0xRRGGBB) times k, channel by channel: the light of the hour, dimmed for the wood.
export function dimColor(color, k) {
  const ch = (shift) => Math.round(((color >> shift) & 0xff) * k)
  return (ch(16) << 16) | (ch(8) << 8) | ch(0)
}

// The rectangle (world px) the wood must cover around the camera, a margin beyond the view on each side.
export const LISIERE_MARGIN = 32 // world px laid beyond the view on each side
export function lisiereRect(camX, camY, viewW, viewH, margin = LISIERE_MARGIN) {
  return { x: camX - viewW / 2 - margin, y: camY - viewH / 2 - margin, w: viewW + 2 * margin, h: viewH + 2 * margin }
}

// Whether a world point lies outside the zone: a touch there is on the scenery and walks nowhere.
export const outsideZone = (wx, wy, zoneW, zoneH) => wx < 0 || wy < 0 || wx >= zoneW || wy >= zoneH
