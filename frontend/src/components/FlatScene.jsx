import { useEffect, useRef, useState } from 'react'
import { reducedMotion } from '../lib/motion.js'
import Art, { ArtImg, mountModel } from './Art.jsx'

// Décor plat, calques vivants (mouvement.md, section 7.2; docs/qualite-de-service.md): a shrine scene of Home drawn
// from what tools/art/flatten.py pre-rendered: one WebP atlas per density holding the flat background and every
// piece, and the layers (src/art/flat/<scene>.json). No SVG is drawn and nothing is measured in the page: the images
// are decoded off the main thread, the moves (mist, shide, lantern glow, leaves, Kon) are played by the compositor,
// paused out of sight and while the page is hidden, still under reduced motion. A scene without a flat version is
// drawn by <Art> as before. The village square (Village.jsx) is drawn the same way; the quarters map's backdrop, where
// nothing moves, is one image per density (FlatImage).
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

// The pictures flattened besides the shrine scenes (whose frame is 960 units wide, at 0.72 and 1 px per unit): the
// width of their frame and the device pixels per unit of each atlas (tools/art/flatten.py OTHERS, checked against
// their JSON by FlatScene.test.js), so their atlas can be fetched before their layers are loaded.
export const FLAT_FRAMES = {
  'scene-village': { width: 780, scales: { '2x': 0.9, '3x': 1.3 } },
  'quartiers-bg': { width: 390, scales: { '2x': 1.85, '3x': 2.75 } },
}

// The atlas for this stage: 3x when the picture is drawn at more than 1.1 times the 2x atlas' pixels per unit of its
// frame (a shrine scene: 0.8 device pixels per unit, a 3x phone), else 2x.
export function pickDensity(stageWidth, dpr, frameWidth, scales) {
  return (stageWidth * dpr) / frameWidth > (scales ? scales['2x'] * 1.1 : 0.8) ? '3x' : '2x'
}

// The window's width, kept up to date by its resize events.
let viewportWidth = globalThis.innerWidth || 390
globalThis.addEventListener?.('resize', () => {
  viewportWidth = globalThis.innerWidth || 390
})

const atlasUrl = (urls, name, density) => urls[`../art/flat/${name}@${density}.webp`] ?? null

// The atlas a scene will most likely use on this screen, fetched now, while its layers' chunk is on its way (the
// stage is the page's width less its margins, 430 px at most). `fetchpriority` low when only warming the cache.
const warmed = new Set()
export function warmAtlas(name, { low = false, win = globalThis.window } = {}) {
  if (!win || !hasFlat(name)) return
  // innerWidth is read once and on resizes (viewportWidth): inside a render it would lay out the whole page.
  const width = Math.min((win === globalThis.window ? viewportWidth : win.innerWidth) || 390, 480) - 50
  const frame = FLAT_FRAMES[name] ?? { width: 960 }
  loadAtlases().then((urls) => {
    const url = atlasUrl(urls, name, pickDensity(width, win.devicePixelRatio || 1, frame.width, frame.scales))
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
    // The stage's width guessed from the window's, read outside any render (the density is a coarse choice): reading
    // a box, or even innerWidth, here would lay out the whole new screen inside a move's render.
    const guess = Math.min(viewportWidth, 480) - 40
    const density = pickDensity(guess, globalThis.devicePixelRatio || 1, model.frame.width, model.scales)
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
      positioned: true,
      lazyPlace: true,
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

// The flat picture a route draws, fetched while the move into it waits for its chunk (App.jsx): the quarters map's
// backdrop (Moi, drawn after the move) and the village square. Never from Home's idle prefetch: Home's bytes stay.
const ROUTE_FLAT = { me: ['quartiers-bg', 'image'], quartiers: ['quartiers-bg', 'image'], village: ['scene-village', 'scene'] }
export function warmRouteArt(routeName) {
  const [name, kind] = ROUTE_FLAT[routeName] ?? []
  if (!name || !hasFlat(name)) return
  if (kind === 'image') warmImage(name)
  else preloadScene(name)
}

// A picture where nothing moves, pre-rendered (tools/art/flatten.py `still`): one WebP per density, chosen by the
// browser for the width it is drawn at (`sizes`), decoded off the main thread. Until it is decoded the box shows
// what is behind it; if it cannot be loaded, the SVG as an image (<ArtImg>) as before.
function warmImage(name, win = globalThis.window) {
  if (!win?.Image) return
  loadAtlases().then((urls) => {
    const frame = FLAT_FRAMES[name]
    const width = Math.min((win === globalThis.window ? viewportWidth : win.innerWidth) || 390, 480) - 32
    const url = atlasUrl(urls, name, pickDensity(width, win.devicePixelRatio || 1, frame.width, frame.scales))
    if (!url || warmed.has(url)) return
    warmed.add(url)
    const img = new win.Image()
    img.decoding = 'async'
    img.src = url
  }, () => {})
}

export function FlatImage({ name, className = '', sizes = '(min-width: 520px) 448px, calc(100vw - 32px)' }) {
  const [urls, setUrls] = useState(() => atlasUrls)
  const [failed, setFailed] = useState(() => !hasFlat(name))
  useEffect(() => {
    if (urls || failed) return undefined
    let ignore = false
    loadAtlases().then(
      (u) => !ignore && setUrls(u),
      () => !ignore && setFailed(true),
    )
    return () => {
      ignore = true
    }
  }, [urls, failed])
  const frame = FLAT_FRAMES[name]
  const a2 = urls && atlasUrl(urls, name, '2x')
  const a3 = urls && atlasUrl(urls, name, '3x')
  if (failed || (urls && (!a2 || !a3 || !frame))) return <ArtImg name={name} className={className} />
  const w = (d) => Math.round(frame.width * frame.scales[d])
  return (
    <span className={`art art--flat ${className}`.trim()}>
      {urls && (
        <img
          src={a2}
          srcSet={`${a2} ${w('2x')}w, ${a3} ${w('3x')}w`}
          sizes={sizes}
          alt=""
          draggable="false"
          decoding="async"
          onError={() => setFailed(true)}
        />
      )}
    </span>
  )
}
