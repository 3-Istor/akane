// Lire mieux, around a story: the guesses before it, the quiz after it, the mystery of the day and the
// hint that furigana fade (docs/superpowers/specs/2026-12-02-lire-mieux-design.md).
import { useEffect, useRef, useState } from 'react'
import { getLanguage, useT } from '../../i18n/index.js'
import { fadeSummary, missed, nbsp, quizVerdict } from '../../lib/lire.js'
import Art from '../Art.jsx'
import Button from '../Button.jsx'
import Icon from '../Icon.jsx'
import Seal from '../Seal.jsx'
import './Lire.css'

// One multiple-choice question: tap a choice, the right one lights up, then "next".
// feedback(chosen) -> what to say once answered. No score, no red cross: a wrong choice is only dimmed.
export function ChoiceQuestion({ id, prompt, choices, answer, feedback, nextLabel, onNext, onAnswer }) {
  const [chosen, setChosen] = useState(null)
  const nextRef = useRef(null)
  const answered = chosen !== null

  useEffect(() => setChosen(null), [id])
  useEffect(() => {
    if (answered) nextRef.current?.focus({ preventScroll: true })
  }, [answered])

  const choose = (i) => {
    if (answered) return
    setChosen(i)
    onAnswer?.(i)
  }

  return (
    <div className="choice-q">
      <div className="choice-q__prompt" id={`${id}-prompt`}>
        {prompt}
      </div>
      <div className="choice-q__choices" role="group" aria-labelledby={`${id}-prompt`}>
        {choices.map((choice, i) => {
          const classes = [
            'choice-q__choice',
            answered && i === answer && 'choice-q__choice--right',
            answered && i === chosen && i !== answer && 'choice-q__choice--missed',
          ]
            .filter(Boolean)
            .join(' ')
          return (
            <button
              key={i}
              type="button"
              className={classes}
              aria-pressed={i === chosen}
              aria-disabled={answered && i !== chosen ? true : undefined}
              onClick={() => choose(i)}
            >
              {answered && i === answer && <Icon name="check" size={18} strokeWidth={3} />}
              <span>{nbsp(choice)}</span>
            </button>
          )
        })}
      </div>
      <p className="choice-q__feedback" role="status">
        {answered ? nbsp(feedback(chosen)) : ''}
      </p>
      {answered && (
        <Button ref={nextRef} variant="primary" block onClick={() => onNext(chosen)}>
          {nextLabel}
        </Button>
      )}
    </div>
  )
}

// Before the story: "Devine !" on words never met. Guessing wrong helps too, and costs nothing.
export function PretestCard({ questions, onDone }) {
  const t = useT()
  const [index, setIndex] = useState(0)
  const answers = useRef([])
  const q = questions[index]
  const last = index === questions.length - 1

  const next = (chosen) => {
    answers.current = [...answers.current, { ref: q.word, choice: chosen }]
    if (last) onDone(answers.current)
    else setIndex((i) => i + 1)
  }

  return (
    <section className="card lire-card lire-card--pretest" aria-labelledby="pretest-title">
      <div className="lire-card__head">
        <Art name="kon-a" className="lire-card__kon" decorative />
        <div>
          <p className="lire-card__kicker">
            <span className="lire-seal" lang="ja" aria-hidden="true">問</span>{t('pretest.count', { n: index + 1, total: questions.length })}
          </p>
          <h2 id="pretest-title" className="lire-card__title">
            {nbsp(t('pretest.title'))}
          </h2>
        </div>
      </div>
      {index === 0 && <p className="lire-card__intro">{nbsp(t('pretest.intro', { n: questions.length }))}</p>}
      <ChoiceQuestion
        id={`pretest-${index}`}
        prompt={
          <>
            <p className="lire-word" lang="ja">
              <ruby>
                {q.jp}
                <rp>(</rp>
                <rt>{q.reading !== q.jp ? q.reading : ''}</rt>
                <rp>)</rp>
              </ruby>
            </p>
            <p className="choice-q__question">{nbsp(t('pretest.question'))}</p>
          </>
        }
        choices={q.choices}
        answer={q.answer}
        feedback={(chosen) =>
          `${t(chosen === q.answer ? 'pretest.right' : 'pretest.wrong')} ${t('pretest.answer', { meaning: q.choices[q.answer] })}`
        }
        nextLabel={t(last ? 'pretest.read' : 'pretest.next')}
        onNext={next}
      />
      <button type="button" className="link-action lire-card__skip" onClick={() => onDone(answers.current)}>
        {t('pretest.skip')}
      </button>
    </section>
  )
}

// After the story: three quick questions; the text stays just above.
export function QuizCard({ quiz, onDone }) {
  const t = useT()
  const [index, setIndex] = useState(0)
  const choices = useRef([])
  const titleRef = useRef(null)
  const q = quiz[index]
  const last = index === quiz.length - 1

  useEffect(() => {
    titleRef.current?.focus({ preventScroll: true })
    titleRef.current?.scrollIntoView?.({ block: 'start', behavior: 'smooth' })
  }, [])

  const next = (chosen) => {
    choices.current = [...choices.current, chosen]
    if (last) onDone(choices.current)
    else setIndex((i) => i + 1)
  }

  return (
    <section className="card lire-card lire-card--quiz" aria-labelledby="quiz-title">
      <p className="lire-card__kicker">
        <span className="lire-seal" lang="ja" aria-hidden="true">問</span>{t('quiz.count', { n: index + 1, total: quiz.length })}
      </p>
      <h2 id="quiz-title" className="lire-card__title" tabIndex={-1} ref={titleRef}>
        {t('quiz.title')}
      </h2>
      {index === 0 && <p className="lire-card__intro">{nbsp(t('quiz.intro'))}</p>}
      <ChoiceQuestion
        id={`quiz-${index}`}
        prompt={<p className="choice-q__question choice-q__question--big">{nbsp(q.q)}</p>}
        choices={q.choices}
        answer={q.answer}
        feedback={(chosen) => (chosen === q.answer ? t('quiz.right') : t('quiz.wrong', { answer: q.choices[q.answer] }))}
        nextLabel={t(last ? 'quiz.end' : 'quiz.next')}
        onNext={next}
      />
      <button type="button" className="link-action lire-card__skip" onClick={() => onDone(null)}>
        {t('quiz.skip')}
      </button>
    </section>
  )
}

// The warm result: how many, and for each miss the right answer and a way back to its sentence.
export function QuizResult({ quiz, choices, onReread }) {
  const t = useT()
  if (!quiz || !choices) return null
  const misses = missed(quiz, choices)
  const right = quiz.length - misses.length
  const verdict = quizVerdict(right, quiz.length)
  return (
    <div className={`quiz-result quiz-result--${verdict}`}>
      <p className="quiz-result__verdict">
        <Seal kanji={verdict === 'all' ? '満' : '再'} size="sm" />
        <span>{nbsp(t(`quiz.${verdict}`, { right, total: quiz.length }))}</span>
      </p>
      {misses.length > 0 && (
        <ul className="quiz-result__misses">
          {misses.map((m) => (
            <li key={m.index}>
              <p className="quiz-result__q">{nbsp(m.q)}</p>
              <p className="quiz-result__a">{nbsp(t('quiz.answerWas', { answer: m.answer }))}</p>
              <button type="button" className="link-action quiz-result__reread" onClick={() => onReread(m.seg)}>
                <Icon name="chevron-left" size={16} className="quiz-result__up" />
                {t('quiz.reread')}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

// The question, on a strip of paper above the text; once found, it says so.
export function MysteryBand({ mystery, found }) {
  const t = useT()
  return (
    <aside className={`mystery-band${found ? ' mystery-band--found' : ''}`} aria-label={t('mystery.storyKicker')}>
      <span className="mystery-band__seal" lang="ja" aria-hidden="true">
        謎
      </span>
      <div>
        <p className="mystery-band__kicker">{t(found ? 'mystery.solved' : 'mystery.storyKicker')}</p>
        <p className="mystery-band__q">{nbsp(mystery.q)}</p>
        {!found && <p className="mystery-band__hint">{t('mystery.storyHint')}</p>}
      </div>
    </aside>
  )
}

// Put right after the answer's sentence, inside the Japanese text: in the UI language.
export function MysteryNote({ mystery }) {
  const t = useT()
  return (
    <span className="mystery-note" lang={getLanguage()} role="status">
      <span className="mystery-note__seal" lang="ja" aria-hidden="true">
        謎
      </span>
      <span className="mystery-note__text">
        <strong>{nbsp(t('mystery.found'))}</strong> {nbsp(mystery.a)}
      </span>
    </span>
  )
}

export function MysteryRecap({ mystery }) {
  const t = useT()
  return (
    <div className="mystery-recap">
      <p className="mystery-recap__kicker">
        <span lang="ja" aria-hidden="true">
          謎
        </span>{' '}
        {t('mystery.recap')}
      </p>
      <p className="mystery-recap__q">{nbsp(mystery.q)}</p>
      <p className="mystery-recap__a">{nbsp(mystery.a)}</p>
    </div>
  )
}

// The discreet line under the text: how many words are read without furigana now. With furigana off
// (the default) nothing fades, so it says the fade needs them on and offers to switch them on in one tap.
export function FadeHint({ fade, furigana, onTurnOn }) {
  const t = useT()
  const { gone, pale } = fadeSummary(fade)
  if (gone + pale === 0) return null
  let text
  if (!furigana) text = t('fade.off')
  else if (gone > 0) text = t('fade.gone', { n: gone })
  else text = t('fade.pale', { n: pale })
  return (
    <p className="fade-hint">
      <span className="fade-hint__seal" lang="ja" aria-hidden="true">
        消
      </span>
      <span>
        {nbsp(text)}
        {!furigana && onTurnOn && (
          <>
            {' '}
            <button type="button" className="fade-hint__on" onClick={onTurnOn}>
              {t('fade.turnOn')}
            </button>
          </>
        )}
      </span>
    </p>
  )
}
