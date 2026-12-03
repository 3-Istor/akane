import { useEffect, useRef, useState, useSyncExternalStore } from 'react'
import { unlockLine } from '../lib/avatar.js'
import { t } from '../i18n/index.js'
import { dismissFirst, pending, subscribe } from '../lib/unlocked.js'
import Art from './Art.jsx'
import { sfx } from '../lib/sfx.js'
import Seal from './Seal.jsx'
import './Unlocked.css'

// Seals that just fell, shown one after the other at the top of the screen wherever the learner
// is: Kon stamps, the seal appears with its title and what it unlocks. A tap moves on; otherwise
// each stays 2.5 s, except while it has the focus or the pointer, and never under reduced motion.
// Screens hand a response's `unlocked` to announceUnlocked() (lib/unlocked.js); this sits in App.
const SHOW_MS = 2500

function reducedMotion() {
  return typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
}

function Single({ seal }) {
  return (
    <>
      <Seal kanji={seal.kanji} stamp className="unlocked__seal" />
      <span className="unlocked__text">
        <span className="unlocked__kicker">{t('unlocked.kicker')}</span>
        <span className="unlocked__title">{seal.title_fr}</span>
        {(seal.unlocks ?? []).map((u) => (
          <span key={`${u.kind}-${u.id}`} className="unlocked__new">
            {unlockLine(u)}
          </span>
        ))}
      </span>
    </>
  )
}

function Summary({ item }) {
  return (
    <span className="unlocked__text">
      <span className="unlocked__kicker">{t('unlocked.summaryKicker')}</span>
      <span className="unlocked__title">{t('unlocked.summary', { n: item.count })}</span>
      <span className="unlocked__seals">
        {item.seals.map((s) => (
          <Seal key={s.key} kanji={s.kanji} size="sm" />
        ))}
        {item.count > item.seals.length && <span className="unlocked__plus">+{item.count - item.seals.length}</span>}
      </span>
      <a href="#/profil" className="unlocked__link">
        {t('unlocked.seeAll')}
      </a>
    </span>
  )
}

export default function Unlocked() {
  const items = useSyncExternalStore(subscribe, pending, pending)
  const current = items[0]
  const [held, setHeld] = useState(false) // focus or pointer on the toast: no auto-advance
  const cardRef = useRef(null)
  const keepFocus = useRef(false)

  // A soft hanko thump and a bell as each seal appears (never the first sound of a visit: see sfx).
  const currentKey = current?.key
  useEffect(() => {
    if (currentKey) sfx('seal', { gesture: false })
  }, [currentKey])

  useEffect(() => {
    if (!current || held || reducedMotion()) return
    const id = setTimeout(dismissFirst, SHOW_MS)
    return () => clearTimeout(id)
  }, [current, held])

  // The next toast takes the focus back if the previous one had it.
  useEffect(() => {
    if (current && keepFocus.current) cardRef.current?.focus({ preventScroll: true })
    if (!current) {
      keepFocus.current = false
      setHeld(false)
    }
  }, [current])

  if (!current) return null
  const rest = items.length - 1
  const next = () => {
    keepFocus.current = cardRef.current?.contains(document.activeElement) ?? false
    dismissFirst()
  }
  const onKeyDown = (event) => {
    if (event.target !== event.currentTarget) return
    if (event.key === 'Enter' || event.key === ' ' || event.key === 'Escape') {
      event.preventDefault()
      next()
    }
  }

  return (
    <div className="unlocked" role="status" aria-live="polite">
      <div
        key={current.key}
        ref={cardRef}
        className={`unlocked__card${current.summary ? ' unlocked__card--summary' : ''}`}
        tabIndex={0}
        onClick={next}
        onKeyDown={onKeyDown}
        onFocus={() => setHeld(true)}
        onBlur={(e) => !e.currentTarget.contains(e.relatedTarget) && setHeld(false)}
        onPointerEnter={(e) => e.pointerType === 'mouse' && setHeld(true)}
        onPointerLeave={(e) => e.pointerType === 'mouse' && setHeld(false)}
      >
        <Art name="kon-stamp" className="unlocked__kon" once decorative />
        {current.summary ? <Summary item={current} /> : <Single seal={current} />}
        {rest > 0 && (
          <span className="unlocked__more" aria-hidden="true">
            +{rest}
          </span>
        )}
        <span className="visually-hidden">{rest > 0 ? t('unlocked.more', { n: rest }) : t('unlocked.close')}</span>
      </div>
    </div>
  )
}
