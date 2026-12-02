import { useEffect, useMemo, useRef, useState } from 'react'
import { useT } from '../../i18n/index.js'
import { BOX, pathPoints } from '../../lib/kanji.js'
import Icon from '../Icon.jsx'

const REDUCE = '(prefers-reduced-motion: reduce)'

export function reducedMotion() {
  return typeof window !== 'undefined' && Boolean(window.matchMedia?.(REDUCE).matches)
}

// Follows the system setting while the page is open: the CSS stops the drawing animation at once, so the
// player must switch to whole strokes at the same moment (an animation that never ends would hide a stroke).
export function useReducedMotion() {
  const [reduced, setReduced] = useState(reducedMotion)
  useEffect(() => {
    const query = typeof window !== 'undefined' ? window.matchMedia?.(REDUCE) : null
    if (!query?.addEventListener) return undefined
    const onChange = () => setReduced(query.matches)
    query.addEventListener('change', onChange)
    return () => query.removeEventListener('change', onChange)
  }, [])
  return reduced
}

// The writing grid of a practice sheet: a frame and a dashed cross.
export function Grid() {
  return (
    <g className="kanji-grid" aria-hidden="true">
      <rect x="1" y="1" width={BOX - 2} height={BOX - 2} rx="4" />
      <path d={`M${BOX / 2},4V${BOX - 4}M4,${BOX / 2}H${BOX - 4}`} className="kanji-grid__cross" />
    </g>
  )
}

const STEP_MS = 700 // reduced motion: one stroke appears at a time, without drawing
const DRAW_MS = 650

// The stroke order of a kanji, drawn in ink stroke after stroke (KanjiVG). Play, pause, one stroke at a
// time, again: every move is a button, so the animation is never forced on anyone. With reduced motion,
// strokes appear whole, one by one.
export default function StrokePlayer({ char, strokes, size = 220 }) {
  const t = useT()
  const reduced = useReducedMotion()
  const [shown, setShown] = useState(reduced ? strokes.length : 0) // strokes fully drawn
  const [playing, setPlaying] = useState(!reduced)
  const timer = useRef(null)
  const starts = useMemo(() => strokes.map((d) => pathPoints(d)[0] ?? [0, 0]), [strokes])
  const done = shown >= strokes.length

  // Reduced motion: no drawing animation, the next stroke simply appears after a beat.
  useEffect(() => {
    if (!playing || done || !reduced) return undefined
    timer.current = setTimeout(() => setShown((n) => n + 1), STEP_MS)
    return () => clearTimeout(timer.current)
  }, [playing, done, reduced, shown])

  useEffect(() => {
    if (done) setPlaying(false)
  }, [done])

  const play = () => {
    if (done) setShown(0)
    setPlaying(true)
  }
  const step = () => {
    setPlaying(false)
    setShown((n) => (n >= strokes.length ? 1 : n + 1))
  }
  const again = () => {
    setShown(0)
    setPlaying(true)
  }

  return (
    <div className="stroke-player">
      <svg
        className="stroke-player__svg"
        viewBox={`0 0 ${BOX} ${BOX}`}
        width={size}
        height={size}
        role="img"
        aria-label={t('kanji.strokesAria', { char, n: strokes.length, shown: Math.min(shown, strokes.length) })}
      >
        <Grid />
        <g className="stroke-player__ghost">
          {strokes.map((d, i) => (
            <path key={i} d={d} />
          ))}
        </g>
        <g className="stroke-player__ink">
          {strokes.slice(0, shown).map((d, i) => (
            <path key={i} d={d} />
          ))}
          {!reduced && !done && (
            <path
              key={`draw-${shown}`}
              d={strokes[shown]}
              pathLength="1"
              className={`stroke-player__drawing${playing ? '' : ' stroke-player__drawing--paused'}`}
              style={{ animationDuration: `${DRAW_MS}ms` }}
              onAnimationEnd={() => setShown((n) => n + 1)}
            />
          )}
        </g>
        <g className="stroke-player__numbers" aria-hidden="true">
          {starts.slice(0, Math.min(shown + (playing && !reduced ? 1 : 0), strokes.length)).map(([x, y], i) => (
            <text key={i} x={Math.max(4, x - 5)} y={Math.max(8, y - 3)}>
              {i + 1}
            </text>
          ))}
        </g>
      </svg>
      <div className="stroke-player__controls" role="group" aria-label={t('kanji.order')}>
        {playing ? (
          <button type="button" className="kanji-ctl" onClick={() => setPlaying(false)}>
            <Icon name="pause" size={18} /> {t('kanji.pause')}
          </button>
        ) : (
          <button type="button" className="kanji-ctl" onClick={play}>
            <Icon name="play" size={18} /> {t(done ? 'kanji.replay' : 'kanji.play')}
          </button>
        )}
        <button type="button" className="kanji-ctl" onClick={step}>
          {t('kanji.step')}
        </button>
        {!done && shown > 0 && !playing && (
          <button type="button" className="kanji-ctl kanji-ctl--quiet" onClick={again}>
            {t('kanji.again')}
          </button>
        )}
      </div>
      <p className="stroke-player__count">
        {t('kanji.strokeCount', { n: Math.min(shown, strokes.length), total: strokes.length })}
      </p>
    </div>
  )
}
