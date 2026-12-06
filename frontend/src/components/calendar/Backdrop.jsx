import { useEffect, useRef } from 'react'
import { createPortal } from 'react-dom'
import { backdropKind, backdropLayers, decorEvent } from '../../lib/calendar.js'
import { reducedMotion } from '../../lib/motion.js'
import './Backdrop.css'

// Le calendrier d'Akane: Home's backdrop behind its cards (design docs/superpowers/specs/2026-12-06-calendrier-
// design.md, "Les fonds"): A nuit de lanternes, B asanoha et nuages d'or, C collines de papier of the season. One fixed
// element painted once with the tiles of tools/art/calendrier.py (/calendrier/fond/, fetched once Home is drawn and
// never precached), faded in; nothing moves in it.
export default function Backdrop({ calendar, part }) {
  const root = useRef(null)
  const kind = backdropKind(calendar, part)
  const layers = backdropLayers(kind, decorEvent(calendar)?.id ?? null)
  useEffect(() => {
    root.current?.animate([{ opacity: 0 }, { opacity: 1 }], { duration: reducedMotion() ? 120 : 600, easing: 'ease-out' })
  }, [kind])
  if (!layers.length) return null
  // In the body, outside <main>: the page's own decoration, never one of Home's blocks.
  return createPortal(
    <div ref={root} className={`home-backdrop home-backdrop--${kind.split('-')[0]}`} data-decor="" aria-hidden="true">
      {layers.map((name) => (
        <span key={name} className={`home-backdrop__layer home-backdrop__layer--${name.split('-')[0]}`} style={{ backgroundImage: `url(/calendrier/fond/${name}.svg)` }} />
      ))}
    </div>,
    document.body,
  )
}
