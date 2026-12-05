import { useEffect, useState } from 'react'
import './Art.css'

// Our own illustrations (src/art/*.svg), loaded on demand and inlined so their CSS animations run.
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

// `once`: one-shot moves (hop, sparkle, stamp) play a single time instead of looping.
// `decorative`: hidden from screen readers when the text around already says it.
export default function Art({ name, className = '', once = false, decorative = false, viewBox, label }) {
  let svg = useArt(name)
  if (svg && viewBox) svg = svg.replace(/viewBox="[^"]*"/, `viewBox="${viewBox}"`)
  if (svg && decorative) svg = svg.replace('role="img"', 'aria-hidden="true" focusable="false"').replace(/ aria-label="[^"]*"/, '')
  if (svg && label) svg = svg.replace(/aria-label="[^"]*"/, `aria-label="${label.replace(/"/g, '&quot;')}"`)
  const classes = ['art', once && 'art--once', className].filter(Boolean).join(' ')
  // The markup is our own static files, never user input.
  return <span className={classes} dangerouslySetInnerHTML={{ __html: svg }} />
}

// The same illustration as a plain image (data URL): no inline ids, drawn once. For decorative
// backdrops that need no CSS from the page, such as the scene behind an avatar.
const urls = new Map()

// `still`: without the picture's own loops (blink, breath). An animated SVG image repaints at every frame and cannot be
// paused from the page: over a large animated scene (the map of the districts) it costs about half the main thread
// of a mid Android.
export const stillSvg = (svg) => svg.replace(/animation:[^;}"]*/g, 'animation:none')

export function ArtImg({ name, viewBox, className = '', still = false }) {
  const svg = useArt(name)
  const key = `${name}|${viewBox ?? ''}|${still ? 1 : 0}`
  let url = urls.get(key)
  if (!url && svg) {
    let text = viewBox ? svg.replace(/viewBox="[^"]*"/, `viewBox="${viewBox}"`) : svg
    if (still) text = stillSvg(text)
    url = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(text)}`
    urls.set(key, url)
  }
  return <span className={`art ${className}`.trim()}>{url && <img src={url} alt="" draggable="false" />}</span>
}
