import { useEffect, useRef, useState } from 'react'
import { answerJlptTest, startJlptTest } from '../api.js'
import { ChoiceMark } from '../components/Choice.jsx'
import Art from '../components/Art.jsx'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import Icon from '../components/Icon.jsx'
import { JlptEstimate, JlptQuestion } from '../components/Jlpt.jsx'
import Segments from '../components/Segments.jsx'
import { useT } from '../i18n/index.js'
import { errorMessage } from '../lib/errors.js'
import { oneAtATime, SECTIONS } from '../lib/jlpt.js'
import { go } from '../router.js'
import './Jlpt.css'

// The weakest measured section of a result, for the "train" button.
function weakestOf(result) {
  const measured = SECTIONS.filter((s) => result?.sections?.[s]).map((s) => [result.sections[s].theta, s])
  measured.sort((a, b) => a[0] - b[0])
  return measured[0]?.[1] ?? 'vocab'
}

function Review({ answers }) {
  const t = useT()
  return (
    <details className="card jlpt-review">
      <summary className="jlpt-review__summary">{t('jlpt.test.review', { n: answers.length })}</summary>
      <ol className="jlpt-review__list">
        {answers.map((a, i) => (
          <li key={`${a.item.id}-${i}`} className={`jlpt-review__item${a.correct ? '' : ' jlpt-review__item--ko'}`}>
            <span className={`jlpt-tag${a.correct ? ' jlpt-tag--next' : ''}`}>{t(a.correct ? 'jlpt.test.ok' : 'jlpt.test.ko')}</span>
            <p className="jlpt-review__stem" lang="ja">
              {a.item.stem ?? a.item.question}
            </p>
            {!a.correct && (
              <p className="jlpt-review__line jlpt-review__line--ko">
                <ChoiceMark state="ko" />
                <span>{t('jlpt.test.yours', { answer: a.choice === null ? t('jlpt.test.none') : a.item.options[a.choice] })}</span>
              </p>
            )}
            <p className="jlpt-review__line jlpt-review__line--right">
              <ChoiceMark state={a.correct ? 'ok' : 'answer'} />
              <span>{t('jlpt.test.right', { answer: a.item.options[a.answer] })}</span>
            </p>
            <p className="jlpt-review__why">{a.explanation_fr}</p>
          </li>
        ))}
      </ol>
    </details>
  )
}

export default function JlptTest() {
  const t = useT()
  const [test, setTest] = useState(null)
  const [selected, setSelected] = useState(null)
  const [sending, setSending] = useState(false)
  const [banner, setBanner] = useState('')
  const [attempt, setAttempt] = useState(0)
  const top = useRef(null)
  const gate = useRef(oneAtATime()).current // a double tap sends one answer

  useEffect(() => {
    let ignore = false
    startJlptTest()
      .then((data) => {
        if (ignore) return
        setTest(data)
        setBanner('')
      })
      .catch((error) => !ignore && setBanner(errorMessage(error)))
    return () => {
      ignore = true
    }
  }, [attempt])

  const send = (choice) => {
    if (!test?.item) return
    gate.run(async () => {
      setSending(true)
      try {
        const next = await answerJlptTest(test.id, test.item.id, choice)
        setTest(next)
        setSelected(null)
        setBanner('')
        top.current?.focus()
      } catch (error) {
        // The choice stays selected: the same button sends it again.
        if (error?.status === 409) setAttempt((n) => n + 1)
        setBanner(errorMessage(error))
      } finally {
        setSending(false)
      }
    })
  }

  const done = test && test.item === null && test.result
  const weakest = done ? weakestOf(test.result) : null
  return (
    <main className="jlpt jlpt--focus">
      <header className="jlpt__head">
        <a href="#/jlpt" className="jlpt__back" aria-label={t('jlpt.back')}>
          <Icon name="chevron-left" size={22} />
        </a>
        <h1 className="jlpt__focus-title" tabIndex={-1} ref={top}>
          {done ? t('jlpt.test.doneTitle') : t('jlpt.test.title')}
        </h1>
        {test?.item && <span className="jlpt__count">{t('jlpt.test.count', { n: test.answered + 1 })}</span>}
      </header>

      {test?.item && <Segments total={test.max_items} done={test.answered} label={t('jlpt.test.trail')} />}

      <Banner
        action={
          test === null ? (
            <Button variant="paper" size="sm" onClick={() => setAttempt((n) => n + 1)}>
              {t('common.retry')}
            </Button>
          ) : null
        }
      >
        {banner}
      </Banner>

      {test === null && !banner && <p className="muted">{t('jlpt.test.preparing')}</p>}

      {test?.item && (
        <>
          {test.answered === 0 && <p className="jlpt__note">{t('jlpt.test.note')}</p>}
          <JlptQuestion
            key={test.item.id}
            item={test.item}
            selected={selected}
            onSelect={setSelected}
            disabled={sending}
            headingId="jlpt-question"
          />
          <Button variant="primary" block onClick={() => send(selected)} disabled={selected === null || sending}>
            {t('jlpt.test.validate')}
          </Button>
          <button type="button" className="link-action jlpt__dont-know" onClick={() => send(null)} disabled={sending}>
            {t('jlpt.test.dontKnow')}
          </button>
          <p className="jlpt__hint">{t('jlpt.test.dontKnowHint')}</p>
        </>
      )}

      {done && (
        <>
          <Art name="kon-done" className="jlpt__kon" decorative once />
          <section className="card jlpt-card" aria-labelledby="jlpt-result">
            <JlptEstimate result={test.result} finishedAt={test.finished_at} titleId="jlpt-result" />
          </section>
          <Button variant="primary" block onClick={() => go(`/jlpt/drill/${weakest}`)}>
            {t('jlpt.test.train', { section: t(`jlpt.section.${weakest}`).toLowerCase() })}
          </Button>
          <Button variant="paper" block onClick={() => go('/jlpt')}>
            {t('jlpt.back')}
          </Button>
          {test.answers?.length > 0 && <Review answers={test.answers} />}
        </>
      )}
    </main>
  )
}
