// One written item, step by step (Écrire, pas à pas, docs/superpowers/specs/2026-12-03-ecrire-progressif-design.md),
// shared by the writing screens and the day's writing slot of the session (Écrire, le parcours,
// docs/superpowers/specs/2026-12-06-ecrire-parcours-design.md).
import { useCallback, useMemo, useRef, useState } from 'react'
import { postWritingAttempt, postWritingReview } from '../../api.js'
import Banner from '../Banner.jsx'
import Button from '../Button.jsx'
import DemoInput from '../labo/DemoInput.jsx'
import WritingPad, { useRecognizer } from './WritingPad.jsx'
import { useT } from '../../i18n/index.js'
import { errorMessage } from '../../lib/errors.js'
import { formatInterval } from '../../lib/format.js'
import { RATINGS, ratingLabel } from '../../lib/review.js'
import {
  attemptChars,
  defaultForms,
  INPUTS,
  isKanji,
  planSteps,
  ratingCap,
  readInput,
  recallChars,
  recordsMisses,
  saveInput,
  suggestedRating,
  targetText,
  typedMatches,
} from '../../lib/writing.js'
import { RATE_SOUNDS, sfx, sfxVerdict } from '../../lib/sfx.js'
import { track } from '../../lib/track.js'

// "Je trace au : doigt / stylet / souris": how lenient the recogniser is, chosen in the game, kept on the device.
export function useWritingInput() {
  const [input, setInput] = useState(() => readInput())
  const choose = useCallback((value) => {
    saveInput(value)
    setInput(value)
  }, [])
  return [input, choose]
}

function InputChoice({ input, onChange }) {
  const t = useT()
  return (
    <fieldset className="writing-input">
      <legend>{t('writing.input.label')}</legend>
      <span className="writing-input__options">
        {INPUTS.map((value) => (
          <button
            key={value}
            type="button"
            className="writing-input__option"
            aria-pressed={input === value}
            onClick={() => {
              if (value !== input) sfx('tap')
              onChange(value)
            }}
          >
            {t(`writing.input.${value}`)}
          </button>
        ))}
      </span>
    </fieldset>
  )
}

// The steps of one item: 影 a trace over the shadow, 書 a writing from memory; done, now, to come.
function Steps({ steps, index }) {
  const t = useT()
  if (steps.length < 2) return null
  return (
    <ol className="writing-steps" aria-label={t('writing.steps.label')}>
      {steps.map((step, i) => (
        <li
          key={i}
          className={i < index ? 'writing-steps--done' : i === index ? 'writing-steps--now' : undefined}
          aria-current={i === index ? 'step' : undefined}
          aria-label={t(step === 'trace' ? 'writing.steps.traceAria' : 'writing.steps.recallAria', { n: i + 1 })}
        >
          <span lang="ja" aria-hidden="true">
            {step === 'trace' ? '影' : '書'}
          </span>
        </li>
      ))}
    </ol>
  )
}

// The four buttons of the session after the last step; above the cap (the shadow's malus) they are greyed.
function Ratings({ intervals, cap, suggested, busy, onRate }) {
  const t = useT()
  return (
    <div className="writing-ratings" role="group" aria-label={t('session.howDidItGo')}>
      {RATINGS.map(({ value }) => {
        const off = value > cap
        return (
          <Button
            key={value}
            variant={value === suggested ? 'primary' : 'indigo'}
            className={value === suggested ? 'writing-ratings__suggested' : undefined}
            sub={formatInterval(intervals?.[String(value)])}
            aria-disabled={off || busy ? true : undefined}
            onClick={() => !off && !busy && onRate(value)}
          >
            {ratingLabel(value)}
          </Button>
        )
      })}
      <p className="writing-ratings__note">{t(cap < 4 ? (cap === 1 ? 'writing.rate.shadowAgain' : 'writing.rate.shadowHard') : 'writing.rate.how')}</p>
    </div>
  )
}

// One written item, step by step (Écrire, pas à pas): traces over the shadow while it is new, then writings from
// memory; each step is checked square by square; after the last one, the learner rates it (FSRS, its own card).
// target: {key, itemKey, kind: 'kanji' | 'word' | 'expression' | 'sentence', stage, intervals, tokens,
// mode: 'dictation' | 'copy' | 'french'}. `children`: the prompt above the pad, or a function of the step ('trace' or
// 'recall') and whether the answer is shown. onNext(result): after the rating, with the server's answer
// ({key, stage, rating, due, intervals}).
export default function Exercise({ target, exercise, input, onInput, onNext, children }) {
  const t = useT()
  const { rec, failed, retry } = useRecognizer()
  const steps = useMemo(() => planSteps(target.stage, target.kind), [target.stage, target.kind])
  const [step, setStep] = useState(0)
  const [forms, setForms] = useState(() => defaultForms(target.tokens, target.mode))
  const [checked, setChecked] = useState(null) // {chars, ok, total, missedKanji, typed?}
  const [keys, setKeys] = useState(false)
  const [typed, setTyped] = useState('')
  const [big, setBig] = useState(target.kind === 'kanji') // a kanji alone: one big square
  const [written, setWritten] = useState(0)
  const [banner, setBanner] = useState('')
  const [shadowNow, setShadowNow] = useState(false) // the shadow shown during this step from memory
  const [shadowUsed, setShadowUsed] = useState(false) // ...during any step of this item: the malus
  const [recalled, setRecalled] = useState([]) // the verdicts of the steps from memory
  const [busy, setBusy] = useState(false)
  const pad = useRef(null)
  const typedRef = useRef(null)
  const startedAt = useRef(Date.now())

  const kind = steps[step]
  const last = step >= steps.length - 1
  const shadow = kind === 'trace' || shadowNow
  const toggle = (i) => setForms((f) => f.map((x, k) => (k === i ? (x === 'kana' ? 'kanji' : 'kana') : x)))
  const onChange = useCallback((state) => setWritten(state.written), [])

  const check = () => {
    const { boxes, results } = pad.current.check()
    // From memory, a square left empty is a miss too (the learner did not know it); a trace counts only what was read.
    const chars = kind === 'recall' ? recallChars(boxes, results) : attemptChars(boxes, results)
    const ok = chars.filter((c) => c.ok).length
    const missedKanji = [...new Set(chars.filter((c) => !c.ok && isKanji(c.char)).map((c) => c.char))]
    // Kanji the recogniser has no pattern for (碗, 鎧, 兜, 輿): never counted, compared by eye with the tracing pad.
    const unread = [...new Set(boxes.filter((b, i) => results[i]?.status === 'unknown').map((b) => b.char))]
    setChecked({ chars, ok, total: boxes.filter((b) => b.write).length, missedKanji, unread })
    if (kind === 'recall') setRecalled((r) => [...r, ...chars])
    if (chars.length) sfxVerdict(ok === chars.length)
    track('writing_done', {
      feature: 'writing',
      props: {
        exercise, boxes: boxes.filter((b) => b.write).length, ok, via: 'pen', input, step: kind, stage: target.stage,
        shadow: shadow, ms: Date.now() - startedAt.current,
      },
    })
    // Only a step from memory without the shadow says what is known: "Les kanji que je rate" counts those (with the
    // shadow, they were recorded when it was shown).
    if (chars.length && recordsMisses(kind, shadowNow)) record(chars)
  }

  const checkTyped = (value = typed) => {
    const good = typedMatches(value, target.tokens)
    setChecked({ chars: [], ok: good ? 1 : 0, total: 1, missedKanji: [], typed: good ? 'ok' : 'miss' })
    setRecalled((r) => [...r, { char: '', ok: good }])
    sfxVerdict(good)
    track('writing_done', { feature: 'writing', props: { exercise, boxes: 0, ok: good ? 1 : 0, via: 'keys', step: kind, stage: target.stage } })
  }

  const clearStep = () => {
    pad.current?.reset()
    typedRef.current?.clear?.()
    setTyped('')
    setChecked(null)
    setShadowNow(false)
    startedAt.current = Date.now()
  }

  // The same step again: what it recorded from memory stays recorded.
  const again = () => clearStep()

  const nextStep = () => {
    clearStep()
    setKeys(false)
    setStep((n) => n + 1)
  }

  const record = (chars) => postWritingAttempt(exercise, chars).catch((e) => setBanner(errorMessage(e)))

  // Showing the shadow while writing from memory gives up on the squares not yet right: they are recorded as missed
  // now (the check that follows records nothing more).
  const showShadow = () => {
    if (kind === 'recall' && !shadowNow && pad.current) {
      const { boxes, results } = pad.current.verdicts()
      const chars = recallChars(boxes, results)
      if (chars.length) record(chars)
    }
    sfx('flip')
    setShadowNow(true)
    setShadowUsed(true)
  }

  const cap = ratingCap(target.stage, shadowUsed)
  const rate = async (rating) => {
    setBusy(true)
    sfx(RATE_SOUNDS[rating])
    try {
      const result = await postWritingReview(target.itemKey, rating, shadowUsed)
      onNext(result)
    } catch (e) {
      setBanner(errorMessage(e))
      setBusy(false)
    }
  }

  const answer = targetText(target.tokens, forms)
  const finished = checked && last
  const shown = steps.filter((x) => x === kind)
  const nth = steps.slice(0, step + 1).filter((x) => x === kind).length
  return (
    <>
      <Banner>{banner}</Banner>
      {typeof children === 'function' ? children(kind, Boolean(finished)) : children}
      <section className="kanji-screen__paper writing-paper" aria-label={t('writing.padLabel')}>
        <Steps steps={steps} index={step} />
        <p className="writing-step__title" aria-live="polite">
          {t(kind === 'trace' ? 'writing.steps.trace' : 'writing.steps.recall', { n: nth, total: shown.length })}
        </p>
        <p className="writing-step__how">
          {t(kind === 'trace' ? 'writing.steps.traceHow' : shadowNow ? 'writing.steps.shadowHow' : 'writing.steps.recallHow')}
        </p>
        {!checked && <InputChoice input={input} onChange={onInput} />}
        {failed ? (
          <div>
            <p className="kanji-error">{t('writing.loadFailed')}</p>
            <button type="button" className="kanji-ctl" onClick={retry}>
              {t('common.retry')}
            </button>
          </div>
        ) : keys ? (
          <div className="writing-keys">
            <DemoInput ref={typedRef} id={`typed-${target.key}-${step}`} label={t('writing.keys.label')} onValue={setTyped} onEnter={checkTyped} autoFocus />
            <p className="muted writing-keys__note">{t('writing.keys.note')}</p>
          </div>
        ) : !rec ? (
          <p className="kanji-note">{t('writing.loading')}</p>
        ) : (
          <WritingPad
            key={`${target.key}:${step}`}
            ref={pad}
            tokens={target.tokens}
            forms={forms}
            onToggleForm={checked || kind === 'trace' ? null : toggle}
            rec={rec}
            revealed={Boolean(finished)}
            shadow={shadow}
            input={input}
            big={big}
            onChange={onChange}
          />
        )}
        {!checked && kind === 'recall' && !shadowNow && !keys && (
          <>
            <button type="button" className="kanji-ctl kanji-ctl--quiet writing-shadow-btn" onClick={showShadow}>
              {t('writing.shadow.show')}
            </button>
            <p className="writing-shadow-note">{t(target.stage === 'review' ? 'writing.shadow.noteAgain' : 'writing.shadow.noteHard')}</p>
          </>
        )}
        {checked && (
          <div className={`writing-result writing-result--${checked.typed ?? (checked.ok === checked.chars.length ? 'ok' : 'miss')}`} role="status">
            {finished && (
              <p className="writing-result__answer" lang="ja">
                {target.text ?? answer}
              </p>
            )}
            {checked.typed ? (
              <p>{t(checked.typed === 'ok' ? 'writing.result.typedOk' : 'writing.result.typedMiss')}</p>
            ) : checked.chars.length ? (
              <p>{t('writing.result.firstTry', { ok: checked.ok, n: checked.chars.length })}</p>
            ) : checked.unread?.length ? null : (
              <p>{t('writing.result.nothing')}</p>
            )}
            {checked.unread?.length > 0 && (
              <div className="kanji-buttons writing-result__unread">
                <span className="kanji-buttons__label">{t('writing.result.unread')}</span>
                {checked.unread.map((c) => (
                  <a key={c} className="kanji-buttons__btn" lang="ja" href={`#/kanji/${encodeURIComponent(c)}?from=writing`} aria-label={t('kanji.seeAria', { char: c })}>
                    {c}
                  </a>
                ))}
              </div>
            )}
            {finished && checked.missedKanji.length > 0 && (
              <div className="kanji-buttons">
                <span className="kanji-buttons__label">{t('writing.result.seeKanji')}</span>
                {checked.missedKanji.map((c) => (
                  <a key={c} className="kanji-buttons__btn" lang="ja" href={`#/kanji/${encodeURIComponent(c)}?from=writing`} aria-label={t('kanji.seeAria', { char: c })}>
                    {c}
                  </a>
                ))}
              </div>
            )}
          </div>
        )}
        <div className="writing-actions">
          {finished ? (
            <>
              <Ratings intervals={target.intervals} cap={cap} suggested={suggestedRating(recalled, cap)} busy={busy} onRate={rate} />
            </>
          ) : checked ? (
            <>
              <Button variant="primary" block onClick={nextStep}>
                {t(steps[step + 1] === 'trace' ? 'writing.steps.nextTrace' : 'writing.steps.nextRecall')}
              </Button>
              <button type="button" className="kanji-ctl kanji-ctl--quiet" onClick={again}>
                {t('writing.again')}
              </button>
            </>
          ) : keys ? (
            <Button variant="primary" block onClick={() => checkTyped()} disabled={!typed.trim()}>
              {t('writing.check')}
            </Button>
          ) : (
            <Button variant="primary" block onClick={check} disabled={!rec || written === 0}>
              {t('writing.check')}
            </Button>
          )}
        </div>
        {!checked && (
          <div className="writing-options">
            {!keys && (
              <button type="button" className="kanji-ctl kanji-ctl--quiet" aria-pressed={big} onClick={() => setBig((b) => !b)}>
                {t(big ? 'writing.smallBoxes' : 'writing.bigBoxes')}
              </button>
            )}
            {kind === 'recall' && (
              <button type="button" className="kanji-ctl kanji-ctl--quiet" aria-pressed={keys} onClick={() => setKeys((k) => !k)}>
                {t(keys ? 'writing.keys.back' : 'writing.keys.open')}
              </button>
            )}
          </div>
        )}
      </section>
    </>
  )
}

