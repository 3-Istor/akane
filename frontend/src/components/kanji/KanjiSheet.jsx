import { useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { getMe } from '../../api.js'
import { useT } from '../../i18n/index.js'
import { flagsOf } from '../../lib/labo.js'
import { track } from '../../lib/track.js'
import Icon from '../Icon.jsx'
import KanjiView from './KanjiView.jsx'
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

// "Voir le kanji": one button per kanji of a word, for the back of a card or a story's gloss.
export function KanjiButtons({ chars, onOpen, className = '' }) {
  const t = useT()
  if (!chars.length) return null
  return (
    <div className={`kanji-buttons ${className}`.trim()}>
      <span className="kanji-buttons__label">{t('kanji.see')}</span>
      {chars.map((c) => (
        <button key={c} type="button" className="kanji-buttons__btn" lang="ja" aria-label={t('kanji.seeAria', { char: c })} onClick={() => onOpen(c)}>
          {c}
        </button>
      ))}
    </div>
  )
}

// A sheet over the current screen (a review, a story): the screen underneath keeps its state.
// Escape or the close button closes it and gives the focus back; keys typed inside never reach the
// screen underneath (the session rates cards with 1 to 4).
export default function KanjiSheet({ char, from, onClose }) {
  const t = useT()
  const [current, setCurrent] = useState(char)
  const [trail, setTrail] = useState([])
  const closeRef = useRef(null)
  const back = useRef(typeof document !== 'undefined' ? document.activeElement : null)

  useEffect(() => {
    track('kanji_open', { feature: 'kanji', props: { from } })
    closeRef.current?.focus()
    const previous = back.current
    document.body.classList.add('kanji-sheet-open')
    return () => {
      document.body.classList.remove('kanji-sheet-open')
      previous?.focus?.({ preventScroll: true })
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

  return createPortal(
    <div className="kanji-sheet" onKeyDown={(e) => {
      e.stopPropagation()
      if (e.key === 'Escape') onClose()
    }}>
      <div className="kanji-sheet__scrim" onClick={onClose} aria-hidden="true" />
      <div className="kanji-sheet__panel" role="dialog" aria-modal="true" aria-label={t('kanji.sheetAria', { char: current })}>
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
        <KanjiView key={current} char={current} onOpen={open} />
      </div>
    </div>,
    document.body,
  )
}
