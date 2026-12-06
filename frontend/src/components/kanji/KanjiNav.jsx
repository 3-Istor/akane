import { useEffect, useRef, useState } from 'react'
import { addTexts, useT } from '../../i18n/index.js'
import texts from '../../i18n/kanjinav.js'
import { stepKanji } from '../../lib/kanjiNav.js'
import Icon from '../Icon.jsx'
import './KanjiNav.css'

addTexts(texts)

const ANNOUNCE_DELAY = 150

// The word on top ("先生", the kanji shown in vermilion), "1 / 2", and two arrows to the word's other kanji. At an end
// an arrow stays in place and focusable but does nothing (aria-disabled), so the focus is never lost; the new kanji is
// told in a polite live region. `focus` ('prev' | 'next') puts the focus on that arrow when the bar is drawn (a kanji
// page drawn again after an arrow), and `announce` tells the kanji just after (the same case).
export default function KanjiNav({ word, chars, current, onStep, focus = null, announce = false }) {
  const t = useT()
  const prevRef = useRef(null)
  const nextRef = useRef(null)
  const first = useRef(true)
  const [told, setTold] = useState(false)
  const n = chars.indexOf(current) + 1
  const prev = stepKanji(chars, current, -1)
  const next = stepKanji(chars, current, 1)

  useEffect(() => {
    if (focus === 'prev') prevRef.current?.focus({ preventScroll: true })
    if (focus === 'next') nextRef.current?.focus({ preventScroll: true })
    // A page drawn again after an arrow: the region is drawn empty first and told a moment later, since a screen
    // reader may skip a live region that comes into the page already filled.
    if (!announce) return undefined
    const timer = setTimeout(() => setTold(true), ANNOUNCE_DELAY)
    return () => clearTimeout(timer)
  }, []) // eslint-disable-line react-hooks/exhaustive-deps

  const was = useRef(current)
  useEffect(() => {
    const dir = chars.indexOf(current) - chars.indexOf(was.current)
    was.current = current
    if (first.current) {
      first.current = false
      return
    }
    setTold(true)
    // A key or a swipe from inside the kanji drawn before (the sheet): what held the focus is gone with it, so the
    // focus goes to the arrow of the move rather than to the page.
    const active = document.activeElement
    if (dir && (!active || active === document.body)) (dir < 0 ? prevRef : nextRef).current?.focus({ preventScroll: true })
  }, [current]) // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <nav className="kanji-nav" aria-label={t('kanjiNav.aria', { word })}>
      <button
        ref={prevRef}
        type="button"
        className="kanji-nav__arrow"
        aria-label={prev ? t('kanjiNav.prev', { char: prev }) : t('kanjiNav.first')}
        aria-disabled={prev ? undefined : true}
        aria-keyshortcuts="ArrowLeft"
        onClick={() => prev && onStep(prev, -1)}
      >
        <Icon name="chevron-left" size={22} />
      </button>
      <p className="kanji-nav__word">
        <span lang="ja" className="kanji-nav__jp" aria-hidden="true">
          {[...word].map((c, i) => (
            <span key={i} className={c === current ? 'kanji-nav__here' : undefined}>
              {c}
            </span>
          ))}
        </span>
        <span className="kanji-nav__count" aria-hidden="true">
          {t('kanjiNav.position', { n, total: chars.length })}
        </span>
      </p>
      <button
        ref={nextRef}
        type="button"
        className="kanji-nav__arrow"
        aria-label={next ? t('kanjiNav.next', { char: next }) : t('kanjiNav.last')}
        aria-disabled={next ? undefined : true}
        aria-keyshortcuts="ArrowRight"
        onClick={() => next && onStep(next, 1)}
      >
        <Icon name="chevron-right" size={22} />
      </button>
      <p className="visually-hidden" aria-live="polite" aria-atomic="true">
        {told ? t('kanjiNav.now', { char: current, n, total: chars.length, word }) : ''}
      </p>
    </nav>
  )
}

