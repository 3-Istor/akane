import { useEffect, useRef, useState } from 'react'
import { fitFrame, splitArt, stillCss } from '../lib/artLayers.js'
import { reducedMotion } from '../lib/motion.js'
import './Art.css'

// Our own illustrations (src/art/*.svg), loaded on demand.
const FILES = import.meta.glob('../art/*.svg', { query: '?raw', import: 'default' })
const cache = new Map()

// The SVG of a picture, from its own chunk (rejects when the chunk cannot be fetched: offline before it was kept).
export function loadArt(name) {
  const key = `../art/${name}.svg`
  if (cache.has(key)) return Promise.resolve(cache.get(key))
  const loader = FILES[key]
  if (!loader) return Promise.reject(new Error(`unknown art: ${name}`))
  return loader().then((svg) => {
    cache.set(key, svg)
    return svg
  })
}

export function useArt(name) {
  const key = `../art/${name}.svg`
  const [svg, setSvg] = useState(() => cache.get(key) ?? '')
  useEffect(() => {
    let ignore = false
    if (cache.has(key)) {
      setSvg(cache.get(key))
      return
    }
    loadArt(name)
      .then((text) => !ignore && setSvg(text))
      .catch(() => {}) // A missing picture leaves its frame empty; the screen still works.
    return () => {
      ignore = true
    }
  }, [name, key])
  return svg
}

// The picture without its own loops (blink, breath, sway): drawn once, never repainted. An SVG that animates inside
// itself repaints the whole picture and its box at every frame on the main thread, and cannot be paused from the page.
export const stillSvg = (svg) => svg.replace(/animation:[^;}"]*/g, 'animation:none')
const styleOf = (svg) => /<style>([\s\S]*?)<\/style>/.exec(svg)?.[1] ?? ''

// A measure in the page's performance timeline (QoS tests and the console read it); never in the way.
function mark(label, start) {
  try {
    performance.measure(label, { start, end: performance.now() })
  } catch {
    // an old browser: no measure
  }
}

// The pieces of each living picture (lib/artLayers.js), split once per visit.
const models = new Map()

// A still piece: its own image (a data URL made in the page), or a region of a pre-rendered atlas (the flat scenes,
// `atlas` = {url, density, size}): a box painting that region of the atlas, scaled exactly to the piece's box.
function buildLayers(doc, layers, moves, atlas) {
  const frag = doc.createDocumentFragment()
  for (const layer of layers) {
    if (layer.still) {
      const { x, y, width, height } = layer.still.box
      const box = { left: `${x}px`, top: `${y}px`, width: `${width}px`, height: `${height}px` }
      const at = atlas && layer.still.at?.[atlas.density]
      if (at) {
        const piece = doc.createElement('div')
        piece.className = 'art__piece'
        const sx = at[2] / width
        const sy = at[3] / height
        Object.assign(piece.style, box, {
          backgroundImage: `url("${atlas.url}")`,
          backgroundSize: `${atlas.size[0] / sx}px ${atlas.size[1] / sy}px`,
          backgroundPosition: `${-at[0] / sx}px ${-at[1] / sy}px`,
        })
        frag.appendChild(piece)
      } else if (layer.still.src) {
        const img = doc.createElement('img')
        img.className = 'art__piece'
        img.alt = ''
        img.draggable = false
        img.decoding = 'async'
        Object.assign(img.style, box)
        img.src = layer.still.src
        frag.appendChild(img)
      }
    } else {
      const part = doc.createElement('div')
      part.className = 'art__part'
      if (layer.move.matrix) part.style.transform = layer.move.matrix
      const move = doc.createElement('div')
      move.className = 'art__move'
      move.style.transformOrigin = `${layer.move.origin[0]}px ${layer.move.origin[1]}px`
      if (layer.move.web) moves.push([move, layer.move.web])
      move.appendChild(buildLayers(doc, layer.move.layers, moves, atlas))
      part.appendChild(move)
      frag.appendChild(part)
    }
  }
  return frag
}

// Draws a split picture (`model`: frame and layers) in `host`, over the box `target()` gives (in the host's layout
// pixels), and plays its moves on the compositor once `ready` resolves (every image decoded), paused out of sight or
// while the page is hidden; `still`: no move at all (reduced motion). `onAlive` runs when the pieces are shown.
// `positioned`: the host is known to be positioned (no style read).
// Returns the cleanup.
export function mountModel(host, model, { target, observe, ready, atlas, still = false, positioned = false, lazyPlace = false, onAlive = () => {}, onDead = () => {} }) {
  const doc = host.ownerDocument
  const clip = doc.createElement('span')
  clip.className = 'art__clip'
  clip.setAttribute('aria-hidden', 'true')
  const stage = doc.createElement('div')
  stage.className = 'art__stage'
  const { frame } = model
  Object.assign(stage.style, { width: `${frame.width}px`, height: `${frame.height}px` })
  const root = doc.createElement('div')
  root.className = 'art__part'
  root.style.transform = `translate(${-frame.x}px,${-frame.y}px)`
  const moves = []
  root.appendChild(buildLayers(doc, model.layers, moves, atlas))
  stage.appendChild(root)
  clip.appendChild(stage)
  if (!positioned && getComputedStyle(host).position === 'static') host.style.position = 'relative'
  host.appendChild(clip)

  const place = () => {
    const box = target()
    const fit = box && fitFrame(box.width, box.height, frame.width, frame.height)
    if (!fit) return
    Object.assign(clip.style, { left: `${box.left}px`, top: `${box.top}px`, width: `${box.width}px`, height: `${box.height}px` })
    stage.style.transform = `translate(${fit.x}px,${fit.y}px) scale(${fit.s})`
  }
  // `lazyPlace`: placed by the observer's first call, after the frame's layout and before its paint, rather than now
  // (reading the box now would lay out the whole new screen inside a move's render: Fluidité, troisième passe).
  if (!lazyPlace) place()
  const ro = new ResizeObserver(place)
  ro.observe(observe)

  // The moves start once the pieces are shown (an animation started on a hidden element stays on the main thread in
  // Chrome), and pause while the picture is out of sight or the page hidden.
  let live = true
  let anims = []
  let visible = true
  const win = doc.defaultView
  const apply = () => {
    const run = visible && doc.visibilityState !== 'hidden'
    for (const a of anims) {
      if (run && a.playState === 'paused') a.play()
      else if (!run && a.playState === 'running') a.pause()
    }
  }
  const io = typeof win.IntersectionObserver === 'function' ? new win.IntersectionObserver(([e]) => {
    visible = e?.isIntersecting ?? true
    apply()
  }) : null
  io?.observe(host)
  doc.addEventListener('visibilitychange', apply)

  let tick = 0
  ready(clip).then(() => {
    if (!live) return
    onAlive()
    host.classList.add('art--alive')
    if (still) return
    tick = requestAnimationFrame(() => {
      if (!live) return
      try {
        for (const [el, web] of moves) anims.push(el.animate(web.frames, web.options))
      } catch {
        // keyframes this browser cannot play: the still picture comes back
        for (const a of anims) a.cancel()
        anims = []
        host.classList.remove('art--alive')
        onDead()
        return
      }
      apply()
    })
  }, () => {})
  return () => {
    live = false
    cancelAnimationFrame(tick)
    for (const a of anims) a.cancel()
    ro.disconnect()
    io?.disconnect()
    doc.removeEventListener('visibilitychange', apply)
    clip.remove()
    host.classList.remove('art--alive')
  }
}

const decodeImg = (img) =>
  img.decode
    ? img.decode()
    : img.complete
      ? Promise.resolve()
      : new Promise((ok, ko) => Object.assign(img, { onload: ok, onerror: ko }))

// Turns a still inline picture into its living version: still images painted once and the moving parts in boxes of
// their own that the compositor moves (transform, opacity). Paused out of sight or while the page is hidden (motion.js);
// never under reduced motion. Returns the cleanup.
function bringToLife(host, { name, css, once, viewBox }) {
  const svg = host.querySelector(':scope > svg')
  if (!svg || typeof ResizeObserver !== 'function' || typeof svg.getBBox !== 'function' || typeof svg.animate !== 'function') {
    return () => {}
  }
  const bandana = css.includes('var(--bandana') ? getComputedStyle(host).getPropertyValue('--bandana').trim() : ''
  const key = `${name}|${viewBox ?? ''}|${once ? 1 : 0}|${bandana}`
  let model = models.get(key)
  if (model === undefined) {
    const t0 = performance.now()
    try {
      model = splitArt(svg, css, { once, vars: bandana ? { '--bandana': bandana } : {} })
    } catch {
      model = null // a picture we cannot split stays still
    }
    models.set(key, model)
    mark(`akane:split:${name}`, t0)
  }
  if (!model) return () => {}
  const t1 = performance.now()
  return mountModel(host, model, {
    observe: svg,
    // Where the still picture is drawn in its host (an <svg> has no offsetLeft): in layout pixels, so a scaled
    // ancestor (a View Transition, a zoom) does not change the result.
    target: () => {
      const box = svg.getBoundingClientRect()
      const hb = host.getBoundingClientRect()
      const k = hb.width ? host.offsetWidth / hb.width : 1
      return {
        left: (box.left - hb.left) * k - host.clientLeft,
        top: (box.top - hb.top) * k - host.clientTop,
        width: box.width * k,
        height: box.height * k,
      }
    },
    // The still picture stays until every piece is ready, so nothing blinks out; a piece that cannot be drawn keeps
    // the still picture for good.
    ready: (clip) => Promise.all([...clip.querySelectorAll('img')].map(decodeImg)),
    onAlive: () => mark(`akane:alive:${name}`, t1),
  })
}

// Waits for a quiet moment of the main thread (at most `timeout` ms), so splitting a picture never delays the first
// paint of a screen: the still picture is shown meanwhile.
export function whenIdle(fn, timeout = 600) {
  const w = globalThis.window
  if (typeof w?.requestIdleCallback === 'function') {
    const id = w.requestIdleCallback(fn, { timeout })
    return () => w.cancelIdleCallback(id)
  }
  const id = setTimeout(fn, 50)
  return () => clearTimeout(id)
}

// `still`: drawn once, never moving (lists, grids, small repeated pictures). Otherwise the picture lives: its own loops
// play on the compositor, paused out of sight, still under reduced motion.
// `once`: one-shot moves (hop, sparkle, stamp) play a single time instead of looping.
// `decorative`: hidden from screen readers when the text around already says it.
// `tint`: the value of --bandana around a living avatar, so the picture is split again when it changes.
// A still picture as an image (Fluidité, troisième passe): its SVG parsed once per page and shared by every copy
// (24 tellers of the stories, dozens of avatars in the village), instead of hundreds of inline nodes each to style and
// lay out inside a screen's first frame. `vars`: the page's CSS variables it reads (an avatar's --bandana), written
// into the picture since an image does not inherit them. -> a data URL, or null while the SVG is not loaded.
const stillUrls = new Map()
export function stillUrl(raw, { name, viewBox, vars }) {
  const key = `${name}|${viewBox ?? ''}|${vars ? JSON.stringify(vars) : ''}`
  let url = stillUrls.get(key)
  if (!url) {
    let text = raw.replace(/<style>[\s\S]*?<\/style>/, (st) => `<style>${stillCss(st.slice(7, -8))}</style>`)
    if (viewBox) text = text.replace(/viewBox="[^"]*"/, `viewBox="${viewBox}"`)
    for (const [k, v] of Object.entries(vars ?? {})) if (v) text = text.replaceAll(new RegExp(`var\\(${k}(,[^)]*)?\\)`, 'g'), v)
    url = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(stillSvg(text))}`
    stillUrls.set(key, url)
  }
  return url
}

const labelOf = (svg) => /aria-label="([^"]*)"/.exec(svg)?.[1] ?? ''

export default function Art({ name, className = '', once = false, decorative = false, viewBox, label, still = false, tint, vars }) {
  const raw = useArt(name)
  const host = useRef(null)
  const asImage = still && typeof document !== 'undefined'
  let svg = raw ? raw.replace(/<style>[\s\S]*?<\/style>/, (s) => `<style>${stillCss(s.slice(7, -8))}</style>`) : ''
  if (svg && viewBox) svg = svg.replace(/viewBox="[^"]*"/, `viewBox="${viewBox}"`)
  if (svg && decorative) svg = svg.replace('role="img"', 'aria-hidden="true" focusable="false"').replace(/ aria-label="[^"]*"/, '')
  if (svg && label) svg = svg.replace(/aria-label="[^"]*"/, `aria-label="${label.replace(/"/g, '&quot;')}"`)
  const classes = ['art', className].filter(Boolean).join(' ')

  // Split after the still picture is painted, in an idle moment (60 to 90 ms for a shrine scene at CPU x4: never on the
  // way of a screen's first paint).
  useEffect(() => {
    if (still || asImage || !raw || !host.current || reducedMotion()) return undefined
    const el = host.current
    let stop = () => {}
    const cancel = whenIdle(() => {
      stop = bringToLife(el, { name, css: styleOf(raw), once, viewBox })
    })
    return () => {
      cancel()
      stop()
    }
  }, [svg, still, once, name, viewBox, raw, tint])

  if (asImage) {
    const alt = decorative ? '' : (label ?? labelOf(raw))
    return (
      <span ref={host} className={classes} {...(decorative ? { 'aria-hidden': true } : {})}>
        {raw && <img src={stillUrl(raw, { name, viewBox, vars })} alt={alt} draggable="false" />}
      </span>
    )
  }
  // The markup is our own static files, never user input.
  return <span ref={host} className={classes} dangerouslySetInnerHTML={{ __html: svg }} />
}

// The same illustration as a plain image (data URL): no inline ids, drawn once. For decorative backdrops that need no
// CSS from the page, such as the scene behind an avatar. Always still: an SVG image that loops repaints at every frame
// and the page cannot pause it.
const urls = new Map()

export function ArtImg({ name, viewBox, className = '' }) {
  const svg = useArt(name)
  const key = `${name}|${viewBox ?? ''}`
  let url = urls.get(key)
  if (!url && svg) {
    const text = stillSvg(viewBox ? svg.replace(/viewBox="[^"]*"/, `viewBox="${viewBox}"`) : svg)
    url = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(text)}`
    urls.set(key, url)
  }
  return <span className={`art ${className}`.trim()}>{url && <img src={url} alt="" draggable="false" />}</span>
}
