import { useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { getMe } from '../../api.js'
import { useT } from '../../i18n/index.js'
import { useKanjiSteps, wordKanji } from '../../lib/kanjiNav.js'
import { flagsOf } from '../../lib/labo.js'
import { track } from '../../lib/track.js'
import Icon from '../Icon.jsx'
import KanjiNav from './LazyKanjiNav.jsx'
import KanjiView from './LazyKanjiView.jsx'
import './Kanji.css'

// The `kanji` switch of the Labo (on by default, and while /api/me is on its way).
export function useKanjiFlag() {
  const [on, setOn] = useState(true)
  useEffect(() => {
    let ignore = false
    getMe()
      .then((me) => !ignore && setOn(flagsOf(me).kanji))
      .catch(() => {})
    return () => {
      ignore = true
    }
  }, [])
  return on
}

// "Voir le kanji": one button per kanji of a word, for the back of a card or a story's gloss. `onOpen(char, word)`
// gets the word too, so the sheet can go from one of its kanji to the next.
export function KanjiButtons({ chars, onOpen, word = null, className = '' }) {
  const t = useT()
  if (!chars.length) return null
  return (
    <div className={`kanji-buttons ${className}`.trim()}>
      <span className="kanji-buttons__label">{t('kanji.see')}</span>
      {chars.map((c) => (
        <button key={c} type="button" className="kanji-buttons__btn" lang="ja" aria-label={t('kanji.seeAria', { char: c })} onClick={() => onOpen(c, word)}>
          {c}
        </button>
      ))}
    </div>
  )
}

const FOCUSABLE = 'a[href], button:not([disabled]), input:not([disabled]), select, textarea, [tabindex]:not([tabindex="-1"])'

// Tab and Shift+Tab go round inside the panel: the next element after the last is the first.
export function cycleFocus(panel, event) {
  if (event.key !== 'Tab' || !panel) return
  const items = [...panel.querySelectorAll(FOCUSABLE)].filter((el) => !el.closest('[inert]'))
  if (!items.length) return
  const first = items[0]
  const last = items.at(-1)
  const active = panel.ownerDocument.activeElement
  if (event.shiftKey && (active === first || !panel.contains(active))) {
    event.preventDefault()
    last.focus()
  } else if (!event.shiftKey && (active === last || !panel.contains(active))) {
    event.preventDefault()
    first.focus()
  }
}

// A sheet over the current screen (a review, a story): the screen underneath keeps its state but is inert
// while the sheet is open (no focus, no screen reader, no click), and Tab goes round inside the sheet.
// Escape or the close button closes it and gives the focus back to what opened it, or to `returnTo` when
// that is gone (the story's gloss closes on a tap in the sheet). Keys typed inside never reach the screen
// underneath (the session rates cards with 1 to 4). Opened from a word of several kanji (`word`, 先生), the arrows
// above the kanji, the arrow keys and a horizontal swipe go from one of its kanji to the next without closing.
export default function KanjiSheet({ char, from, onClose, returnTo = null, word = null }) {
  const t = useT()
  const [current, setCurrent] = useState(char)
  const [trail, setTrail] = useState([])
  const rootRef = useRef(null)
  const panelRef = useRef(null)
  const closeRef = useRef(null)
  const back = useRef(typeof document !== 'undefined' ? document.activeElement : null)
  const fallback = useRef(returnTo)
  fallback.current = returnTo

  useEffect(() => {
    track('kanji_open', { feature: 'kanji', props: { from } })
    const previous = back.current
    const made = [...document.body.children].filter((el) => el !== rootRef.current && !el.inert)
    made.forEach((el) => {
      el.inert = true
    })
    closeRef.current?.focus()
    document.body.classList.add('kanji-sheet-open')
    return () => {
      document.body.classList.remove('kanji-sheet-open')
      made.forEach((el) => {
        el.inert = false
      })
      const target = previous?.isConnected ? previous : fallback.current
      target?.focus?.({ preventScroll: true })
    }
  }, [from])

  const open = (c) => {
    setTrail((tr) => [...tr, current])
    setCurrent(c)
  }
  const goBack = () => {
    setCurrent(trail.at(-1))
    setTrail((tr) => tr.slice(0, -1))
  }
  // The word's kanji, while one of them is shown (not a component or a family member opened from it).
  const chars = trail.length === 0 ? wordKanji(word, current) : null
  // A key or a swipe from inside the kanji drawn before: that kanji is gone with what held the focus, so the focus
  // goes to the arrow of the move (the arrows themselves stay).
  const stepped = useRef(0)
  const steps = useKanjiSteps(chars, current, (c, dir) => {
    stepped.current = dir
    setCurrent(c)
  })
  useEffect(() => {
    const dir = stepped.current
    stepped.current = 0
    const panel = panelRef.current
    if (!dir || !panel || panel.contains(document.activeElement)) return
    panel.querySelectorAll('.kanji-nav__arrow')[dir < 0 ? 0 : 1]?.focus({ preventScroll: true })
  }, [current])

  return createPortal(
    <div
      ref={rootRef}
      className="kanji-sheet"
      onKeyDown={(e) => {
        e.stopPropagation()
        if (e.key === 'Escape') onClose()
        steps.onKeyDown?.(e)
        cycleFocus(panelRef.current, e)
      }}
    >
      <div className="kanji-sheet__scrim" onClick={onClose} aria-hidden="true" />
      <div
        ref={panelRef}
        className="kanji-sheet__panel"
        role="dialog"
        aria-modal="true"
        aria-label={t('kanji.sheetAria', { char: current })}
        onTouchStart={steps.onTouchStart}
        onTouchEnd={steps.onTouchEnd}
      >
        <div className="kanji-sheet__bar">
          {trail.length > 0 ? (
            <button type="button" className="kanji-ctl kanji-ctl--quiet" onClick={goBack}>
              {t('kanji.backTo', { char: trail.at(-1) })}
            </button>
          ) : (
            <span className="kanji-sheet__kicker" lang="ja" aria-hidden="true">
              漢字
            </span>
          )}
          <button ref={closeRef} type="button" className="kanji-sheet__close" aria-label={t('kanji.close')} onClick={onClose}>
            <Icon name="close" size={22} />
          </button>
        </div>
        {chars && <KanjiNav word={word} chars={chars} current={current} onStep={setCurrent} />}
        <KanjiView key={current} char={current} onOpen={open} />
      </div>
    </div>,
    document.body,
  )
}
