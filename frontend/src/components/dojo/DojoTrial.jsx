import { useCallback, useEffect, useRef, useState } from 'react'
import { useT } from '../../i18n/index.js'
import { play, stop } from '../../lib/audio.js'
import { pitchMarks, sourceFor } from '../../lib/dojo.js'
import Art from '../Art.jsx'
import { ChoiceMark, ChoiceVerdict, choiceClass, choiceState } from '../Choice.jsx'
import { liftLoops } from '../../lib/motion.js'
import { sfxVerdict } from '../../lib/sfx.js'
import Icon from '../Icon.jsx'
import './Dojo.css'

const GAP_MS = 350 // between the three sounds of an odd-one-out

// Plays urls one after the other; onStep(i) as each starts, onStep(-1) at the end.
// Returns a cancel function. A failed file calls onError and stops the sequence.
function playSequence(urls, { onStep, onError }) {
  let cancelled = false
  let timer = null
  const at = (i) => {
    if (cancelled) return
    if (i >= urls.length) {
      onStep?.(-1)
      return
    }
    onStep?.(i)
    play(urls[i], {
      onEnd: () => {
        timer = setTimeout(() => at(i + 1), GAP_MS)
      },
      onError: () => {
        if (cancelled) return
        onStep?.(-1)
        onError?.()
      },
    })
  }
  at(0)
  return () => {
    cancelled = true
    clearTimeout(timer)
  }
}

export function voiceName(index, voice) {
  return index?.voices?.find((v) => v.id === voice)?.name ?? voice
}

function WordFace({ word, showPitch }) {
  const marks = showPitch ? pitchMarks(word.reading, word.accent) : null
  return (
    <>
      <span className="dojo-answer__kana" lang="ja" aria-hidden="true">
        {marks ?? word.reading}
      </span>
      <span className="dojo-answer__sub" aria-hidden="true">
        {word.jp !== word.reading && (
          <span className="dojo-answer__jp" lang="ja">
            {word.jp}
          </span>
        )}
        <span className="dojo-answer__meaning">{word.meaning}</span>
      </span>
    </>
  )
}

// One trial: listen, answer, see and hear the difference. The caller owns the round.
// `trial`: from buildRound; `words`: Map slug -> word; `choice`: null until answered.
// `keys`: listen to the keyboard (the dojo screen; not the Labo demo, inside a long page).
// `startToken`: changing it plays the trial (the caller bumps it from a tap, as browsers require).
export default function DojoTrial({ trial, words, index, choice, onAnswer, onNext, nextLabel, onSkip, keys = false, startToken }) {
  const t = useT()
  const [playingSlot, setPlayingSlot] = useState(-1)
  const [failed, setFailed] = useState(false)
  const cancel = useRef(null)
  const nextRef = useRef(null)
  const listenRef = useRef(null)
  // The drum's beat while a word plays, as a Web Animation (motion.js): no main-thread frame at each beat.
  const beating = playingSlot !== -1
  useEffect(() => (beating ? liftLoops(listenRef.current) : undefined), [beating])
  const pairWords = trial.pair.words.map((slug) => words.get(slug))
  const pitch = trial.pair.contrast === 'pitch'
  const odd = trial.kind === 'odd'
  const answered = choice !== null && choice !== undefined

  const listen = useCallback(() => {
    cancel.current?.()
    setFailed(false)
    const urls = odd
      ? trial.slots.map((s) => sourceFor(words.get(s.slug), s.voice))
      : [sourceFor(words.get(trial.target), trial.voice)]
    cancel.current = playSequence(urls, { onStep: setPlayingSlot, onError: () => setFailed(true) })
  }, [odd, trial, words])

  // Play when the caller asks (a tap started this trial), and stop when the trial goes away.
  useEffect(() => {
    if (startToken) listen()
    listenRef.current?.focus({ preventScroll: true })
    return () => {
      cancel.current?.()
      stop()
    }
  }, [startToken, listen])

  useEffect(() => {
    if (answered) nextRef.current?.focus({ preventScroll: true })
  }, [answered])

  const answer = useCallback(
    (value) => {
      if (answered) return
      cancel.current?.()
      setPlayingSlot(-1)
      sfxVerdict(odd ? trial.slots[value]?.slug === trial.target : value === trial.target)
      onAnswer(value)
    },
    [answered, onAnswer, odd, trial],
  )

  useEffect(() => {
    if (!keys) return undefined
    const onKey = (event) => {
      if (event.altKey || event.ctrlKey || event.metaKey) return
      const n = Number(event.key)
      const count = odd ? 3 : pairWords.length
      if (n >= 1 && n <= count && !answered) {
        event.preventDefault()
        answer(odd ? n - 1 : pairWords[n - 1].slug)
      } else if (event.key === 'r' || event.key === 'R') {
        event.preventDefault()
        listen()
      } else if (event.key === 'Enter' && answered && document.activeElement?.tagName !== 'BUTTON') {
        event.preventDefault()
        onNext?.()
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [keys, odd, pairWords, answered, answer, listen, onNext])

  const right = answered && (odd ? trial.slots[choice]?.slug === trial.target : choice === trial.target)
  const target = words.get(trial.target)
  const oddIndex = odd ? trial.slots.findIndex((s) => s.slug === trial.target) : -1
  const other = odd ? words.get(trial.slots.find((s) => s.slug !== trial.target).slug) : null
  const shown = (w) => (pitch ? `${w.jp} ${pitchMarks(w.reading, w.accent)}` : w.reading)

  return (
    <section className="dojo-trial" aria-labelledby="dojo-ask">
      <p className="dojo-trial__contrast">{t(`dojo.contrast.${trial.pair.contrast}`)}</p>

      <button
        ref={listenRef}
        type="button"
        className={`dojo-drum${playingSlot !== -1 ? ' dojo-drum--playing' : ''}`}
        onClick={listen}
        aria-label={odd ? t('dojo.listenThree') : t('dojo.listen')}
      >
        <span className="dojo-drum__skin" aria-hidden="true">
          <Icon name="speaker" size={34} strokeWidth={2.4} />
        </span>
        <span className="dojo-drum__label">{odd ? t('dojo.listenThree') : answered ? t('dojo.listenAgain') : t('dojo.listen')}</span>
      </button>

      <h2 id="dojo-ask" className="dojo-trial__ask">
        {odd ? t('dojo.askOdd') : t('dojo.askPick')}
      </h2>
      {pitch && !odd && <p className="dojo-trial__hint">{t('dojo.pitchHint')}</p>}

      {odd ? (
        <div className="dojo-answers dojo-answers--odd">
          {trial.slots.map((slot, i) => {
            const word = words.get(slot.slug)
            const state = choiceState({ answered, chosen: i === choice, right: i === oddIndex })
            return (
              <button
                key={i}
                type="button"
                className={`dojo-answer dojo-answer--slot ${choiceClass(state)}${playingSlot === i ? ' dojo-answer--playing' : ''}`}
                onClick={() => answer(i)}
                disabled={answered}
                aria-label={t('dojo.slotLabel', { n: i + 1 })}
              >
                <span className="dojo-answer__num" aria-hidden="true">
                  {i + 1}
                </span>
                <span className="dojo-answer__kana" aria-hidden="true">
                  {t('dojo.slot', { n: i + 1 })}
                </span>
                {answered && (
                  <span className="dojo-answer__meaning" lang="ja">
                    {shown(word)}
                  </span>
                )}
                <ChoiceMark state={state} />
              </button>
            )
          })}
        </div>
      ) : (
        <div className={`dojo-answers dojo-answers--${pairWords.length}`}>
          {pairWords.map((word, i) => {
            const state = choiceState({ answered, chosen: word.slug === choice, right: word.slug === trial.target })
            return (
              <button
                key={word.slug}
                type="button"
                className={`dojo-answer ${choiceClass(state)}`}
                onClick={() => answer(word.slug)}
                disabled={answered}
                aria-label={t('dojo.answerLabel', { reading: pitch ? word.jp : word.reading, meaning: word.meaning })}
              >
                <span className="dojo-answer__num" aria-hidden="true">
                  {i + 1}
                </span>
                <WordFace word={word} showPitch={pitch} />
                <ChoiceMark state={state} />
              </button>
            )
          })}
        </div>
      )}

      <div className="dojo-feedback" aria-live="polite">
        {failed && !answered && (
          <div className="dojo-feedback__failed">
            <p>{t('dojo.audioFailed')}</p>
            {onSkip && (
              <button type="button" className="btn btn--paper btn--sm" onClick={onSkip}>
                <span>{t('dojo.skip')}</span>
              </button>
            )}
          </div>
        )}
        {answered && (
          <div className={`dojo-feedback__card dojo-feedback__card--${right ? 'right' : 'wrong'}`}>
            <Art name={right ? 'kon-correct' : 'kon-again'} className="dojo-feedback__kon" decorative once />
            <div className="dojo-feedback__text">
              <ChoiceVerdict
                right={right}
                answer={odd ? t('dojo.slot', { n: oddIndex + 1 }) : shown(target)}
                live={false}
                className="dojo-feedback__verdict"
              >
                {odd
                  ? right
                    ? t('dojo.oddRight', { n: oddIndex + 1, word: shown(target) })
                    : t('dojo.oddWrong', { n: oddIndex + 1, word: shown(target), other: shown(other) })
                  : null}
              </ChoiceVerdict>
              <p className="dojo-feedback__compare">{t('dojo.compare')}</p>
              <div className="dojo-compare">
                {pairWords.map((word) => (
                  <button
                    key={word.slug}
                    type="button"
                    className="dojo-compare__btn"
                    onClick={() => {
                      cancel.current?.()
                      play(sourceFor(word, trial.voice))
                    }}
                    aria-label={t('dojo.compareWord', { word: pitch ? word.jp : word.reading })}
                  >
                    <Icon name="speaker" size={18} />
                    <span lang="ja">{pitch ? `${word.jp} ${pitchMarks(word.reading, word.accent)}` : word.reading}</span>
                  </button>
                ))}
              </div>
              <p className="dojo-feedback__voice">{t('dojo.voiceOf', { name: voiceName(index, trial.voice) })}</p>
            </div>
          </div>
        )}
      </div>

      {answered && onNext && (
        <button ref={nextRef} type="button" className="btn btn--primary btn--md btn--block dojo-next" onClick={onNext}>
          <span>{nextLabel ?? t('dojo.next')}</span>
        </button>
      )}
    </section>
  )
}
