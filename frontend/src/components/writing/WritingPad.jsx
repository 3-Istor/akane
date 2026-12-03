import { forwardRef, useCallback, useEffect, useImperativeHandle, useMemo, useRef, useState } from 'react'
import { useT } from '../../i18n/index.js'
import Icon from '../Icon.jsx'
import { sfx } from '../../lib/sfx.js'
import { pointerDown } from '../../lib/kanji.js'
import { AUTO_ADVANCE_MS, boxesFor, firstBox, formsOf, holdScroll, judge, loadRecognizer, nextBox, nextResult, verdictSound } from '../../lib/writing.js'

const UNIT = 100 // strokes are kept in box units (0..100), whatever size the box is drawn at
const INK = '#1b1b1f'

// The KanjiCanvas recogniser, loaded on demand (its own chunks). -> {rec, failed, retry}
export function useRecognizer() {
  const [rec, setRec] = useState(null)
  const [failed, setFailed] = useState(false)
  const [attempt, setAttempt] = useState(0)
  useEffect(() => {
    let ignore = false
    setFailed(false)
    loadRecognizer()
      .then((r) => !ignore && setRec(r))
      .catch(() => !ignore && setFailed(true))
    return () => {
      ignore = true
    }
  }, [attempt])
  return { rec, failed, retry: () => setAttempt((n) => n + 1) }
}

// Every box of a target, keyed by token, form and place: switching one word to kana keeps the others' ink.
const keyOf = (box, forms, k) => `${box.token}:${forms[box.token] ?? 'kanji'}:${k}`

function withKeys(tokens, forms) {
  const boxes = boxesFor(tokens, forms)
  const seen = new Map()
  return boxes.map((b) => {
    const k = seen.get(b.token) ?? 0
    seen.set(b.token, k + 1)
    return { ...b, key: keyOf(b, forms, k) }
  })
}

function draw(canvas, strokes, live) {
  const ctx = canvas?.getContext?.('2d')
  if (!ctx) return
  const scale = canvas.width / UNIT
  ctx.clearRect(0, 0, canvas.width, canvas.height)
  ctx.strokeStyle = INK
  ctx.lineWidth = 4.6 * scale
  ctx.lineCap = 'round'
  ctx.lineJoin = 'round'
  for (const s of live ? [...strokes, live] : strokes) {
    if (!s.length) continue
    ctx.beginPath()
    ctx.moveTo(s[0][0] * scale, s[0][1] * scale)
    if (s.length === 1) ctx.lineTo(s[0][0] * scale + 0.01, s[0][1] * scale)
    for (const [x, y] of s.slice(1)) ctx.lineTo(x * scale, y * scale)
    ctx.stroke()
  }
}

function Box({ box, index, total, active, strokes, result, revealed, shadow, onDown, onMove, onUp, canvasRef, size }) {
  const t = useT()
  const state = result?.status
  const classes = [
    'wbox',
    active && 'wbox--active',
    state === 'ok' && 'wbox--ok',
    state === 'miss' && 'wbox--miss',
    state === 'unknown' && 'wbox--unknown',
  ]
    .filter(Boolean)
    .join(' ')
  const verdict =
    state === 'ok'
      ? t(result.sure === false ? 'writing.box.okNear' : 'writing.box.ok', { guess: result.guess })
      : state === 'miss'
        ? t('writing.box.miss', { guess: result.guess })
        : state === 'unknown'
          ? t('writing.box.unknown')
          : strokes.length
            ? t('writing.box.written')
            : t('writing.box.empty')
  return (
    <div className={classes} style={{ '--wbox': `${size}px` }}>
      {shadow && (
        <span className="wbox__shadow" lang="ja" aria-hidden="true">
          {box.char}
        </span>
      )}
      <canvas
        ref={canvasRef}
        className="wbox__canvas"
        role="img"
        aria-label={`${t('writing.box.label', { n: index + 1, total })}, ${verdict}${revealed || shadow ? `, ${t('writing.box.expected', { char: box.char })}` : ''}`}
        onPointerDown={onDown}
        onPointerMove={onMove}
        onPointerUp={onUp}
        onPointerCancel={onUp}
        onLostPointerCapture={onUp}
      />
      {(state === 'ok' || state === 'miss') && (
        <span className="wbox__guess" lang="ja" aria-hidden="true">
          {result.guess}
        </span>
      )}
      {(state === 'ok' || state === 'miss') && (
        <span className={`choice__mark choice__mark--${state === 'ok' ? 'ok' : 'ko'}`} aria-hidden="true">
          <Icon name={state === 'ok' ? 'check' : 'close'} size={11} strokeWidth={3.4} />
        </span>
      )}
      {state === 'unknown' && (
        <span className="wbox__guess" aria-hidden="true">
          ?
        </span>
      )}
      {revealed && (
        <span className="wbox__expected" lang="ja" aria-hidden="true">
          {box.char}
        </span>
      )}
    </div>
  )
}

// Écrire pour de vrai: a row of genkō yōshi squares, one per kana or kanji of the target (punctuation is
// printed). Pen, finger or mouse (pointer events, touch-action: none). While a stylus is down or hovering, and
// for a moment after, a touch anywhere on the pad is a palm (`pointerDown` of lib/kanji.js). After a short
// pause without a new stroke, the box is read by the recogniser (any stroke order) and the next box becomes
// active; a tap on a box makes it active. A box is green when the expected character is among the
// recogniser's first candidates, red otherwise, with what it read; the expected characters show only with
// `revealed`. `shadow`: each square shows its character, pale, to trace over (Écrire, pas à pas). `input`
// ('finger' | 'stylus' | 'mouse'): how lenient the recogniser is (TOPS of lib/writing.js).
// `onToggleForm(token)`: a word that may be written in kana gets a switch under its boxes.
// Ref: check() reads any box still waiting and returns {boxes, results}; reset() wipes the ink.
const WritingPad = forwardRef(function WritingPad(
  { tokens, forms, onToggleForm, rec, revealed = false, shadow = false, input = 'finger', big = false, onChange },
  ref,
) {
  const t = useT()
  const boxes = useMemo(() => withKeys(tokens, forms), [tokens, forms])
  const [ink, setInk] = useState({}) // key -> strokes
  const [results, setResults] = useState({}) // key -> {status, guess, missed}
  const [active, setActive] = useState(() => firstBox(boxes))
  const [status, setStatus] = useState('')
  const canvases = useRef(new Map())
  const drawing = useRef(null) // {id, type, key, index, points}
  const penAt = useRef(-Infinity)
  const timer = useRef(null)
  const pending = useRef(null) // index of the box waiting to be read
  const missed = useRef(new Set()) // keys once red, for the record
  // Candidates per strokes array (a new array each time the ink changes): "Vérifier" never reads a box twice.
  const readings = useRef(new WeakMap())
  const inkRef = useRef(ink)
  inkRef.current = ink
  const [size, setSize] = useState(76)
  const count = boxes.filter((b) => b.write).length
  const wrapRef = useRef(null)

  // The box size follows the pad's width: 4 a row on a phone (6 with big boxes off on an iPad), bigger on demand.
  useEffect(() => {
    const el = wrapRef.current
    if (!el) return undefined
    const fit = () => {
      const width = el.clientWidth || 320
      // A short word gets big squares; a sentence 4 a row on a phone, 5 on an iPad (2 and 3 when bigger).
      const most = big ? (width > 420 ? 3 : 2) : width > 420 ? 5 : 4
      const perRow = Math.min(most, Math.max(2, count))
      setSize(Math.max(64, Math.min(big ? 220 : 170, Math.floor((width - (perRow - 1) * 8) / perRow))))
    }
    fit()
    const observer = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(fit) : null
    observer?.observe(el)
    return () => observer?.disconnect()
  }, [big, count])

  // Crisp canvases: as many pixels as the screen shows, redrawn when the size changes.
  useEffect(() => {
    const ratio = (typeof window !== 'undefined' && window.devicePixelRatio) || 1
    boxes.forEach((b) => {
      const canvas = canvases.current.get(b.key)
      if (!canvas) return
      const px = Math.round(size * ratio)
      if (canvas.width !== px) {
        canvas.width = px
        canvas.height = px
      }
      draw(canvas, ink[b.key] ?? [])
    })
  }, [boxes, ink, size])

  useEffect(() => {
    onChange?.({ boxes, results: boxes.map((b) => results[b.key] ?? null), written: boxes.filter((b) => ink[b.key]?.length).length })
  }, [boxes, results, ink, onChange])

  useEffect(() => () => clearTimeout(timer.current), [])

  // No scroll while writing: a palm or a second finger landing between the squares (where the page may pan)
  // while a stroke is drawn, or just after the pen, does not move the page under the pen.
  useEffect(() => {
    const el = wrapRef.current
    if (!el) return undefined
    const hold = (event) => {
      if (event.cancelable && holdScroll({ drawing: drawing.current, penAt: penAt.current }, event.timeStamp)) event.preventDefault()
    }
    el.addEventListener('touchmove', hold, { passive: false })
    return () => el.removeEventListener('touchmove', hold)
  }, [])

  const readBox = useCallback(
    (index, strokesNow) => {
      const box = boxes[index]
      if (!box || !rec) return null
      const strokes = strokesNow ?? inkRef.current[box.key] ?? []
      if (!strokes.length) {
        setResults((r) => ({ ...r, [box.key]: undefined }))
        return null
      }
      let candidates = readings.current.get(strokes)
      if (!candidates) {
        candidates = rec.read(strokes, UNIT)
        readings.current.set(strokes, candidates)
      }
      const verdict = judge(box.char, candidates, rec.known, input)
      if (verdict.status === 'miss') missed.current.add(box.key)
      const result = nextResult({ missed: missed.current.has(box.key) }, verdict)
      setResults((r) => ({ ...r, [box.key]: result }))
      setStatus(
        result.status === 'ok'
          ? t(result.sure ? 'writing.box.okSure' : 'writing.box.okNear', { guess: result.guess })
          : result.status === 'miss'
            ? t('writing.box.miss', { guess: result.guess })
            : t('writing.box.unknown'),
      )
      return result
    },
    [boxes, rec, t, input],
  )

  const flush = useCallback(() => {
    clearTimeout(timer.current)
    const index = pending.current
    pending.current = null
    if (index !== null) readBox(index)
  }, [readBox])

  useImperativeHandle(ref, () => ({
    check() {
      clearTimeout(timer.current)
      pending.current = null
      const out = boxes.map((b, i) => {
        if (!b.write) return null
        const strokes = inkRef.current[b.key] ?? []
        if (!strokes.length) return null
        return readBox(i, strokes)
      })
      return { boxes, results: out }
    },
    // The verdicts so far, without reading the boxes still waiting (nothing shown, nothing heard).
    verdicts() {
      return { boxes, results: boxes.map((b) => results[b.key] ?? null) }
    },
    reset() {
      clearTimeout(timer.current)
      pending.current = null
      missed.current = new Set()
      setInk({})
      setResults({})
      setActive(firstBox(boxes))
    },
  }))

  const afterPause = (index) => {
    clearTimeout(timer.current)
    pending.current = index
    timer.current = setTimeout(() => {
      pending.current = null
      const result = readBox(index)
      if (!result) return
      // Read after a pause, not right after a tap: only once a tap has woken the audio (lib/sfx.js).
      const sound = verdictSound(result.status)
      if (sound) sfx(sound, { gesture: false })
      // The next box: the one right after if still blank, else the next box without a verdict.
      const after = boxes.findIndex((b, i) => i > index && b.write)
      const next = after !== -1 && !inkRef.current[boxes[after].key]?.length ? after : nextBox(boxes, boxes.map((b) => (inkRef.current[b.key]?.length ? {} : null)), index)
      if (next !== -1) setActive(next)
    }, AUTO_ADVANCE_MS)
  }

  const toUnit = (event, rect) => [((event.clientX - rect.left) / rect.width) * UNIT, ((event.clientY - rect.top) / rect.height) * UNIT]

  const handlers = (index) => {
    const box = boxes[index]
    return {
      onDown(event) {
        const now = event.timeStamp || performance.now()
        const action = pointerDown({ drawing: drawing.current, penAt: penAt.current }, event, now)
        if (event.pointerType === 'pen') penAt.current = now
        if (action === 'ignore') return
        event.preventDefault()
        if (action === 'replace' && drawing.current) {
          const old = drawing.current
          draw(canvases.current.get(old.key), inkRef.current[old.key] ?? [])
        }
        // Writing in another box: the one before is read now, without waiting for the pause.
        if (pending.current !== null && pending.current !== index) flush()
        else clearTimeout(timer.current)
        try {
          event.currentTarget.setPointerCapture?.(event.pointerId)
        } catch {
          // The browser no longer tracks this pointer: the stroke still draws while it stays on the box.
        }
        if (index !== active) sfx('tap')
        setActive(index)
        const p = toUnit(event, event.currentTarget.getBoundingClientRect())
        drawing.current = { id: event.pointerId, type: event.pointerType, key: box.key, index, points: [p] }
        draw(event.currentTarget, inkRef.current[box.key] ?? [], [p])
      },
      onMove(event) {
        if (event.pointerType === 'pen') penAt.current = event.timeStamp || performance.now()
        const current = drawing.current
        if (!current || current.id !== event.pointerId || current.key !== box.key) return
        const rect = event.currentTarget.getBoundingClientRect()
        const events = event.nativeEvent?.getCoalescedEvents?.() ?? []
        for (const e of events.length ? events : [event]) current.points.push(toUnit(e, rect))
        draw(event.currentTarget, inkRef.current[box.key] ?? [], current.points)
      },
      onUp(event) {
        if (event.pointerType === 'pen') penAt.current = event.timeStamp || performance.now()
        const current = drawing.current
        if (!current || current.id !== event.pointerId || current.key !== box.key) return
        drawing.current = null
        if (event.type !== 'pointerup') {
          draw(event.currentTarget, inkRef.current[box.key] ?? [])
          return
        }
        const strokes = [...(inkRef.current[box.key] ?? []), current.points]
        inkRef.current = { ...inkRef.current, [box.key]: strokes }
        setInk((all) => ({ ...all, [box.key]: strokes }))
        afterPause(index)
      },
    }
  }

  const undo = () => {
    const box = boxes[active]
    if (!box) return
    const strokes = (inkRef.current[box.key] ?? []).slice(0, -1)
    inkRef.current = { ...inkRef.current, [box.key]: strokes }
    setInk((all) => ({ ...all, [box.key]: strokes }))
    clearTimeout(timer.current)
    pending.current = null
    if (strokes.length) afterPause(active)
    else setResults((r) => ({ ...r, [box.key]: undefined }))
  }

  const clearBox = () => {
    const box = boxes[active]
    if (!box) return
    inkRef.current = { ...inkRef.current, [box.key]: [] }
    setInk((all) => ({ ...all, [box.key]: [] }))
    setResults((r) => ({ ...r, [box.key]: undefined }))
    clearTimeout(timer.current)
    pending.current = null
  }

  // Boxes grouped by word, so a word's kana switch sits under its own boxes.
  const groups = []
  boxes.forEach((b, i) => {
    // Punctuation stays with the word before it, so it never starts a line of its own.
    const join = groups.length && (groups.at(-1).token === b.token || !b.write)
    if (!join) groups.push({ token: b.token, items: [] })
    groups.at(-1).items.push(i)
  })
  const writable = boxes.filter((b) => b.write)
  const order = new Map(writable.map((b, n) => [b.key, n]))
  const activeBox = boxes[active]

  return (
    <div className="wpad" ref={wrapRef}>
      <div className="wpad__row">
        {groups.map((g) => {
          const tok = tokens[g.token]
          const f = formsOf(tok)
          const switchable = onToggleForm && f.both && tok.accept_kana
          const kana = forms[g.token] === 'kana'
          return (
            <div key={g.token} className="wpad__word">
              <div className="wpad__boxes">
                {g.items.map((i) => {
                  const b = boxes[i]
                  if (!b.write) {
                    return (
                      <span key={b.key} className="wpad__punct" lang="ja" style={{ '--wbox': `${size}px` }}>
                        {b.char}
                      </span>
                    )
                  }
                  const h = handlers(i)
                  return (
                    <Box
                      key={b.key}
                      box={b}
                      index={order.get(b.key)}
                      total={writable.length}
                      active={i === active}
                      strokes={ink[b.key] ?? []}
                      result={results[b.key]}
                      revealed={revealed}
                      shadow={shadow}
                      size={size}
                      onDown={h.onDown}
                      onMove={h.onMove}
                      onUp={h.onUp}
                      canvasRef={(el) => {
                        if (el) canvases.current.set(b.key, el)
                        else canvases.current.delete(b.key)
                      }}
                    />
                  )
                })}
              </div>
              {switchable && (
                <button
                  type="button"
                  className="wpad__form"
                  style={{ '--wbox': `${size}px` }}
                  aria-label={t(kana ? 'writing.form.toKanji' : 'writing.form.toKana', { word: kana ? f.kana : f.kanji })}
                  onClick={() => onToggleForm(g.token)}
                >
                  <span lang="ja" className={kana ? '' : 'wpad__form-on'}>
                    漢字
                  </span>
                  <span lang="ja" className={kana ? 'wpad__form-on' : ''}>
                    かな
                  </span>
                </button>
              )}
            </div>
          )
        })}
      </div>
      <p className="wpad__status" role="status">
        {revealed ? '' : status}
      </p>
      <div className="wpad__tools" hidden={revealed}>
        <button type="button" className="kanji-ctl" onClick={undo} disabled={!activeBox || !ink[activeBox.key]?.length}>
          {t('writing.undo')}
        </button>
        <button type="button" className="kanji-ctl kanji-ctl--quiet" onClick={clearBox} disabled={!activeBox || !ink[activeBox.key]?.length}>
          {t('writing.clear')}
        </button>
      </div>
    </div>
  )
})

export default WritingPad
