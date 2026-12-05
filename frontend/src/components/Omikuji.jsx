import { useEffect, useRef, useState } from 'react'
import { useT } from '../i18n/index.js'
import { liftLoops } from '../lib/motion.js'
import { dayKey, omikujiFor } from '../lib/universe.js'
import { sfx } from '../lib/sfx.js'
import './Omikuji.css'

// The daily omikuji, a fortune slip drawn at the shrine once the session is done.
// The draw is the same all day; whether it was opened is remembered on this device only.
// Once drawn, the slip takes the card's place, is scrolled into view and gets the focus, so the draw is seen
// even when the card sat at the bottom of the screen. On Home it sits right under the session button, above
// every card that loads later (see Home.jsx): placed below them, it jumped off screen under the learner's thumb.
// Once read (drawn and shown, or any later visit of the same day) it folds into one quiet line ("大吉 · ..."), a tap
// opens it again and "Replier" folds it back: the slip does not push the rest of Home down all day.
const KEY = 'akane.omikuji'

function readDrawn(today) {
  try {
    return window.localStorage.getItem(KEY) === today
  } catch {
    return false
  }
}

function saveDrawn(today) {
  try {
    window.localStorage.setItem(KEY, today)
  } catch {
    // Private mode: the slip stays open until the page is reloaded.
  }
}

export default function Omikuji() {
  const t = useT()
  const today = dayKey()
  const [drawn, setDrawn] = useState(() => readDrawn(today))
  const [fresh, setFresh] = useState(false)
  // Drawn on an earlier visit today: folded. Drawn now: open, until folded.
  const [open, setOpen] = useState(false)
  // What gets the focus after a change: the slip (drawn, reopened) or the folded line (folded by the learner).
  const [focus, setFocus] = useState(null)
  const [showReading, setShowReading] = useState(false)
  const { fortune, item } = omikujiFor(today)
  const slipRef = useRef(null)
  const lineRef = useRef(null)
  // The closed box's shake as a Web Animation: no main-thread frame each time it comes round on Home (motion.js).
  const boxRef = useRef(null)
  useEffect(() => liftLoops(boxRef.current), [drawn])

  useEffect(() => {
    if (!focus) return
    const target = focus.to === 'slip' ? slipRef.current : lineRef.current
    if (!target) return
    const still = globalThis.matchMedia?.('(prefers-reduced-motion: reduce)')?.matches
    if (focus.to === 'slip') target.scrollIntoView?.({ block: 'nearest', behavior: still ? 'auto' : 'smooth' })
    target.focus?.({ preventScroll: true })
  }, [focus])

  const draw = () => {
    sfx('omikuji')
    saveDrawn(today)
    setDrawn(true)
    setFresh(true)
    setOpen(true)
    setFocus({ to: 'slip' })
  }

  const reopen = () => {
    setOpen(true)
    setFocus({ to: 'slip' })
  }

  const fold = () => {
    setOpen(false)
    setFresh(false)
    setFocus({ to: 'line' })
  }

  if (!drawn) {
    return (
      <section className="card omikuji omikuji--closed" aria-labelledby="omikuji-title">
        <span ref={boxRef} className="omikuji__box" aria-hidden="true">
          <span lang="ja">御神籤</span>
        </span>
        <div className="omikuji__invite">
          <h2 id="omikuji-title" className="omikuji__title">
            {t('omikuji.title')}
          </h2>
          <p className="omikuji__text">{t('omikuji.text')}</p>
          <button type="button" className="btn btn--primary btn--sm" onClick={draw}>
            <span>{t('omikuji.draw')}</span>
          </button>
        </div>
      </section>
    )
  }

  const rank = t(`omikuji.rank.${fortune.rankKey}`)
  if (!open) {
    return (
      <button
        ref={lineRef}
        type="button"
        className="omikuji-line"
        aria-expanded="false"
        aria-label={t('omikuji.reopen', { rank, line: t(fortune.key) })}
        onClick={reopen}
      >
        <span lang="ja" className="omikuji-line__rank">
          {fortune.rank}
        </span>
        <span className="omikuji-line__text">
          {rank} · {t(fortune.key)}
        </span>
        <span className="omikuji-line__more" aria-hidden="true">
          ▾
        </span>
      </button>
    )
  }

  return (
    <section
      ref={slipRef}
      tabIndex={-1}
      className={`omikuji omikuji--open${fresh ? ' omikuji--fresh' : ''}`}
      aria-labelledby="omikuji-rank"
    >
      <div className="omikuji__slip">
        <p className="omikuji__rank" id="omikuji-rank">
          <span lang="ja" className="omikuji__rank-jp">
            {fortune.rank}
          </span>
          <span className="omikuji__rank-fr">{rank}</span>
        </p>
        <div className="omikuji__body">
          <p lang="ja" className="omikuji__jp">
            {fortune.jp}
          </p>
          {showReading ? (
            <p lang="ja" className="omikuji__reading">
              {fortune.reading}
            </p>
          ) : (
            <button type="button" className="omikuji__show" onClick={() => setShowReading(true)}>
              {t('omikuji.showReading')}
            </button>
          )}
          <p className="omikuji__fr">{t(fortune.key)}</p>
          <p className="omikuji__item">
            <span className="omikuji__item-label">ラッキーアイテム</span>{' '}
            <span lang="ja">{item.jp}</span>
            {item.reading !== item.jp && (
              <span lang="ja" className="omikuji__item-reading">
                {' '}
                {item.reading}
              </span>
            )}{' '}
            · {t(item.key)}
          </p>
          <button type="button" className="omikuji__fold" aria-expanded="true" onClick={fold}>
            {t('omikuji.fold')}
          </button>
        </div>
      </div>
    </section>
  )
}
