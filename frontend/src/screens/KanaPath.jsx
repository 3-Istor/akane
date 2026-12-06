import { useCallback, useEffect, useMemo, useState } from 'react'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import Icon from '../components/Icon.jsx'
import Segments from '../components/Segments.jsx'
import KanaChoice from '../components/kana/KanaChoice.jsx'
import KanaLesson from '../components/kana/KanaLesson.jsx'
import KanaWrite from '../components/kana/KanaWrite.jsx'
import KanaTable from '../components/kana/KanaTable.jsx'
import { completeSession } from '../api.js'
import kanaTexts from '../i18n/kana.js'
import { addTexts, useT } from '../i18n/index.js'
import { errorMessage } from '../lib/errors.js'
import { answerKana, getKanaToday } from '../lib/kanaApi.js'
import { buildQueue, requeue } from '../lib/kanaPath.js'
import { track } from '../lib/track.js'
import { go } from '../router.js'
import './KanaPath.css'

// This screen's texts, out of the main chunk (i18n/kana.js).
addTexts(kanaTexts)

// Le chemin des kana (débutants, docs/superpowers/specs/2026-12-06-debutants-design.md). `#/kana`, an activity: the
// day's kana from GET /api/kana (reviews first, then each new row taught then asked, then asked once more, mixed),
// every answer judged by the server; then the words already written with the kana read, or the end of the day.
// `#/kana/tableau`: the table of every kana (under Pratiquer).
export default function KanaPath({ table = false }) {
  if (table) return <KanaTableScreen />
  return <KanaToday />
}

function KanaTableScreen() {
  const t = useT()
  return (
    <main className="kana-screen">
      <header className="kana-screen__head">
        <a href="#/pratiquer" className="kana-screen__back" aria-label={t('common.back')}>
          <Icon name="chevron-left" size={22} />
        </a>
        <h1 className="kana-screen__title">{t('kana.tableTitle')}</h1>
      </header>
      <KanaTable />
    </main>
  )
}

function KanaToday() {
  const t = useT()
  const [data, setData] = useState(null)
  const [banner, setBanner] = useState('')
  const [attempt, setAttempt] = useState(0)
  const [queue, setQueue] = useState([])
  const [index, setIndex] = useState(0)
  const [progress, setProgress] = useState(null)
  const [finishing, setFinishing] = useState(false)

  useEffect(() => {
    let ignore = false
    getKanaToday()
      .then((d) => {
        if (ignore) return
        setData(d)
        setProgress(d.progress)
        setQueue(buildQueue(d))
        setIndex(0)
        track('kana_open', { feature: 'kana_path' })
      })
      .catch((e) => {
        if (ignore) return
        // Not on the path (409): this screen is the table for them.
        if (e?.status === 409) go('/kana/tableau')
        else setBanner(errorMessage(e))
      })
    return () => {
      ignore = true
    }
  }, [attempt])

  const step = queue[index] ?? null
  // Once the queue is done: the rows read and the words now written with them, fresh from the server (idempotent).
  const ended = Boolean(data) && !step && queue.length > 0
  useEffect(() => {
    if (!ended) return
    getKanaToday().then(
      (d) => {
        setProgress(d.progress)
        setData((old) => ({ ...old, words: d.words }))
      },
      () => {},
    )
  }, [ended])
  const asked = useMemo(() => queue.filter((s) => s.type !== 'teach').length, [queue])
  const answered = useMemo(() => queue.slice(0, index).filter((s) => s.type !== 'teach').length, [queue, index])

  const advance = useCallback(
    (ok) => {
      setQueue((q) => (ok === false ? requeue(q, index) : q))
      setIndex((i) => i + 1)
    },
    [index],
  )

  const judge = async (s, choice) => {
    const out = await answerKana({ char: s.q.char, mode: 'sound', choice: choice ?? '', q: s.q.q ?? null })
    if (out?.known) setProgress((p) => p && { ...p, read: (p.read ?? 0) + 1 })
    return out
  }

  const finish = async () => {
    setFinishing(true)
    try {
      await completeSession()
    } catch {
      // the lantern is lit again by the next session
    }
    go('/')
  }

  return (
    <main className="kana-screen">
      <header className="kana-screen__head">
        <a href="#/" className="kana-screen__back" aria-label={t('common.backHome')}>
          <Icon name="chevron-left" size={22} />
        </a>
        <h1 className="kana-screen__title">{t('kana.title')}</h1>
        {asked > 0 && step && <span className="kana-screen__count">{t('kana.progress', { done: Math.min(answered + 1, asked), total: asked })}</span>}
      </header>
      {asked > 0 && step && <Segments total={asked} done={answered} label={t('kana.title')} />}
      <Banner
        action={
          banner ? (
            <Button variant="paper" size="sm" onClick={() => { setBanner(''); setAttempt((n) => n + 1) }}>
              {t('common.retry')}
            </Button>
          ) : null
        }
      >
        {banner}
      </Banner>
      {!data && !banner && <p className="muted">{t('kana.loading')}</p>}

      {step?.type === 'teach' && <KanaLesson key={`teach-${step.lesson.id}`} lesson={step.lesson} onDone={() => advance(true)} />}
      {step?.type === 'sound' && (
        <KanaChoice
          key={`${index}-${step.q.char}`}
          prompt={step.q.prompt}
          options={step.options}
          question={t(step.q.q != null ? 'kana.questionRule' : 'kana.question')}
          nextLabel={t('kana.continue')}
          judge={(choice) => judge(step, choice)}
          onDone={advance}
        />
      )}
      {step?.type === 'write' && <KanaWrite key={`${index}-${step.q.char}`} q={step.q} onDone={advance} />}

      {data && !step && (
        <section className="kana-end" aria-labelledby="kana-end-title">
          <h2 id="kana-end-title" className="kana-end__title">
            {t('kana.doneTitle')}
          </h2>
          {queue.length === 0 && <p className="muted">{t('kana.doneNothing')}</p>}
          {progress && (
            <p className="kana-end__rows">
              {t('kana.rowsLine', { n: progress.hira.rows_done, total: progress.hira.rows })}
              {progress.hiragana_done && (
                <>
                  <br />
                  {t('kana.rowsLineKata', { n: progress.kata.rows_done, total: progress.kata.rows })}
                </>
              )}
            </p>
          )}
          {data.words > 0 && <p>{t('kana.wordsReady', { n: data.words })}</p>}
          {data.words > 0 && (
            <Button variant="primary" block onClick={() => go('/session')}>
              {t('kana.wordsGo')}
            </Button>
          )}
          {progress?.hiragana_done ? (
            <Button variant="paper" block onClick={() => go('/')}>
              {t('kana.home')}
            </Button>
          ) : (
            <Button variant={data.words > 0 ? 'paper' : 'primary'} block onClick={finish} disabled={finishing}>
              {t('kana.finish')}
            </Button>
          )}
          <a href="#/kana/tableau" className="link-action">
            {t('kana.tableLink')}
          </a>
        </section>
      )}
    </main>
  )
}
