// Living art at a low cost (docs/qualite-de-service.md, « Dessins vivants »).
//
// Our SVG illustrations (tools/art/) move inside themselves: CSS animations on SVG groups (a blink, a breath, a tail,
// a lantern's glow). Chrome cannot hand those to the compositor: every frame it repaints the whole picture and the
// box around it, on the main thread, and the page cannot pause an animated SVG drawn as an <img>. Here a picture is
// split, once, into still images (what does not move, painted once) and one small image per moving part, each in a
// plain HTML box that plays the part's own keyframes as a CSS transform or opacity: the compositor moves them, the
// main thread does nothing per frame, and the page pauses them when they are out of sight.
//
// The split keeps the painting order: the parts drawn under a moving part are one still image, the parts drawn over
// it another. A moving part inside another (an ear in the breathing body) moves with it, as in the picture.

// Elements that draw nothing themselves: kept in every piece so references (clip paths, gradients) still resolve.
const NONPAINT = new Set([
  'style',
  'defs',
  'clipPath',
  'mask',
  'linearGradient',
  'radialGradient',
  'pattern',
  'filter',
  'symbol',
  'marker',
  'title',
  'desc',
  'metadata',
])
// Elements whose children are drawn (a moving one is split further); any other moving element is drawn whole.
const CONTAINERS = new Set(['g', 'a', 'svg', 'switch'])
const DEFS = ['clipPath', 'mask', 'linearGradient', 'radialGradient', 'pattern', 'filter', 'symbol', 'marker']

// One-shot moves (`once`): played a single time, as .art--once does for inline art.
export const ONE_SHOT = /-(hop|sparkle|stamp|ink|tilt)$/

// ---------------------------------------------------------------- the picture's own CSS

// Splits the text of an SVG's <style> into its @keyframes blocks and its simple rules (`.class{decls}`).
export function parseArtStyle(css) {
  const keyframes = []
  const rules = new Map()
  let i = 0
  const block = (from) => {
    // from: index of '{'; returns the index after the matching '}'
    let depth = 0
    for (let j = from; j < css.length; j++) {
      if (css[j] === '{') depth++
      else if (css[j] === '}' && --depth === 0) return j + 1
    }
    return css.length
  }
  while (i < css.length) {
    const open = css.indexOf('{', i)
    if (open === -1) break
    const head = css.slice(i, open).trim()
    const end = block(open)
    if (head.startsWith('@keyframes')) keyframes.push(css.slice(i, end).trim())
    else if (!head.startsWith('@')) {
      const decls = declarations(css.slice(open + 1, end - 1))
      for (const sel of head.split(',')) {
        const m = /^\.([\w-]+)$/.exec(sel.trim())
        if (m && decls.animation) rules.set(m[1], decls)
      }
    }
    i = end
  }
  return { keyframes, rules }
}

// "a:b;c:d" -> {a: 'b', c: 'd'}
export function declarations(text = '') {
  const out = {}
  for (const part of text.split(';')) {
    const k = part.indexOf(':')
    if (k > 0) out[part.slice(0, k).trim()] = part.slice(k + 1).trim()
  }
  return out
}

// The style text without its animations (what is drawn as a still image).
export const stillCss = (css) => css.replace(/animation:[^;}"]*/g, 'animation:none')

// ---------------------------------------------------------------- CSS animation to Web Animation
//
// The moves are played with element.animate(), not CSS animations: a CSS animation fires `animationiteration` at
// each loop, and React listens to it at the root, so Chrome runs a main-thread frame (style of every animation) each
// time one of the picture's 30 loops comes round. A Web Animation fires no such event: the compositor plays it alone.

// "@keyframes n{0%,93%,100%{transform:scaleY(1)}96%{...}}" -> {name: 'n', frames: [{offset: 0, transform: ...}, ...]}
export function parseKeyframes(text) {
  const m = /^@keyframes\s+([\w-]+)\s*\{([\s\S]*)\}\s*$/.exec(text.trim())
  if (!m) return null
  const frames = []
  for (const [, sel, body] of m[2].matchAll(/([^{}]+)\{([^{}]*)\}/g)) {
    const decls = declarations(body)
    const props = {}
    for (const [k, v] of Object.entries(decls)) {
      if (k === 'animation-timing-function') props.easing = v
      else props[k.replace(/-([a-z])/g, (_, c) => c.toUpperCase())] = v
    }
    for (const one of sel.split(',')) {
      const t = one.trim()
      const offset = t === 'from' ? 0 : t === 'to' ? 1 : parseFloat(t) / 100
      if (Number.isFinite(offset)) frames.push({ offset, ...props })
    }
  }
  frames.sort((a, b) => a.offset - b.offset)
  return { name: m[1], frames }
}

const TIME = /^(-?[\d.]+)(m?s)$/
const EASINGS = /^(linear|ease|ease-in|ease-out|ease-in-out|step-start|step-end|cubic-bezier\(.*\)|steps\(.*\))$/
const DIRECTIONS = new Set(['normal', 'reverse', 'alternate', 'alternate-reverse'])
const FILLS = new Set(['none', 'forwards', 'backwards', 'both'])
const ms = (v) => {
  const m = TIME.exec(v)
  return m ? parseFloat(m[1]) * (m[2] === 's' ? 1000 : 1) : null
}

// The `animation` shorthand and its longhands -> {name, keyframe easing, options of element.animate()}.
export function animationTiming(decls) {
  const out = { name: null, easing: 'ease', duration: 0, delay: 0, iterations: 1, direction: 'normal', fill: 'none' }
  const tokens = (decls.animation ?? '').match(/[\w.%-]+\([^)]*\)|[^\s]+/g) ?? []
  let times = 0
  for (const tok of tokens) {
    const t = ms(tok)
    if (t !== null) {
      if (times++ === 0) out.duration = t
      else out.delay = t
    } else if (EASINGS.test(tok)) out.easing = tok
    else if (tok === 'infinite') out.iterations = Infinity
    else if (/^[\d.]+$/.test(tok)) out.iterations = parseFloat(tok)
    else if (DIRECTIONS.has(tok)) out.direction = tok
    else if (FILLS.has(tok)) out.fill = tok
    else if (tok !== 'running' && tok !== 'paused') out.name = tok
  }
  const long = {
    'animation-duration': (v) => (out.duration = ms(v) ?? out.duration),
    'animation-delay': (v) => (out.delay = ms(v) ?? out.delay),
    'animation-timing-function': (v) => (out.easing = v),
    'animation-iteration-count': (v) => (out.iterations = v === 'infinite' ? Infinity : parseFloat(v)),
    'animation-direction': (v) => (out.direction = v),
    'animation-fill-mode': (v) => (out.fill = v),
    'animation-name': (v) => (out.name = v),
  }
  for (const [k, v] of Object.entries(decls)) long[k]?.(v)
  return out
}

// Keyframes ready for element.animate(): CSS applies the timing function between each pair of keyframes, so it goes
// on every keyframe that has none of its own, and the animation as a whole runs linear.
export function webAnimation(decls, keyframesByName) {
  const timing = animationTiming(decls)
  const kf = keyframesByName.get(timing.name)
  if (!kf || !(timing.duration > 0)) return null
  const frames = kf.frames.map((f) => ({ easing: timing.easing, ...f }))
  const { duration, delay, iterations, direction, fill } = timing
  return { frames, options: { duration, delay, iterations, direction, fill, easing: 'linear' } }
}

// ---------------------------------------------------------------- geometry

// The point a part turns around, in its own coordinates, as CSS would place it: transform-box fill-box (the part's
// box) or view-box (the picture's frame, from the origin), percentages or user units.
export function originOf(decl = '', box, frame) {
  const parts = (decl || '0 0').trim().split(/\s+/)
  const words = { left: '0%', center: '50%', right: '100%', top: '0%', bottom: '100%' }
  const [xs, ys = '50%'] = parts.map((p) => words[p] ?? p)
  const ref = box ?? { x: 0, y: 0, width: frame.width, height: frame.height }
  const one = (v, start, size) => (v.endsWith('%') ? start + (parseFloat(v) / 100) * size : (box ? start : 0) + parseFloat(v))
  return [one(xs, ref.x, ref.width), one(ys, ref.y, ref.height)]
}

// Scale and offset that fit a frame in a box as an SVG does by default (xMidYMid meet).
export function fitFrame(boxW, boxH, w, h) {
  if (!(boxW > 0 && boxH > 0 && w > 0 && h > 0)) return null
  const s = Math.min(boxW / w, boxH / h)
  return { s, x: (boxW - w * s) / 2, y: (boxH - h * s) / 2 }
}

// The smallest box holding the four corners of `box` moved by the matrix m ({a..f}).
export function mapBox(m, box) {
  const pts = [
    [box.x, box.y],
    [box.x + box.width, box.y],
    [box.x, box.y + box.height],
    [box.x + box.width, box.y + box.height],
  ].map(([x, y]) => [m.a * x + m.c * y + m.e, m.b * x + m.d * y + m.f])
  const xs = pts.map((p) => p[0])
  const ys = pts.map((p) => p[1])
  const x = Math.min(...xs)
  const y = Math.min(...ys)
  return { x, y, width: Math.max(...xs) - x, height: Math.max(...ys) - y }
}

export function unionBox(boxes) {
  const real = boxes.filter((b) => b && b.width >= 0 && b.height >= 0)
  if (!real.length) return null
  const x = Math.min(...real.map((b) => b.x))
  const y = Math.min(...real.map((b) => b.y))
  return {
    x,
    y,
    width: Math.max(...real.map((b) => b.x + b.width)) - x,
    height: Math.max(...real.map((b) => b.y + b.height)) - y,
  }
}

// Room for strokes and soft edges around a box measured without them.
export function pad(box, frame) {
  const p = 6 + 0.04 * Math.max(box.width, box.height)
  const out = { x: box.x - p, y: box.y - p, width: box.width + 2 * p, height: box.height + 2 * p }
  if (!frame) return out
  // Never larger than needed: a still piece of the whole picture stops at its frame.
  const x = Math.max(out.x, frame.x)
  const y = Math.max(out.y, frame.y)
  return {
    x,
    y,
    width: Math.min(out.x + out.width, frame.x + frame.width) - x,
    height: Math.min(out.y + out.height, frame.y + frame.height) - y,
  }
}

const round = (n) => Math.round(n * 1000) / 1000
const matrixCss = (m) => `matrix(${[m.a, m.b, m.c, m.d, m.e, m.f].map(round).join(',')})`
const isIdentity = (m) => Math.abs(m.a - 1) + Math.abs(m.b) + Math.abs(m.c) + Math.abs(m.d - 1) + Math.abs(m.e) + Math.abs(m.f) < 1e-6

// ---------------------------------------------------------------- the split (in the browser, on a drawn SVG)

const escapeAttr = (s) => String(s).replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;')

function cssUrl(svgText) {
  return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svgText)}`
}

// Splits a drawn, still inline <svg> (animations off, in the page so it can be measured) into the pieces of a living
// picture. `css`: the picture's original <style> text; `vars`: CSS variables the picture reads from the page
// (`--bandana`), written into the pieces since an image does not inherit them; `once`: one-shot moves play once.
// Returns null when there is nothing to move.
//
// `sweeps` (offline, tools/art/flatten.py: « décor plat, calques vivants »): the box each moving part of the root
// sweeps over its whole animation, in the picture's units (a Map from element to box). The still elements of the root
// then sink as low as they can: an element goes under every moving part that never covers it, so the picture becomes
// one flat background and a few small pieces over the parts that do pass under them, the painting order kept wherever
// two things overlap. Elements and parts outside the frame are dropped. `raw`: pieces keep their SVG text
// (`svg`) instead of a data URL, for the offline rasteriser.
export function splitArt(svg, css, { vars = {}, once = false, frame: frameOverride, sweeps = null, raw = false } = {}) {
  const { keyframes, rules } = parseArtStyle(css)
  if (!rules.size) return null
  const byName = new Map(keyframes.map(parseKeyframes).filter(Boolean).map((k) => [k.name, k]))
  const selector = [...rules.keys()].map((c) => `.${c}`).join(',')
  const vb = svg.viewBox?.baseVal
  const frame = frameOverride ?? (vb && vb.width ? { x: vb.x, y: vb.y, width: vb.width, height: vb.height } : null)
  if (!frame) return null

  let style = stillCss(css)
  for (const [k, v] of Object.entries(vars)) {
    if (!v) continue
    style = style.replace(new RegExp(`var\\(${k}(,[^()]*(\\([^()]*\\))?[^()]*)?\\)`, 'g'), v)
  }
  const defs = DEFS.flatMap((tag) => [...svg.getElementsByTagName(tag)]).map((el) => el.outerHTML).join('')
  const head = `<style>${style}</style><defs>${defs}</defs>`

  const classOf = (el) => [...el.classList].find((c) => rules.has(c))
  const moving = new Set([...svg.querySelectorAll(selector)])
  // A container whose look would be lost by moving its part out of it (clip, mask, filter, opacity): the part stays
  // still, drawn with it.
  const blocks = (el) =>
    ['clip-path', 'mask', 'filter', 'opacity'].some((a) => el.hasAttribute(a)) || /clip-path|mask|filter|opacity/.test(el.getAttribute('style') ?? '')
  const holds = new Set()
  for (const el of moving) {
    for (let p = el.parentElement; p && p !== svg; p = p.parentElement) holds.add(p)
  }
  for (const el of [...moving]) {
    for (let p = el.parentElement; p && p !== svg; p = p.parentElement) {
      if (!moving.has(p) && blocks(p)) {
        moving.delete(el)
        break
      }
    }
  }
  if (!moving.size) return null

  const screen = (el) => el.getScreenCTM()
  const rel = (from, to) => screen(from).inverse().multiply(screen(to)) // `to`'s coordinates into `from`'s
  let pieces = 0

  // The items of a group in painting order: runs of still elements and moving parts.
  function items(group) {
    const out = []
    const walk = (parent) => {
      for (const child of parent.children) {
        if (NONPAINT.has(child.localName)) continue
        if (moving.has(child)) out.push({ move: child })
        else if (holds.has(child) && [...moving].some((m) => child.contains(m))) walk(child)
        else {
          const last = out[out.length - 1]
          if (last?.still) last.still.push(child)
          else out.push({ still: [child] })
        }
      }
    }
    walk(group)
    return out
  }

  // The markup of `group`'s content keeping only `keep` (and the containers on their way).
  function stillMarkup(group, keep) {
    const path = new Set()
    for (const el of keep) for (let p = el.parentElement; p && p !== group; p = p.parentElement) path.add(p)
    const copy = (parent) => {
      let s = ''
      for (const child of parent.children) {
        if (NONPAINT.has(child.localName)) {
          if (child.localName !== 'style') s += child.outerHTML
        } else if (keep.includes(child)) s += child.outerHTML
        else if (path.has(child)) s += openTag(child) + copy(child) + `</${child.localName}>`
      }
      return s
    }
    return copy(group)
  }

  // An element's opening tag, without its animation (class kept for the picture's other rules). `animated`: the
  // properties its keyframes animate, whose attributes the running animation overrides (and its own transform, which
  // the part's matrix already holds).
  function openTag(el, { dropMotion = false, animated = new Set() } = {}) {
    let s = `<${el.localName}`
    for (const { name, value } of el.attributes) {
      if (dropMotion && (name === 'transform' || animated.has(name))) continue
      if (dropMotion && name === 'style') {
        const kept = Object.entries(declarations(value)).filter(([k]) => !/^(animation|transform)/.test(k))
        if (kept.length) s += ` style="${escapeAttr(kept.map(([k, v]) => `${k}:${v}`).join(';'))}"`
        continue
      }
      if (dropMotion && name === 'id') continue
      s += ` ${name}="${escapeAttr(value)}"`
    }
    return s + '>'
  }

  function image(markup, box) {
    pieces++
    const svgText =
      `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${[box.x, box.y, box.width, box.height].map(round).join(' ')}"` +
      ` width="${round(box.width)}" height="${round(box.height)}">${head}${markup}</svg>`
    const at = { x: round(box.x), y: round(box.y), width: round(box.width), height: round(box.height) }
    return raw ? { svg: svgText, box: at } : { src: cssUrl(svgText), box: at }
  }

  // A group's layers in its own coordinates. `limit`: the frame of the whole picture (root group only).
  function layers(group, wrap = (m) => m, limit = null) {
    const out = []
    for (const item of items(group)) {
      if (item.still) {
        const boxes = item.still.map((el) => {
          try {
            return mapBox(rel(group, el), el.getBBox())
          } catch {
            return null // an element that draws nothing measurable (an empty group)
          }
        })
        const u = unionBox(boxes)
        if (!u || u.width <= 0 || u.height <= 0) continue
        const box = pad(u, limit)
        if (box.width <= 0 || box.height <= 0) continue
        out.push({ still: image(wrap(stillMarkup(group, item.still)), box) })
      } else {
        out.push({ move: part(group, item.move) })
      }
    }
    return out
  }

  function part(group, el) {
    const cls = classOf(el)
    const rule = rules.get(cls)
    const own = declarations(el.getAttribute('style') ?? '')
    const animation = { animation: rule.animation }
    for (const [k, v] of Object.entries(own)) if (k.startsWith('animation-')) animation[k] = v
    if (once && ONE_SHOT.test(cls)) Object.assign(animation, { 'animation-iteration-count': '1', 'animation-fill-mode': 'forwards' })
    const web = webAnimation(animation, byName)
    const animated = new Set((web?.frames ?? []).flatMap((f) => Object.keys(f)))
    // A CSS animation of transform replaces the element's own transform attribute: the part sits in its parent's
    // coordinates then; otherwise the attribute stays, in the part's matrix.
    const m = rel(group, animated.has('transform') ? el.parentElement : el)
    const bbox = el.getBBox()
    const box = (own['transform-box'] ?? rule['transform-box']) === 'fill-box' ? bbox : null
    const origin = originOf(own['transform-origin'] ?? rule['transform-origin'], box, frame)
    const open = openTag(el, { dropMotion: true, animated })
    const close = `</${el.localName}>`
    // A moving shape (a lantern's window, a wisp of steam) has no children to split: it is one image of its own.
    const shape = !CONTAINERS.has(el.localName)
    let inner = []
    if (shape) {
      const box = pad(bbox)
      if (box.width > 0 && box.height > 0) inner = [{ still: image(open + el.innerHTML + close, box) }]
    } else inner = layers(el, (markup) => open + markup + close)
    return {
      name: cls,
      matrix: isIdentity(m) ? null : matrixCss(m),
      origin: origin.map(round),
      web,
      layers: inner,
    }
  }

  // The root with its still elements sunk under the moving parts that never cover them (see `sweeps` above).
  function flatLayers() {
    const all = items(svg)
    const boxOf = (el) => {
      try {
        const b = pad(mapBox(rel(svg, el), el.getBBox()))
        return b.width > 0 && b.height > 0 ? b : null
      } catch {
        return null
      }
    }
    const moves = []
    const placed = [] // {el, box, layer}: layer j is drawn above moves[j - 1] and under moves[j]
    for (const item of all) {
      if (item.move) {
        const sweep = sweeps.get(item.move) ?? null
        if (sweep && !overlaps(sweep, frame)) continue // never seen in the frame
        moves.push({ el: item.move, sweep })
        continue
      }
      for (const el of item.still) {
        const box = boxOf(el)
        if (box && !overlaps(box, frame)) continue
        // Unmeasurable: kept where it was, over every part before it.
        let layer = box ? 0 : moves.length
        if (box) {
          moves.forEach((m, j) => {
            if (!m.sweep || overlaps(m.sweep, box)) layer = j + 1
          })
          for (const p of placed) if (p.layer > layer && (!p.box || overlaps(p.box, box))) layer = p.layer
        }
        placed.push({ el, box, layer })
      }
    }
    const out = []
    for (let j = 0; j <= moves.length; j++) {
      // A layer's elements in clusters that do not touch one another: one image each, so a few things spread over
      // the frame do not make a whole frame of transparent pixels. Clusters never overlap, so their order is free.
      for (const cluster of clusters(placed.filter((p) => p.layer === j))) {
        const u = unionBox(cluster.map((p) => p.box ?? frame))
        const box = u && pad(u, frame)
        if (box && box.width > 0 && box.height > 0) {
          out.push({ still: image(stillMarkup(svg, cluster.map((p) => p.el)), box) })
        }
      }
      if (j < moves.length) out.push({ move: part(svg, moves[j].el) })
    }
    return out
  }

  const root = sweeps ? flatLayers() : layers(svg, (m) => m, frame)
  return { frame, layers: root, pieces }
}

// Groups items {box} whose boxes overlap, directly or through others (an item without a box touches everything),
// each group in the items' order.
export function clusters(items) {
  const parent = items.map((_, i) => i)
  const find = (i) => (parent[i] === i ? i : (parent[i] = find(parent[i])))
  for (let i = 0; i < items.length; i++) {
    for (let k = 0; k < i; k++) {
      const a = items[i].box
      const b = items[k].box
      if (!a || !b || overlaps(a, b)) parent[find(i)] = find(k)
    }
  }
  const groups = new Map()
  items.forEach((item, i) => {
    const root = find(i)
    if (!groups.has(root)) groups.set(root, [])
    groups.get(root).push(item)
  })
  return [...groups.values()]
}

export function overlaps(a, b) {
  return a.x < b.x + b.width && b.x < a.x + a.width && a.y < b.y + b.height && b.y < a.y + a.height
}
