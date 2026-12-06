import { useRef, useState } from 'react'
import { postAtelierCheck, postAtelierRound, putAtelierStory } from '../../api.js'
import { addTexts, useT } from '../../i18n/index.js'
import texts from '../../i18n/atelier.js'
import { checkBody, labelOf, localResult, nextStep, partsText, roundBody, strokeIsFocus } from '../../lib/atelier.js'
import { BOX } from '../../lib/kanji.js'
import { sfxVerdict } from '../../lib/sfx.js'
import Button from '../Button.jsx'
import { ChoiceMark, ChoiceVerdict, choiceClass, choiceState } from '../Choice.jsx'
import Credits from '../kanji/Credits.jsx'
import './AtelierLesson.css'

addTexts(texts)

// One kanji drawn from its KanjiVG strokes, the component's strokes in vermilion, the others in pale ink. Without
// stroke groups, the whole kanji in ink (the parts below say where the component is).
export function KanjiFigure({ kanji, size = 84, label }) {
  const grouped = Array.isArray(kanji.highlight)
  return (
    <svg
      className={`atelier-figure${grouped ? '' : ' atelier-figure--plain'}`}
      viewBox={`0 0 ${BOX} ${BOX}`}
      width={size}
      height={size}
      role="img"
      aria-label={label ?? kanji.char}
    >
      {kanji.strokes.map((d, i) => (
        <path key={i} d={d} className={strokeIsFocus(kanji.highlight, i) ? 'atelier-figure__focus' : 'atelier-figure__rest'} />
      ))}
    </svg>
  )
}

function Parts({ parts }) {
  const t = useT()
  return (
    <span className="atelier-parts">
      {parts.map((p, i) => (
        <span key={p.char} className="atelier-parts__item">
          {i > 0 && (
            <span className="atelier-parts__plus" aria-hidden="true">
              +
            </span>
          )}
          <span className={`atelier-chip${p.focus ? ' atelier-chip--focus' : ''}`}>
            <span lang="ja" className="atelier-chip__char">
              {p.char}
            </span>{' '}
            {p.keyword}
            {p.phonetic ? ` ${t('atelier.sound')}` : ''}
          </span>
        </span>
      ))}
    </span>
  )
}

function ComponentCard({ component, kind }) {
  const t = useT()
  const review = kind === 'review'
  return (
    <div className="card atelier-component">
      <div className="atelier-component__top">
        <span className="atelier-component__char" lang="ja">
          {component.char}
        </span>
        <div className="atelier-component__name">
          <p className="atelier-component__keyword">{component.keyword}</p>
          {component.from && (
            <p className="atelier-component__from">
              <span lang="ja">{component.from}</span> → <span lang="ja">{component.char}</span>{' '}
              <span className="muted">{t('atelier.from')}</span>
            </p>
          )}
          <p className="atelier-component__count muted">{t('atelier.count', { n: component.count })}</p>
        </div>
      </div>
      {!review && component.origin && (
        <div className="atelier-component__origin">
          <h3>{t('atelier.origin')}</h3>
          <p>{component.origin}</p>
        </div>
      )}
      {component.trick && (
        <div className="atelier-component__trick">
          <h3>
            {t('atelier.trick')} <span className="atelier-component__trick-note">{t('atelier.trickNote')}</span>
          </h3>
          <p>{component.trick}</p>
        </div>
      )}
    </div>
  )
}

function Traps({ traps }) {
  const t = useT()
  if (!traps?.length) return null
  return (
    <section className="card atelier-traps" aria-labelledby="atelier-traps">
      <h3 id="atelier-traps">{t('atelier.traps')}</h3>
      <ul>
        {traps.map((trap, i) => (
          <li key={i} className={`atelier-trap atelier-trap--${trap.kind}`}>
            <span className="atelier-trap__kind">
              {trap.with && (
                <span lang="ja" className="atelier-trap__with">
                  {trap.with}
                </span>
              )}
              {t(`atelier.trap.${trap.kind}`)}
            </span>
            <span className="atelier-trap__text">{trap.text}</span>
          </li>
        ))}
      </ul>
    </section>
  )
}

// Akane's memory story for a kanji (an "astuce"), or the learner's own once written, with a way to write, edit or
// drop it. Private: PUT /api/atelier/stories/<kanji>, never shown to anyone else.
export function KanjiStory({ kanji, save = putAtelierStory }) {
  const t = useT()
  const [own, setOwn] = useState(kanji.own_story ?? null)
  const [editing, setEditing] = useState(false)
  const [draft, setDraft] = useState('')
  const [busy, setBusy] = useState(false)
  const [failed, setFailed] = useState(false)
  const shown = own ?? kanji.story
  const send = async (text) => {
    setBusy(true)
    setFailed(false)
    try {
      const out = await save(kanji.char, text)
      setOwn(out?.own_story ?? null)
      setEditing(false)
    } catch {
      setFailed(true)
    } finally {
      setBusy(false)
    }
  }
  const id = `atelier-story-${kanji.char}`
  return (
    <div className="atelier-story">
      {shown && !editing && (
        <p className="atelier-story__text">
          <span className={`atelier-story__tag${own ? ' atelier-story__tag--own' : ''}`}>{own ? t('atelier.ownStory') : t('atelier.story')}</span>{' '}
          {shown}
        </p>
      )}
      {editing ? (
        <div className="atelier-story__edit">
          <label htmlFor={id} className="atelier-story__label">
            {t('atelier.storyLabel', { char: kanji.char })}
          </label>
          <textarea id={id} rows={3} maxLength={200} value={draft} onChange={(e) => setDraft(e.target.value)} />
          <p className="atelier-story__hint">{t('atelier.storyHint')}</p>
          {failed && <p className="atelier-story__failed">{t('atelier.storyFailed')}</p>}
          <div className="atelier-story__actions">
            <button type="button" className="link-action" disabled={busy} onClick={() => send(draft)}>
              {t('atelier.save')}
            </button>
            <button type="button" className="link-action" onClick={() => setEditing(false)}>
              {t('atelier.cancel')}
            </button>
            {own && (
              <button type="button" className="link-action" disabled={busy} onClick={() => send('')}>
                {t('atelier.reset')}
              </button>
            )}
          </div>
        </div>
      ) : (
        <button
          type="button"
          className="link-action atelier-story__open"
          onClick={() => {
            setDraft(own ?? '')
            setEditing(true)
          }}
        >
          {own ? t('atelier.edit') : t('atelier.write')}
        </button>
      )}
    </div>
  )
}

function KanjiList({ round }) {
  const t = useT()
  return (
    <section className="atelier-kanji" aria-labelledby="atelier-kanji-title">
      <h3 id="atelier-kanji-title" className="atelier__section">
        {t('atelier.kanjiTitle')}
      </h3>
      <p className="atelier__note">{t('atelier.kanjiIntro')}</p>
      <ul className="atelier-kanji__list">
        {round.kanji.map((k, i) => (
          <li key={k.char} className="card atelier-kanji__item" style={{ '--i': i }}>
            <KanjiFigure kanji={k} label={`${k.char}, ${k.meaning}`} />
            <div className="atelier-kanji__text">
              <p className="atelier-kanji__head">
                <span lang="ja" className="atelier-kanji__char">
                  {k.char}
                </span>
                <span className="atelier-kanji__meaning">{k.meaning}</span>
                {k.known && <span className="atelier-kanji__known">{t('atelier.known')}</span>}
              </p>
              <Parts parts={k.parts} />
              {k.phonetic && <p className="atelier-kanji__sound">{t('atelier.soundHere')}</p>}
              {k.word && (
                <p className="atelier-kanji__word">
                  <span lang="ja">{k.word.jp}</span> <span lang="ja" className="muted">{k.word.reading}</span> · {k.word.meaning}
                </p>
              )}
              <KanjiStory kanji={k} />
            </div>
          </li>
        ))}
      </ul>
    </section>
  )
}

function whyLine(t, why) {
  if (!why) return null
  const vars = { char: why.char, meaning: why.meaning, parts: partsText(why.parts, t('atelier.sound')) }
  return t(`atelier.why.${why.verdict}`, vars)
}

export function Question({ round, question, answer, busy, failed, onChoose }) {
  const t = useT()
  const answered = Boolean(answer)
  const jpChoices = question.kind === 'spot'
  return (
    <div className="atelier-q">
      <p className="atelier-q__ask" id="atelier-ask">
        {t(`atelier.ask.${question.kind}`, { char: question.prompt, keyword: question.keyword ?? round.component.keyword })}
      </p>
      {question.kind !== 'spot' && (
        <div className="card atelier-q__prompt">
          <span lang="ja" className="atelier-q__char">
            {question.prompt}
          </span>
          {question.kind === 'guess' && question.parts && <Parts parts={question.parts} />}
        </div>
      )}
      <div className={`atelier-q__choices${jpChoices ? ' atelier-q__choices--jp' : ''}`} role="group" aria-labelledby="atelier-ask">
        {question.choices.map((c) => {
          const state = choiceState({ answered, chosen: answer?.choice === c.id, right: answer?.answer === c.id })
          return (
            <button
              key={c.id}
              type="button"
              className={`atelier-choice ${choiceClass(state)}`}
              aria-pressed={answer?.choice === c.id}
              aria-disabled={answered || busy ? true : undefined}
              onClick={() => onChoose(c.id)}
            >
              <span lang={jpChoices ? 'ja' : undefined} className={`atelier-choice__label${jpChoices ? ' atelier-choice__jp' : ''}`}>
                {c.label}
              </span>
              <ChoiceMark state={state} />
            </button>
          )
        })}
      </div>
      {failed && <p className="atelier-q__failed">{t('atelier.checkFailed')}</p>}
      <ChoiceVerdict right={answered ? answer.ok : null} answer={labelOf(question, answer?.answer)} onIndigo className="atelier-q__feedback">
        {answered ? whyLine(t, answer.why) : null}
      </ChoiceVerdict>
    </div>
  )
}

// A lesson (the component, its kanji with the component coloured, its traps, then the practice) or a review round
// (a reminder, then the practice). Every answer is judged by the server; `onDone(result)` at the end, `onLater` for
// "Pas aujourd'hui" in the session. Nothing here touches the reviews.
export default function AtelierLesson({ round, source = 'practice', onDone, onLater, doneLabel, extra = null }) {
  const t = useT()
  const [step, setStep] = useState('intro')
  const [index, setIndex] = useState(0)
  const [answers, setAnswers] = useState([])
  const [busy, setBusy] = useState(false)
  const [failed, setFailed] = useState(false)
  const [result, setResult] = useState(null)
  const [saved, setSaved] = useState(true)
  const nextRef = useRef(null)
  const question = round.questions[index]
  const answer = answers[index]
  const comp = round.component

  const go = (to) => {
    setStep(to)
    if (typeof window !== 'undefined') window.scrollTo?.({ top: 0 })
  }

  const choose = async (choice) => {
    if (answer || busy) return
    setBusy(true)
    setFailed(false)
    try {
      const out = await postAtelierCheck(checkBody(round, question, choice))
      sfxVerdict(out.ok)
      const next = [...answers]
      next[index] = { id: question.id, choice, ok: out.ok, answer: out.answer, why: out.why }
      setAnswers(next)
      setTimeout(() => nextRef.current?.focus({ preventScroll: true }), 0)
    } catch {
      setFailed(true)
    } finally {
      setBusy(false)
    }
  }

  const finish = async () => {
    setBusy(true)
    let out
    try {
      out = await postAtelierRound(roundBody(round, source, answers))
      setSaved(true)
    } catch {
      out = localResult(answers, round.learned ? 0 : null)
      setSaved(false)
    }
    setResult(out)
    setBusy(false)
    go('result')
  }

  const next = () => {
    if (index + 1 >= round.questions.length) {
      finish()
      return
    }
    setIndex(index + 1)
  }

  const line =
    step === 'ask'
      ? t('atelier.progress', { n: index + 1, total: round.questions.length })
      : step === 'result'
        ? t('atelier.score', { n: result?.correct ?? 0, total: result?.total ?? 0 })
        : t(`atelier.line.${round.kind}`)

  return (
    <section className="atelier" aria-labelledby="atelier-title">
      <header className="atelier__head">
        <span className="atelier__seal" lang="ja" aria-hidden="true">
          {comp.char}
        </span>
        <div>
          <h2 id="atelier-title" className="atelier__kicker">
            {t('atelier.title')}
          </h2>
          <p className="atelier__line">{line}</p>
        </div>
      </header>

      {step === 'intro' && (
        <>
          <ComponentCard component={comp} kind={round.kind} />
          {round.kind === 'review' && <Traps traps={comp.traps} />}
          <Button variant="primary" block onClick={() => go(nextStep(round.kind, 'intro'))}>
            {round.kind === 'lesson' ? t('atelier.seeKanji') : t('atelier.start')}
          </Button>
          {onLater && (
            <button type="button" className="link-action atelier__later" onClick={onLater}>
              {t('atelier.later')}
            </button>
          )}
        </>
      )}

      {step === 'kanji' && (
        <>
          <KanjiList round={round} />
          <Traps traps={comp.traps} />
          <Button variant="primary" block onClick={() => go('ask')}>
            {t('atelier.practise')}
          </Button>
          <Credits />
        </>
      )}

      {step === 'ask' && question && (
        <>
          <Question key={index} round={round} question={question} answer={answer} busy={busy} failed={failed} onChoose={choose} />
          {answer && (
            <Button variant="primary" block ref={nextRef} onClick={next} disabled={busy}>
              {index + 1 >= round.questions.length ? t('atelier.see') : t('atelier.next')}
            </Button>
          )}
        </>
      )}

      {onLater && (step === 'kanji' || step === 'ask') && (
        <button type="button" className="link-action atelier__later" onClick={onLater} disabled={busy}>
          {t('atelier.stop')}
        </button>
      )}

      {step === 'result' && result && (
        <div className="atelier-result">
          <p className="atelier-result__next">
            {result.correct === result.total
              ? t('atelier.perfect', { n: result.interval_days })
              : t('atelier.again', { n: result.interval_days })}
          </p>
          {!saved && <p className="atelier-result__unsaved">{t('atelier.unsaved')}</p>}
          <ComponentCard component={comp} kind="review" />
          <Button variant="primary" block onClick={() => onDone?.(result)}>
            {doneLabel ?? t('atelier.continue')}
          </Button>
          {extra}
        </div>
      )}
    </section>
  )
}
