import { useEffect, useMemo, useReducer, useRef, useState } from 'react'
import { useT } from '../../i18n/index.js'
import { BOX, matchStroke, pathPoints, pointerDown, toBox, traceReducer, TRACE_START } from '../../lib/kanji.js'
import { liftLoops } from '../../lib/motion.js'
import { Grid, useReducedMotion } from './StrokePlayer.jsx'

const INK = '#c63a22' // vermilion, the live stroke under the finger

// Tracing with a finger, a stylus or a mouse (pointer events). Each stroke is checked for direction, place
// and rough shape; a good one is inked in, a missed one gets a gentle word, and after two misses the
// expected stroke shows dashed with its starting point. No score, nothing recorded but the measure event.
// Optional: everything it teaches is also in the stroke order player above it.
// With a stylus (Apple Pencil), a palm on the glass is ignored while the pen is down or hovering, and for a
// moment after (see `pointerDown`); `touch-action: none` on the canvas keeps the page from scrolling under a stroke.
export default function TracePad({ char, strokes, onDone, size = 260 }) {
  const t = useT()
  const expected = useMemo(() => strokes.map(pathPoints), [strokes])
  const [state, dispatch] = useReducer(traceReducer, { ...TRACE_START, total: strokes.length })
  const [model, setModel] = useState(true)
  const canvasRef = useRef(null)
  const svgRef = useRef(null)
  const drawing = useRef(null) // {id, type, points: [[x, y] in box units]}
  const penAt = useRef(-Infinity) // time of the last pen event: palm rejection
  const reduced = useReducedMotion()
  const reported = useRef(false)

  useEffect(() => {
    if (state.done && !reported.current) {
      reported.current = true
      onDone?.({ strokes: strokes.length, hints: state.hints })
    }
  }, [state.done, state.hints, strokes.length, onDone])

  const clear = () => {
    const canvas = canvasRef.current
    canvas?.getContext('2d')?.clearRect(0, 0, canvas.width, canvas.height)
  }

  // The canvas has as many pixels as the screen shows: a crisp line on a phone.
  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ratio = window.devicePixelRatio || 1
    canvas.width = Math.round(size * ratio)
    canvas.height = Math.round(size * ratio)
  }, [size])

  const lineTo = (from, to) => {
    const canvas = canvasRef.current
    const ctx = canvas?.getContext('2d')
    if (!ctx) return
    const scale = canvas.width / BOX
    ctx.strokeStyle = INK
    ctx.lineWidth = 4.2 * scale
    ctx.lineCap = 'round'
    ctx.lineJoin = 'round'
    ctx.beginPath()
    ctx.moveTo(from[0] * scale, from[1] * scale)
    ctx.lineTo(to[0] * scale, to[1] * scale)
    ctx.stroke()
  }

  const onPointerDown = (event) => {
    if (state.done) return
    const now = event.timeStamp || performance.now()
    const action = pointerDown({ drawing: drawing.current, penAt: penAt.current }, event, now)
    if (event.pointerType === 'pen') penAt.current = now
    if (action === 'ignore') return
    event.preventDefault()
    if (action === 'replace') clear() // the palm's stroke goes, the pen's begins
    try {
      event.currentTarget.setPointerCapture?.(event.pointerId)
    } catch {
      // A pointer the browser no longer tracks: the stroke still draws while it stays on the pad.
    }
    const p = toBox(event.clientX, event.clientY, event.currentTarget.getBoundingClientRect())
    drawing.current = { id: event.pointerId, type: event.pointerType, points: [p] }
    lineTo(p, p)
  }

  const onPointerMove = (event) => {
    if (event.pointerType === 'pen') penAt.current = event.timeStamp || performance.now() // hovering counts
    const current = drawing.current
    if (!current || current.id !== event.pointerId) return
    const rect = event.currentTarget.getBoundingClientRect()
    const events = event.nativeEvent?.getCoalescedEvents?.() ?? []
    for (const e of events.length ? events : [event]) {
      const p = toBox(e.clientX, e.clientY, rect)
      lineTo(current.points.at(-1), p)
      current.points.push(p)
    }
  }

  const onPointerUp = (event) => {
    if (event.pointerType === 'pen') penAt.current = event.timeStamp || performance.now()
    const current = drawing.current
    if (!current || current.id !== event.pointerId) return
    drawing.current = null
    clear()
    if (event.type !== 'pointerup') return // cancelled, or the capture was lost: no verdict
    const result = matchStroke(current.points, expected[state.index])
    dispatch({ type: 'stroke', ok: result.ok, reason: result.reason })
  }

  const restart = () => {
    reported.current = false
    clear()
    dispatch({ type: 'reset', total: strokes.length })
  }

  const hintStart = state.hint && !state.done ? expected[state.index][0] : null
  // The hint's pulse as a Web Animation (motion.js): no main-thread frame at each pulse, still out of sight.
  const pulsing = Boolean(hintStart) && !reduced
  useEffect(() => (pulsing ? liftLoops(svgRef.current) : undefined), [pulsing])
  const message = state.done
    ? t('kanji.trace.done', { char })
    : state.feedback
      ? `${t(`kanji.trace.${state.feedback}`, { n: state.index + 1 })}${state.hint ? ` ${t('kanji.trace.hint')}` : ''}`
      : t('kanji.trace.start')

  return (
    <div className="trace-pad">
      <div className="trace-pad__stage" style={{ width: size, height: size }}>
        <svg ref={svgRef} className="trace-pad__svg" viewBox={`0 0 ${BOX} ${BOX}`} width={size} height={size} aria-hidden="true">
          <Grid />
          {model && (
            <g className="trace-pad__model">
              {strokes.map((d, i) => (
                <path key={i} d={d} />
              ))}
            </g>
          )}
          <g className="trace-pad__ink">
            {strokes.slice(0, state.index).map((d, i) => (
              <path key={i} d={d} />
            ))}
          </g>
          {state.hint && !state.done && (
            <g className={`trace-pad__hint${reduced ? '' : ' trace-pad__hint--pulse'}`}>
              <path d={strokes[state.index]} />
              <circle cx={hintStart[0]} cy={hintStart[1]} r="4.5" />
            </g>
          )}
        </svg>
        <canvas
          ref={canvasRef}
          className="trace-pad__canvas"
          style={{ width: size, height: size }}
          onPointerDown={onPointerDown}
          onPointerMove={onPointerMove}
          onPointerUp={onPointerUp}
          onPointerCancel={onPointerUp}
          onLostPointerCapture={onPointerUp}
          aria-hidden="true"
        />
        {state.done && (
          <span className="trace-pad__seal" lang="ja" aria-hidden="true">
            書
          </span>
        )}
      </div>
      <p
        className={`trace-pad__msg${state.feedback === 'good' || state.done ? ' trace-pad__msg--good' : ''}`}
        role="status"
      >
        {message}
      </p>
      <p className="trace-pad__progress">{t('kanji.trace.progress', { n: Math.min(state.index + (state.done ? 0 : 1), strokes.length), total: strokes.length })}</p>
      <div className="stroke-player__controls">
        <button type="button" className="kanji-ctl" onClick={() => setModel((m) => !m)}>
          {t(model ? 'kanji.trace.hideModel' : 'kanji.trace.showModel')}
        </button>
        <button type="button" className="kanji-ctl kanji-ctl--quiet" onClick={restart}>
          {t('kanji.trace.restart')}
        </button>
      </div>
    </div>
  )
}
