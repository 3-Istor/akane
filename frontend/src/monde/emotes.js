// Le monde, les voisins: the six fixed emotes (no free text in the world: to talk, la place), each a small paper tag
// drawn in kit.py's line, the same picture on the buttons (an <img>) and over the avatars (a texture of the engine).
// The server knows only their ids (services/presence.py EMOTES).

const INK = '#0f1830'
const PAPER = '#fffaf0'
const VERMILION = '#c63a22'

const tag = (inner) =>
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48" width="96" height="96">` +
  `<path d="M24 46 19 39h10z" fill="${PAPER}" stroke="${INK}" stroke-width="2.2" stroke-linejoin="round"/>` +
  `<rect x="4" y="4" width="40" height="36" rx="10" fill="${PAPER}" stroke="${INK}" stroke-width="2.4"/>` +
  `<path d="M19.5 38.6h9" stroke="${PAPER}" stroke-width="3"/>` +
  `<path d="M9 9.5q4-2.4 9-2.6" fill="none" stroke="#ffffff" stroke-width="2" stroke-linecap="round" opacity=".9"/>` +
  inner +
  `</svg>`

const DRAWINGS = {
  // A paw raised: the pad and four toes.
  wave:
    `<g fill="#f0b49c" stroke="${INK}" stroke-width="2" stroke-linejoin="round">` +
    `<path d="M15 27c0-5 4-8 9-8s9 3 9 8c0 4-3 6-5 6-2 0-2.5-1.4-4-1.4S22 33 20 33c-2 0-5-2-5-6z"/>` +
    `<ellipse cx="14" cy="19" rx="3" ry="3.6"/><ellipse cx="20" cy="13.5" rx="3" ry="3.8"/>` +
    `<ellipse cx="28" cy="13.5" rx="3" ry="3.8"/><ellipse cx="34" cy="19" rx="3" ry="3.6"/></g>` +
    `<path d="M38 10l3-2M39 14l3.5-.5" stroke="${VERMILION}" stroke-width="2" stroke-linecap="round"/>`,
  // おじぎ: a little figure bowing, its hands together.
  bow:
    `<circle cx="16" cy="17" r="5" fill="#f6dcc2" stroke="${INK}" stroke-width="2"/>` +
    `<path d="M14 13.5q2-3 5.5-1.2" fill="none" stroke="${INK}" stroke-width="2.4" stroke-linecap="round"/>` +
    `<path d="M20 20q8 1 13 7l-2 7h-6l1-5q-5-2-8-6z" fill="#3d5a8a" stroke="${INK}" stroke-width="2" stroke-linejoin="round"/>` +
    `<path d="M22 23l-2 6" stroke="${INK}" stroke-width="2" stroke-linecap="round"/>` +
    `<path d="M9 30h10M8 34h7" stroke="${VERMILION}" stroke-width="1.8" stroke-linecap="round" opacity=".7"/>`,
  // A paper heart.
  heart:
    `<path d="M24 34S11 26.5 11 18.5c0-4 3-7 6.6-7 2.8 0 5 1.6 6.4 4 1.4-2.4 3.6-4 6.4-4 3.6 0 6.6 3 6.6 7C37 26.5 24 34 24 34z" ` +
    `fill="${VERMILION}" stroke="${INK}" stroke-width="2.2" stroke-linejoin="round"/>` +
    `<path d="M15.5 17.5q.5-2.5 3-3" fill="none" stroke="#ffd9cc" stroke-width="2" stroke-linecap="round"/>`,
  // A laugh: eyes shut, mouth open.
  laugh:
    `<circle cx="24" cy="22" r="12" fill="#ffd98a" stroke="${INK}" stroke-width="2.2"/>` +
    `<path d="M17 19.5q2.5-3 5 0M26 19.5q2.5-3 5 0" fill="none" stroke="${INK}" stroke-width="2" stroke-linecap="round"/>` +
    `<path d="M17.5 24.5h13q-1 6.5-6.5 6.5t-6.5-6.5z" fill="${VERMILION}" stroke="${INK}" stroke-width="2" stroke-linejoin="round"/>` +
    `<path d="M38 12l3-3M39.5 17h4" stroke="${INK}" stroke-width="1.8" stroke-linecap="round"/>`,
  // Surprise: a big "!".
  surprise:
    `<path d="M21 9h6l-1.2 17h-3.6z" fill="${VERMILION}" stroke="${INK}" stroke-width="2" stroke-linejoin="round"/>` +
    `<circle cx="24" cy="32" r="3.4" fill="${VERMILION}" stroke="${INK}" stroke-width="2"/>` +
    `<path d="M11 14l4 3M37 14l-4 3M10 24h4M34 24h4" stroke="${INK}" stroke-width="1.8" stroke-linecap="round"/>`,
  // Sleepy: two z's drifting up.
  sleepy:
    `<path d="M10 22h10l-10 11h10" fill="none" stroke="#3d5a8a" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>` +
    `<path d="M26 11h8l-8 9h8" fill="none" stroke="#3d5a8a" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>` +
    `<circle cx="34" cy="31" r="2" fill="#3d5a8a"/>`,
}

export const EMOTES = Object.keys(DRAWINGS) // wave, bow, heart, laugh, surprise, sleepy
export const EMOTE_MS = 3000 // a bubble's life over a head

export const emoteSvg = (id) => (DRAWINGS[id] ? tag(DRAWINGS[id]) : null)
export const emoteUrl = (id) => {
  const svg = emoteSvg(id)
  return svg ? `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}` : null
}

// The scale and lift of a bubble `t` ms into its life: it pops up (a spring of paper), floats, and fades away.
export function emotePop(t, ms = EMOTE_MS, reduced = false) {
  if (t >= ms) return { scale: 0, y: 0, alpha: 0 }
  const fadeIn = reduced ? 1 : Math.min(1, t / 160)
  const fadeOut = Math.min(1, (ms - t) / 320)
  const alpha = Math.min(fadeIn, fadeOut)
  if (reduced) return { scale: 1, y: 0, alpha }
  const k = Math.min(1, t / 380)
  // easeOutBack: from nothing, past its size by about 10 %, then settled (a paper tag snapping open)
  const scale = 1 + 2.70158 * Math.pow(k - 1, 3) + 1.70158 * Math.pow(k - 1, 2)
  const y = -6 * (1 - Math.pow(1 - Math.min(1, t / 420), 3)) - 1.5 * Math.sin(t / 420)
  return { scale: Math.max(0.1, scale), y, alpha }
}
