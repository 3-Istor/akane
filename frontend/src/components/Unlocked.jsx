import { useEffect, useRef, useSyncExternalStore } from 'react'
import { unlockLine } from '../lib/avatar.js'
import { dismissFirst, pending, subscribe } from '../lib/unlocked.js'
import Art from './Art.jsx'
import Seal from './Seal.jsx'
import './Unlocked.css'

// Seals that just fell, shown one after the other wherever the learner is: Kon stamps, the seal
// appears with its title and what it unlocks. Each stays 2.5 s, a tap moves on.
// Screens hand a response's `unlocked` to announceUnlocked() (lib/unlocked.js); this sits in App.
const SHOW_MS = 2500

export default function Unlocked() {
  const items = useSyncExternalStore(subscribe, pending, pending)
  const current = items[0]
  const timer = useRef(null)

  useEffect(() => {
    if (!current) return
    timer.current = setTimeout(dismissFirst, SHOW_MS)
    return () => clearTimeout(timer.current)
  }, [current])

  if (!current) return null
  const rest = items.length - 1
  return (
    <div className="unlocked" role="status" aria-live="polite">
      <button
        type="button"
        key={current.key}
        className="unlocked__card"
        onClick={dismissFirst}
      >
        <Art name="kon-stamp" className="unlocked__kon" once decorative />
        <Seal kanji={current.kanji} size="lg" stamp className="unlocked__seal" />
        <span className="unlocked__text">
          <span className="unlocked__kicker">Succès débloqué</span>
          <span className="unlocked__title">{current.title_fr}</span>
          {(current.unlocks ?? []).map((u) => (
            <span key={`${u.kind}-${u.id}`} className="unlocked__new">
              {unlockLine(u)}
            </span>
          ))}
          {rest > 0 && <span className="unlocked__more" aria-hidden="true">+{rest}</span>}
          <span className="visually-hidden">{rest > 0 ? `Encore ${rest}, touche pour la suite.` : 'Touche pour fermer.'}</span>
        </span>
      </button>
    </div>
  )
}
