import { useEffect, useRef, useState } from 'react'
import { reducedMotion } from '../lib/motion.js'
import Art, { mountModel } from './Art.jsx'

// Décor plat, calques vivants (mouvement.md, section 7.2; docs/qualite-de-service.md): a shrine scene of Home drawn
// from what tools/art/flatten.py pre-rendered: one WebP atlas per density holding the flat background and every
// piece, and the layers (src/art/flat/<scene>.json). No SVG is drawn and nothing is measured in the page: the images
// are decoded off the main thread, the moves (mist, shide, lantern glow, leaves, Kon) are played by the compositor,
// paused out of sight and while the page is hidden, still under reduced motion. A scene without a flat version is
// drawn by <Art> as before.
const MODELS = import.meta.glob('../art/flat/*.json', { import: 'default' })
let atlases = null // the URLs of the atlases (flatAtlases.js), loaded with the first scene
let atlasUrls = null // once loaded
const loadAtlases = () =>
  (atlases ??= import('./flatAtlases.js').then((m) => {
    atlasUrls = m.ATLASES
    return m.ATLASES
  }))
const loaded = new Map()
const ready = new Map() // name -> the model once loaded: drawn at the first render

export const hasFlat = (name) => Boolean(MODELS[`../art/flat/${name}.json`])

// JSON has no Infinity: flatten.py writes an endless move's iterations as "Infinity".
export function endless(layers) {
  for (const layer of layers) {
    if (!layer.move) continue
    const options = layer.move.web?.options
    if (options?.iterations === 'Infinity') options.iterations = Infinity
    endless(layer.move.layers)
  }
  return layers
}

function loadModel(name) {
  if (!loaded.has(name)) {
    loaded.set(name, MODELS[`../art/flat/${name}.json`]().then((m) => {
      const model = { ...m, layers: endless(structuredClone(m.layers)) }
      ready.set(name, model)
      return model
    }).catch((error) => {
      loaded.delete(name)
      throw error
    }))
  }
  return loaded.get(name)
}

// The layers and the atlas URLs of a scene, asked for as soon as the app's code runs (Shrine.jsx), before Home's
// first render: the scene is then drawn with the rest of Home, not after it.
export function preloadScene(name) {
  if (!hasFlat(name)) return
  loadModel(name).catch(() => {})
  loadAtlases().catch(() => {})
  warmAtlas(name)
}

// The atlas for this stage: 3x when the picture is drawn at more than 0.8 device pixels per unit of its frame
// (a 3x phone), else 2x.
export function pickDensity(stageWidth, dpr, frameWidth) {
  return (stageWidth * dpr) / frameWidth > 0.8 ? '3x' : '2x'
}

const atlasUrl = (urls, name, density) => urls[`../art/flat/${name}@${density}.webp`] ?? null

// The atlas a scene will most likely use on this screen, fetched now, while its layers' chunk is on its way (the
// stage is the page's width less its margins, 430 px at most). `fetchpriority` low when only warming the cache.
const warmed = new Set()
export function warmAtlas(name, { low = false, win = globalThis.window } = {}) {
  if (!win || !hasFlat(name)) return
  const width = Math.min(win.innerWidth || 390, 480) - 50
  loadAtlases().then((urls) => {
    const url = atlasUrl(urls, name, pickDensity(width, win.devicePixelRatio || 1, 960))
    if (!url || warmed.has(url)) return
    warmed.add(url)
    const img = new win.Image()
    if (low) img.fetchPriority = 'low'
    img.decoding = 'async'
    img.src = url
  }, () => {})
}

export default function FlatScene({ name, className = '', viewBox }) {
  const host = useRef(null)
  const [model, setModel] = useState(() => {
    warmAtlas(name)
    return ready.has(name) && atlasUrls ? { ...ready.get(name), urls: atlasUrls } : null
  })
  const [failed, setFailed] = useState(false)
  useEffect(() => {
    let ignore = false
    setFailed(false) // another scene (the hour changed): its atlas is tried again
    if (model?.source && ready.get(name)?.source === model.source) return undefined // drawn from the first render
    setModel(null)
    Promise.all([loadModel(name), loadAtlases()]).then(
      ([m, urls]) => !ignore && setModel({ ...m, urls }),
      () => !ignore && setFailed(true),
    )
    return () => {
      ignore = true
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [name])

  useEffect(() => {
    const el = host.current
    if (!model || !el || typeof ResizeObserver !== 'function') return undefined
    const density = pickDensity(el.clientWidth || 340, globalThis.devicePixelRatio || 1, model.frame.width)
    const url = atlasUrl(model.urls, name, density)
    if (!url) {
      setFailed(true) // no atlas for this density: the scene as before (<Art>), never an empty stage
      return undefined
    }
    let live = true
    const t0 = performance.now()
    const stop = mountModel(el, model, {
      observe: el,
      target: () => ({ left: 0, top: 0, width: el.clientWidth, height: el.clientHeight }),
      atlas: { url, density, size: model.atlases[density] },
      still: reducedMotion(),
      // An atlas that cannot be loaded (offline before it was kept, a file gone after a release, a login in the way)
      // leaves the pieces hidden: the scene is drawn as before (<Art>) instead of an empty stage.
      ready: () => {
        const img = new Image()
        img.src = url
        return img.decode().catch((error) => {
          if (img.complete && img.naturalWidth > 0) return undefined // decoded after all (a spurious rejection)
          if (live) setFailed(true)
          throw error
        })
      },
      onAlive: () => {
        try {
          performance.measure(`akane:alive:${name}`, { start: t0, end: performance.now() })
        } catch {
          // no measure in an old browser
        }
      },
    })
    return () => {
      live = false
      stop()
    }
  }, [model, name])

  if (failed) return <Art name={name} viewBox={viewBox} className={className} decorative />
  return <span ref={host} className={`art art--flat ${className}`.trim()} aria-hidden="true" />
}
