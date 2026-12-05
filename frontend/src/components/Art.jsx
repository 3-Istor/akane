import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { fitFrame, splitArt, stillCss } from '../lib/artLayers.js'
import { reducedMotion } from '../lib/motion.js'
import './Art.css'

// Our own illustrations (src/art/*.svg), loaded on demand.
const FILES = import.meta.glob('../art/*.svg', { query: '?raw', import: 'default' })
const cache = new Map()

function load(name) {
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
    load(name)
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

// The pieces of each living picture (lib/artLayers.js), split once per visit.
const models = new Map()
function buildLayers(doc, layers, moves) {
  const frag = doc.createDocumentFragment()
  for (const layer of layers) {
    if (layer.still) {
      const img = doc.createElement('img')
      img.className = 'art__piece'
      img.alt = ''
      img.draggable = false
      img.decoding = 'async'
      const { x, y, width, height } = layer.still.box
      Object.assign(img.style, { left: `${x}px`, top: `${y}px`, width: `${width}px`, height: `${height}px` })
      img.src = layer.still.src
      frag.appendChild(img)
    } else {
      const part = doc.createElement('div')
      part.className = 'art__part'
      if (layer.move.matrix) part.style.transform = layer.move.matrix
      const move = doc.createElement('div')
      move.className = 'art__move'
      move.style.transformOrigin = `${layer.move.origin[0]}px ${layer.move.origin[1]}px`
      if (layer.move.web) moves.push([move, layer.move.web])
      move.appendChild(buildLayers(doc, layer.move.layers, moves))
      part.appendChild(move)
      frag.appendChild(part)
    }
  }
  return frag
}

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
    try {
      model = splitArt(svg, css, { once, vars: bandana ? { '--bandana': bandana } : {} })
    } catch {
      model = null // a picture we cannot split stays still
    }
    models.set(key, model)
  }
  if (!model) return () => {}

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
  root.appendChild(buildLayers(doc, model.layers, moves))
  stage.appendChild(root)
  clip.appendChild(stage)
  if (getComputedStyle(host).position === 'static') host.style.position = 'relative'
  host.appendChild(clip)

  const place = () => {
    // Where the still picture is drawn in its host (an <svg> has no offsetLeft): in layout pixels, so a scaled
    // ancestor (a View Transition, a zoom) does not change the result.
    const box = svg.getBoundingClientRect()
    const hb = host.getBoundingClientRect()
    const k = hb.width ? host.offsetWidth / hb.width : 1
    const width = box.width * k
    const height = box.height * k
    const fit = fitFrame(width, height, frame.width, frame.height)
    if (!fit) return
    Object.assign(clip.style, {
      left: `${(box.left - hb.left) * k - host.clientLeft}px`,
      top: `${(box.top - hb.top) * k - host.clientTop}px`,
      width: `${width}px`,
      height: `${height}px`,
    })
    stage.style.transform = `translate(${fit.x}px,${fit.y}px) scale(${fit.s})`
  }
  place()
  const ro = new ResizeObserver(place)
  ro.observe(svg)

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

  // The still picture stays until every piece is ready, so nothing blinks out; a piece that cannot be drawn keeps the
  // still picture for good.
  let tick = 0
  const ready = (img) =>
    img.decode
      ? img.decode()
      : img.complete
        ? Promise.resolve()
        : new Promise((ok, ko) => Object.assign(img, { onload: ok, onerror: ko }))
  const imgs = [...clip.querySelectorAll('img')]
  Promise.all(imgs.map(ready)).then(() => {
    if (!live) return
    host.classList.add('art--alive')
    tick = requestAnimationFrame(() => {
      if (!live) return
      try {
        for (const [el, web] of moves) anims.push(el.animate(web.frames, web.options))
      } catch {
        // keyframes this browser cannot play: the still picture comes back
        for (const a of anims) a.cancel()
        anims = []
        host.classList.remove('art--alive')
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

// `still`: drawn once, never moving (lists, grids, small repeated pictures). Otherwise the picture lives: its own loops
// play on the compositor, paused out of sight, still under reduced motion.
// `once`: one-shot moves (hop, sparkle, stamp) play a single time instead of looping.
// `decorative`: hidden from screen readers when the text around already says it.
// `tint`: the value of --bandana around a living avatar, so the picture is split again when it changes.
export default function Art({ name, className = '', once = false, decorative = false, viewBox, label, still = false, tint }) {
  const raw = useArt(name)
  const host = useRef(null)
  let svg = raw ? raw.replace(/<style>[\s\S]*?<\/style>/, (s) => `<style>${stillCss(s.slice(7, -8))}</style>`) : ''
  if (svg && viewBox) svg = svg.replace(/viewBox="[^"]*"/, `viewBox="${viewBox}"`)
  if (svg && decorative) svg = svg.replace('role="img"', 'aria-hidden="true" focusable="false"').replace(/ aria-label="[^"]*"/, '')
  if (svg && label) svg = svg.replace(/aria-label="[^"]*"/, `aria-label="${label.replace(/"/g, '&quot;')}"`)
  const classes = ['art', className].filter(Boolean).join(' ')

  useLayoutEffect(() => {
    if (still || !raw || !host.current || reducedMotion()) return undefined
    return bringToLife(host.current, { name, css: styleOf(raw), once, viewBox })
  }, [svg, still, once, name, viewBox, raw, tint])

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
