import { useRef, useState } from 'react'
import { useT } from '../../i18n/index.js'
import { wordUrl } from '../../lib/audio.js'
import { answerOf, localResult, promptKey, wordsClass } from '../../lib/twins.js'
import Button from '../Button.jsx'
import SpeakerButton from '../SpeakerButton.jsx'
import './TwinsRound.css'

function Parts({ parts, className }) {
  return (
    <span className={className} lang="ja">
      {parts.map((p, i) => (
        <span key={i} className={p.shared ? 'twins-char twins-char--shared' : 'twins-char twins-char--key'}>
          {p.t}
        </span>
      ))}
    </span>
  )
}

// The words side by side: the shared part dimmed, what tells them apart in vermilion with its keyword.
export function Contrast({ round, audio = true }) {
  const t = useT()
  return (
    <>
      <ul className={wordsClass(round.words.length)}>
        {round.words.map((w) => (
          <li key={w.slug} className="twins-word">
            <Parts parts={w.parts} className="twins-word__jp" />
            <Parts parts={w.reading_parts} className="twins-word__reading" />
            <span className="twins-word__meaning">{w.meaning}</span>
            {w.keys.length > 0 && (
              <span className="twins-word__keys">
                {w.keys.map((k) => (
                  <span key={k.char} className="twins-key">
                    <span lang="ja" className="twins-key__char">
                      {k.char}
                    </span>{' '}
                    {k.meaning}
                  </span>
                ))}
              </span>
            )}
            {audio && <SpeakerButton url={wordUrl(w.slug)} size="sm" label={t('twins.listen', { word: w.jp })} />}
          </li>
        ))}
      </ul>
      {round.hook && <p className="twins-hook">{round.hook}</p>}
    </>
  )
}

// Les jumeaux: the contrast card, then the interleaved questions with green or red feedback, then the result.
// `submit(answers)` resolves to {correct, total, interval_days}: the server in the app, a local judge in the demo.
// Nothing here touches the reviews.
export default function TwinsRound({ round, submit, onDone, onLater, doneLabel, audio = true }) {
  const t = useT()
  const [phase, setPhase] = useState('contrast') // contrast | ask | result
  const [index, setIndex] = useState(0)
  const [chosen, setChosen] = useState(null)
  const [result, setResult] = useState(null)
  const [saved, setSaved] = useState(true)
  const [busy, setBusy] = useState(false)
  const answers = useRef([])
  const nextRef = useRef(null)
  const bySlug = Object.fromEntries(round.words.map((w) => [w.slug, w]))
  const question = round.questions[index]

  const choose = (slug) => {
    if (chosen) return
    setChosen(slug)
    answers.current = [...answers.current, answerOf(question, slug)]
    // The next button takes the focus, so Enter or Space goes on.
    setTimeout(() => nextRef.current?.focus({ preventScroll: true }), 0)
  }

  const finish = async () => {
    setBusy(true)
    let out
    try {
      out = await submit(answers.current)
      setSaved(true)
    } catch {
      out = localResult(answers.current)
      setSaved(false)
    }
    setResult(out)
    setPhase('result')
    setBusy(false)
  }

  const next = () => {
    if (index + 1 >= round.questions.length) {
      finish()
      return
    }
    setIndex(index + 1)
    setChosen(null)
  }

  const right = chosen === question?.target
  const target = question ? bySlug[question.target] : null

  return (
    <section className="twins" aria-labelledby="twins-title">
      <header className="twins__head">
        <span className="twins__seal" lang="ja" aria-hidden="true">
          双
        </span>
        <div>
          <h2 id="twins-title" className="twins__kicker">
            {t('twins.kicker')}
          </h2>
          <p className="twins__line">
            {phase === 'contrast' ? t(round.yours ? 'twins.introYours' : 'twins.intro') : null}
            {phase === 'ask' ? t('twins.progress', { n: index + 1, total: round.questions.length }) : null}
            {phase === 'result' ? t('twins.resultTitle') : null}
          </p>
        </div>
      </header>

      {phase === 'contrast' && (
        <>
          <Contrast round={round} audio={audio} />
          <Button variant="primary" block onClick={() => setPhase('ask')}>
            {t('twins.start')}
          </Button>
          {onLater && (
            <button type="button" className="link-action twins__later" onClick={onLater}>
              {t('twins.later')}
            </button>
          )}
        </>
      )}

      {phase === 'ask' && question && (
        <div className="twins-q" key={index}>
          <p className="twins-q__ask" id="twins-ask">
            {t(promptKey(question.kind))}
          </p>
          <div className="twins-q__prompt">
            <p className={`twins-q__text twins-q__text--${question.kind}`} lang={question.kind === 'meaning' ? undefined : 'ja'}>
              {question.prompt}
            </p>
            {question.kind === 'reading' && audio && question.audio && (
              <SpeakerButton url={wordUrl(question.audio)} size="sm" />
            )}
            {question.hint && <p className="twins-q__hint">{question.hint}</p>}
          </div>
          <div className="twins-q__choices" role="group" aria-labelledby="twins-ask">
            {question.choices.map((c) => {
              const state = !chosen ? '' : c.slug === question.target ? ' twins-choice--ok' : c.slug === chosen ? ' twins-choice--ko' : ' twins-choice--idle'
              return (
                <button
                  key={c.slug}
                  type="button"
                  className={`twins-choice${state}`}
                  aria-disabled={chosen ? true : undefined}
                  onClick={() => choose(c.slug)}
                >
                  <span lang={c.jp ? 'ja' : undefined} className={c.jp ? 'twins-choice__jp' : undefined}>
                    {c.label}
                  </span>
                </button>
              )
            })}
          </div>
          <p className="twins-q__feedback" aria-live="polite">
            {chosen &&
              (right
                ? t('twins.right', { word: target.jp, reading: target.reading })
                : t('twins.wrong', { word: target.jp, reading: target.reading, meaning: target.meaning }))}
          </p>
          {chosen && (
            <Button variant="primary" block ref={nextRef} onClick={next} disabled={busy}>
              {index + 1 >= round.questions.length ? t('twins.see') : t('twins.next')}
            </Button>
          )}
        </div>
      )}

      {phase === 'result' && result && (
        <div className="twins-result">
          <p className="twins-result__score">{t('twins.score', { n: result.correct, total: result.total })}</p>
          <p className="twins-result__next">
            {result.correct === result.total ? t('twins.perfect', { n: result.interval_days }) : t('twins.again', { n: result.interval_days })}
          </p>
          {!saved && <p className="twins-result__unsaved">{t('twins.unsaved')}</p>}
          <Contrast round={round} audio={false} />
          <Button variant="primary" block onClick={() => onDone?.(result)}>
            {doneLabel ?? t('twins.continue')}
          </Button>
        </div>
      )}
    </section>
  )
}
