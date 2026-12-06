// The day's writing slot (Écrire, le parcours, docs/superpowers/specs/2026-12-06-ecrire-parcours-design.md): in the
// session after the cards (mode 'session'), or replayed from Pratiquer (mode 'practice'). It offers first (never in
// the way: "Pas maintenant", "Pas ici"), then writes the queue of GET /api/writing/today one item after the other,
// with "J'arrête ici" always in sight, and stops between two items once the day's budget is spent. In the session, the
// day is recorded as the slot starts (POST /api/session/complete, the same as the end's button): writing never holds
// back the day's lantern, even when the app is closed in the middle; the seals it unlocks fall once the slot is over.
import { useCallback, useEffect, useRef, useState } from 'react'
import { closeWritingSlot, completeSession } from '../../api.js'
import Button from '../Button.jsx'
import PathItem from './PathItem.jsx'
import { useWritingInput } from './Exercise.jsx'
import { useT } from '../../i18n/index.js'
import { sfx } from '../../lib/sfx.js'
import { announceUnlocked } from '../../lib/unlocked.js'
import { track } from '../../lib/track.js'
import {
  afterRating,
  estimateMinutes,
  minutesWritten,
  overBudget,
  parisDay,
  readSlot,
  saveSlot,
  summary,
} from '../../lib/writingPath.js'

const TICK_MS = 1000
const KIND_ORDER = ['kanji', 'expression', 'sentence', 'word']

function Offer({ items, minutes, leftMs, onStart, onSkip }) {
  const t = useT()
  const { due, kinds } = summary(items)
  const fresh = KIND_ORDER.filter((k) => kinds[k]).map((k) => t(`ecrire.kind.${k}`, { n: kinds[k] }))
  return (
    <section className="card writing-slot writing-slot--offer" aria-labelledby="writing-slot-title">
      <div className="writing-slot__head">
        <span className="writing-hub__seal" lang="ja" aria-hidden="true">
          書
        </span>
        <h2 id="writing-slot-title" className="writing-slot__title">
          {t('ecrire.slot.title')}
        </h2>
      </div>
      <p className="muted">{t('ecrire.slot.intro')}</p>
      <ul className="writing-slot__what">
        {due > 0 && <li>{t('ecrire.slot.due', { n: due })}</li>}
        {fresh.length > 0 && <li>{t('ecrire.slot.new', { list: fresh.join(', ') })}</li>}
        {minutes > 0 && <li>{t('ecrire.slot.about', { n: estimateMinutes(items, leftMs) })}</li>}
      </ul>
      <Button variant="primary" size="lg" block onClick={onStart}>
        {t('ecrire.slot.start')}
      </Button>
      <Button variant="paper" block onClick={() => onSkip('skip')}>
        {t('ecrire.slot.later')}
      </Button>
      <button type="button" className="link-action writing-slot__elsewhere" onClick={() => onSkip('elsewhere')}>
        {t('ecrire.slot.elsewhere')}
      </button>
      <p className="writing-slot__note muted">{t('ecrire.slot.laterNote')}</p>
    </section>
  )
}

function Done({ reason, written, onContinue }) {
  const t = useT()
  const line = reason === 'budget' ? 'ecrire.slot.doneBudget' : reason === 'stopped' ? 'ecrire.slot.doneStopped' : 'ecrire.slot.doneAll'
  return (
    <section className="card writing-slot writing-slot--done" aria-labelledby="writing-slot-done" role="status">
      <h2 id="writing-slot-done" className="writing-slot__title">
        {t('ecrire.slot.doneTitle')}
      </h2>
      <p>{t(line)}</p>
      {written > 0 && <p className="muted">{t('ecrire.slot.written', { n: written })}</p>}
      <Button variant="primary" size="lg" block onClick={onContinue} autoFocus>
        {t('ecrire.slot.continue')}
      </Button>
    </section>
  )
}

// slot: {minutes, items} of GET /api/writing/today. onDone(): the slot is over (the session goes on to its end).
export default function WritingSlot({ slot, mode = 'session', onDone }) {
  const t = useT()
  const minutes = slot?.minutes ?? 15
  const [kept, setKept] = useState(() => readSlot(parisDay()))
  // offer | writing | done; a slot begun today in the session goes on (a reload, the browser's back) without asking again.
  const [phase, setPhase] = useState(() => (mode === 'session' && !kept.started ? 'offer' : 'writing'))
  const [queue, setQueue] = useState(() => slot?.items ?? [])
  const [index, setIndex] = useState(0)
  const [reason, setReason] = useState('all')
  const [written, setWritten] = useState(0)
  const [input, setInput] = useWritingInput()
  const last = useRef(0)
  const keptRef = useRef(kept)
  keptRef.current = kept
  const unlocked = useRef([]) // seals unlocked by the day recorded as the slot started, announced once it is over

  useEffect(() => () => announceUnlocked(unlocked.current), [])

  const log = useCallback(
    (action, extra = {}) => track('writing_slot', { feature: 'writing', props: { action, mode, minutes, ...extra } }),
    [mode, minutes],
  )

  // The time written, page visible only, counted on the device for the Paris day.
  useEffect(() => {
    if (phase !== 'writing') return undefined
    last.current = Date.now()
    const id = window.setInterval(() => {
      const now = Date.now()
      const step = Math.min(now - last.current, 5 * TICK_MS)
      last.current = now
      if (document.visibilityState !== 'visible') return
      setKept((k) => {
        const next = { ...k, day: parisDay(), ms: (k.day === parisDay() ? k.ms : 0) + step }
        saveSlot(next)
        return next
      })
    }, TICK_MS)
    return () => window.clearInterval(id)
  }, [phase])

  // In the session, a slot over is over for the day, here and on the learner's other devices; from Pratiquer, the
  // session may still offer what is left.
  const closeDay = (action) => {
    const next = { ...keptRef.current, closed: true }
    saveSlot(next)
    setKept(next)
    closeWritingSlot(action).catch(() => {})
  }

  const close = (why) => {
    if (mode === 'session') closeDay(why === 'stopped' ? 'stop' : why === 'budget' ? 'budget' : 'done')
    setReason(why)
    setPhase('done')
  }

  const start = () => {
    sfx('tap')
    log('start', { items: queue.length })
    const next = { ...keptRef.current, started: true }
    saveSlot(next)
    setKept(next)
    completeSession()
      .then((week) => {
        if (Array.isArray(week?.unlocked)) unlocked.current = [...unlocked.current, ...week.unlocked]
      })
      .catch(() => {}) // the end's button records it again
    setPhase('writing')
  }

  const skip = (why) => {
    log(why)
    closeDay(why === 'elsewhere' ? 'elsewhere' : 'skip')
    onDone?.()
  }

  const stop = () => {
    log('stop', { written })
    close('stopped')
  }

  const next = (result) => {
    const nextQueue = afterRating(queue, index, result)
    setQueue(nextQueue)
    setWritten((n) => n + 1)
    if (index + 1 >= nextQueue.length) {
      log('done', { written: written + 1 })
      close('all')
    } else if (mode === 'session' && overBudget(keptRef.current.ms, minutes)) {
      // In the session only: from Pratiquer the budget is shown, never in the way.
      log('budget', { written: written + 1 })
      close('budget')
    } else setIndex(index + 1)
  }

  if (!queue.length) {
    return (
      <section className="card writing-slot">
        <p>{t('ecrire.slot.empty')}</p>
      </section>
    )
  }

  if (phase === 'offer') {
    return <Offer items={queue} minutes={minutes} leftMs={minutes * 60000 - kept.ms} onStart={start} onSkip={skip} />
  }

  if (phase === 'done') {
    return (
      <Done
        reason={reason}
        written={written}
        onContinue={() => onDone?.()}
      />
    )
  }

  const item = queue[index]
  const n = minutesWritten(kept.ms)
  return (
    <div className="writing-slot writing-slot--writing">
      <div className="writing-slot__bar">
        <p className="writing-slot__clock" aria-live="off">
          {minutes > 0 ? t('ecrire.slot.clock', { n, total: minutes }) : t('ecrire.slot.clockFree', { n })}
          <span className="writing-slot__count"> · {t('ecrire.slot.count', { n: index + 1, total: queue.length })}</span>
        </p>
        <button type="button" className="kanji-ctl writing-slot__stop" onClick={stop}>
          {t('ecrire.slot.stop')}
        </button>
      </div>
      {item.again && <p className="writing-slot__again muted">{t('ecrire.slot.requeued')}</p>}
      <PathItem key={`${item.key}:${index}`} item={item} round={index} input={input} onInput={setInput} onNext={next} />
    </div>
  )
}
