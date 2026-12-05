// Le monde: the learner's avatar as a picture for the engine, composed as components/Avatar.jsx does (character,
// neck cloth in the bandana colour, accessory on its anchor), rasterized once per visit. The SVGs are the app's own
// (src/art/avatar-*.svg, acc-*.svg), loaded in their own chunks. Two frames: eyes open and eyes closed (blink).
import anchors from '../art/avatar-anchors.json'
import { ACCESSORY_SLOT, BOX } from '../lib/avatar.js'

const CHARACTERS = import.meta.glob('../art/avatar-*.svg', { query: '?raw', import: 'default' })
const ACCESSORIES = import.meta.glob('../art/acc-*.svg', { query: '?raw', import: 'default' })

const INK = [0x0f, 0x18, 0x30]

// The neck cloth's fold: 70 % of the colour, 30 % ink (the CSS color-mix of the SVGs).
export function shade(hex) {
  const n = parseInt(String(hex).replace('#', ''), 16)
  if (!Number.isFinite(n)) return '#97291a'
  const rgb = [(n >> 16) & 255, (n >> 8) & 255, n & 255].map((c, i) => Math.round(c * 0.7 + INK[i] * 0.3))
  return `#${rgb.map((c) => c.toString(16).padStart(2, '0')).join('')}`
}

// The avatar's SVG text made still and standalone: the bandana colour written in, animations off, its own floor
// shadow taken out (the engine draws one that stretches with the hop), and with `blink` the eyes closed.
export function stillSvg(raw, hex, { blink = false } = {}) {
  let svg = String(raw)
    .replace(/color-mix\(in srgb,var\(--bandana,#[0-9a-fA-F]{6}\) 70%,#0f1830\)/g, shade(hex))
    .replace(/var\(--bandana,#[0-9a-fA-F]{6}\)/g, hex)
    .replace(/animation:[^;}]+;?/g, '')
    .replace(/<ellipse cx="[\d.]+" cy="2[23]\d(?:\.\d+)?" rx="[\d.]+" ry="[\d.]+" fill="#0f1830" opacity="\.1\d"\/>/, '')
  if (blink) {
    const cls = /\.(akane-[a-z0-9-]+-blink)\{/.exec(svg)?.[1]
    if (cls) svg = svg.replace('</style>', `.${cls}{transform:scaleY(.1)}</style>`)
  }
  return svg.replace('<svg ', `<svg width="${BOX.width}" height="${BOX.height}" `)
}

function image(svg) {
  return new Promise((resolve, reject) => {
    const img = new Image()
    img.onload = () => resolve(img)
    img.onerror = reject
    img.src = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`
  })
}

const viewBoxOf = (svg) => (/viewBox="([^"]+)"/.exec(svg)?.[1] ?? '0 0 100 100').split(/\s+/).map(Number)

// Two canvases {open, closed}, `scale` times the 200x240 avatar box.
export async function avatarCanvases({ character = 'kon', hex = '#c63a22', accessory = null }, scale = 0.6) {
  const load = CHARACTERS[`../art/avatar-${character}.svg`] ?? CHARACTERS['../art/avatar-kon.svg']
  const raw = await load()
  const slot = accessory ? ACCESSORY_SLOT[accessory] : null
  const accLoad = slot ? ACCESSORIES[`../art/acc-${accessory}.svg`] : null
  const accRaw = accLoad ? await accLoad() : null
  const point = slot ? (anchors[character] ?? anchors.kon)?.[slot] : null
  const [accImg, ...bodies] = await Promise.all([
    accRaw ? image(accRaw.replace('<svg ', '<svg width="400" height="400" ')) : null,
    image(stillSvg(raw, hex)),
    image(stillSvg(raw, hex, { blink: true })),
  ])
  const draw = (body) => {
    const canvas = document.createElement('canvas')
    canvas.width = Math.round(BOX.width * scale)
    canvas.height = Math.round(BOX.height * scale)
    const ctx = canvas.getContext('2d')
    ctx.drawImage(body, 0, 0, canvas.width, canvas.height)
    if (accImg && point) {
      const [, , vw, vh] = viewBoxOf(accRaw)
      const [x, y, w] = point
      const width = w * scale
      const height = (width * vh) / vw
      ctx.drawImage(accImg, x * scale - width / 2, y * scale - height / 2, width, height)
    }
    return canvas
  }
  return { open: draw(bodies[0]), closed: draw(bodies[1]) }
}
