import { useEffect, useRef, useState } from 'react'
import { addJlptWord, answerJlptDrill, getJlptDrill } from '../api.js'
import { play, stop } from '../lib/audio.js'
import { audioParam, listenStep, listeningUrl, loadListeningIndex, oneAtATime } from '../lib/jlpt.js'
import Art from '../components/Art.jsx'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import { ChoiceVerdict } from '../components/Choice.jsx'
import { sfxVerdict } from '../lib/sfx.js'
import Icon from '../components/Icon.jsx'
import ListenWord, { useWordIndex } from '../components/ListenWord.jsx'
import { useAudioState } from '../components/SpeakerButton.jsx'
import { JlptQuestion } from '../components/Jlpt.jsx'
import Segments from '../components/Segments.jsx'
import { useT } from '../i18n/index.js'
import { errorMessage } from '../lib/errors.js'
import { go } from '../router.js'
import './Jlpt.css'

// After an answer: right or not, why, and the word to send to the reviews when there is one.
function Feedback({ item, verdict, onAdd, added }) {
  const t = useT()
  const word = verdict.word
  const wordText = word ? `${word.jp}${word.reading !== word.jp ? ` (${word.reading})` : ''}` : ''
  const index = useWordIndex()
  return (
    <section className={`card jlpt-feedback${verdict.correct ? ' jlpt-feedback--right' : ''}`} aria-live="polite">
      <ChoiceVerdict right={verdict.correct} answer={item.options[verdict.answer]} live={false} className="jlpt-feedback__verdict" />
      <p className="jlpt-feedback__why">{verdict.explanation_fr}</p>
      {Array.isArray(verdict.script) && verdict.script.length > 0 && (
        <div className="jlpt-feedback__script">
          <p className="jlpt-feedback__script-title">{t('jlpt.listen.script')}</p>
          <div lang="ja">
            {verdict.script.map((line, i) => (
              <p key={i}>{line}</p>
            ))}
          </div>
        </div>
      )}
      {word && index?.has(word.slug) && (
        <p className="jlpt-feedback__word">
          <span lang="ja">{wordText}</span>
          <ListenWord slug={word.slug} word={word.jp} />
        </p>
      )}
      {word && !verdict.correct && (verdict.can_add || added !== null) && (
        <>
          {added === null ? (
            <Button variant="paper" size="sm" onClick={onAdd}>
              {t('jlpt.drill.add', { word: wordText })}
            </Button>
          ) : (
            <p className="jlpt-feedback__added" role="status">
              {t(added ? 'jlpt.drill.added' : 'jlpt.drill.already', { word: wordText })}
            </p>
          )}
        </>
      )}
    </section>
  )
}

// A listening item: hear it (x1, as at the exam), as often as wanted; the choices come once it was heard once.
function ListenPanel({ item, step, onStep }) {
  const t = useT()
  const audio = useAudioState()
  const url = listeningUrl(item.id)
  const playing = audio.url === url && audio.status === 'playing'
  const listen = () => {
    if (playing) {
      stop()
      onStep('stop')
      return
    }
    onStep('play')
    play(url, { onEnd: () => onStep('end'), onError: () => onStep('error') })
  }
  return (
    <section className="card jlpt-listen" aria-labelledby="jlpt-listen-ask">
      <p className="jq__ask" id="jlpt-listen-ask">
        {t(`jlpt.ask.${item.type}`)}
      </p>
      <Button variant={step.heard ? 'paper' : 'primary'} block onClick={listen} aria-pressed={playing}>
        <Icon name="speaker" size={20} /> {t(playing ? 'jlpt.listen.stop' : step.heard ? 'jlpt.listen.again' : 'jlpt.listen.play')}
      </Button>
      <p className="jlpt-listen__note" role="status">
        {step.failed ? t('jlpt.listen.failed') : step.heard ? t('jlpt.listen.replay') : t('jlpt.listen.first')}
      </p>
    </section>
  )
}

export default function JlptDrill({ section }) {
  const t = useT()
  const [drill, setDrill] = useState(null)
  const [index, setIndex] = useState(0)
  const [selected, setSelected] = useState(null)
  const [verdict, setVerdict] = useState(null)
  const [added, setAdded] = useState(null)
  const [sending, setSending] = useState(false)
  const gate = useRef(oneAtATime()).current // a double tap sends one answer
  const [banner, setBanner] = useState('')
  const [round, setRound] = useState(0)
  const [step, setStep] = useState(() => listenStep(null))
  const top = useRef(null)
  const listening = section === 'listening'

  // Leaving the screen or the question stops the item's audio.
  useEffect(() => () => listening && stop(), [listening, index])

  useEffect(() => {
    let ignore = false
    setDrill(null)
    setIndex(0)
    setSelected(null)
    setVerdict(null)
    setStep(listenStep(null))
    // Listening: only the items whose audio the app has (an empty index: none, the screen says they are coming).
    const load = listening
      ? loadListeningIndex().then((ids) =>
          ids.length ? getJlptDrill(section, audioParam(ids)) : { section, items: [] },
        )
      : getJlptDrill(section)
    load
      .then((data) => {
        if (ignore) return
        setDrill(data)
        setBanner('')
      })
      .catch((error) => !ignore && setBanner(errorMessage(error)))
    return () => {
      ignore = true
    }
  }, [section, round, listening])

  const items = drill?.items ?? []
  const item = items[index]
  const soon = listening && drill !== null && items.length === 0
  const finished = drill !== null && !soon && index >= items.length
  const showQuestion = item && (!listening || step.heard)
  const sectionName = t(`jlpt.section.${section}`)

  const check = () => {
    if (!item || selected === null) return
    gate.run(async () => {
      setSending(true)
      try {
        const result = await answerJlptDrill(item.id, selected)
        sfxVerdict(Boolean(result?.correct))
        setVerdict(result)
        setAdded(null)
        setBanner('')
      } catch (error) {
        setBanner(errorMessage(error))
      } finally {
        setSending(false)
      }
    })
  }

  const add = async () => {
    try {
      const data = await addJlptWord(item.id)
      setAdded(Boolean(data?.added))
    } catch (error) {
      setBanner(errorMessage(error))
    }
  }

  const next = () => {
    setIndex((i) => i + 1)
    setSelected(null)
    setVerdict(null)
    setAdded(null)
    setStep(listenStep(null))
    top.current?.focus()
  }

  return (
    <main className="jlpt jlpt--focus">
      <header className="jlpt__head">
        <a href="#/jlpt" className="jlpt__back" aria-label={t('jlpt.back')}>
          <Icon name="chevron-left" size={22} />
        </a>
        <h1 className="jlpt__focus-title" tabIndex={-1} ref={top}>
          {t('jlpt.drill.title', { section: sectionName.toLowerCase() })}
        </h1>
        {item && (
          <span className="jlpt__count">
            {index + 1} / {items.length}
          </span>
        )}
      </header>

      {item && <Segments total={items.length} done={index} label={t('jlpt.drill.trail')} />}

      <Banner
        action={
          drill === null ? (
            <Button variant="paper" size="sm" onClick={() => setRound((n) => n + 1)}>
              {t('common.retry')}
            </Button>
          ) : null
        }
      >
        {banner}
      </Banner>

      {drill === null && !banner && <p className="muted">{t('jlpt.drill.loading')}</p>}

      {item && listening && <ListenPanel key={item.id} item={item} step={step} onStep={(e) => setStep((st) => listenStep(st, e))} />}

      {showQuestion && (
        <>
          <JlptQuestion
            key={item.id}
            item={item}
            selected={selected}
            onSelect={setSelected}
            reveal={verdict ? { answer: verdict.answer, choice: selected } : null}
            disabled={sending}
            headingId="jlpt-drill-question"
            heard={listening}
          />
          {verdict ? (
            <>
              <Feedback item={item} verdict={verdict} onAdd={add} added={added} />
              <Button variant="primary" block onClick={next}>
                {t('jlpt.drill.next')}
              </Button>
            </>
          ) : (
            <Button variant="primary" block onClick={check} disabled={selected === null || sending}>
              {t('jlpt.test.validate')}
            </Button>
          )}
        </>
      )}

      {soon && (
        <section className="card jlpt-card" aria-labelledby="jlpt-listen-soon">
          <h2 id="jlpt-listen-soon" className="jlpt-card__title">
            {t('jlpt.listen.soonTitle')}
          </h2>
          <p className="jlpt-card__text">{t('jlpt.listeningSoon')}</p>
          <Button variant="paper" block onClick={() => go('/jlpt')}>
            {t('jlpt.back')}
          </Button>
        </section>
      )}

      {finished && (
        <section className="card jlpt-card jlpt-done" aria-labelledby="jlpt-drill-done">
          <Art name="kon-stamp" className="jlpt__kon" decorative once />
          <h2 id="jlpt-drill-done" className="jlpt-card__title">
            {t('jlpt.drill.doneTitle')}
          </h2>
          <p className="jlpt-card__text">{t('jlpt.drill.doneText', { n: items.length, section: sectionName.toLowerCase() })}</p>
          <Button variant="primary" block onClick={() => setRound((n) => n + 1)}>
            {t('jlpt.drill.again')}
          </Button>
          <Button variant="paper" block onClick={() => go('/jlpt')}>
            {t('jlpt.back')}
          </Button>
        </section>
      )}
    </main>
  )
}
