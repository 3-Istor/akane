import { useEffect, useState } from 'react'
import { getJlpt } from '../api.js'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import Icon from '../components/Icon.jsx'
import { JlptEstimate, JlptPath, summaryText } from '../components/Jlpt.jsx'
import Seal from '../components/Seal.jsx'
import { Lantern } from '../components/WeekDots.jsx'
import { useT } from '../i18n/index.js'
import { errorMessage, sessionExpired } from '../lib/errors.js'
import {
  loadListeningIndex,
  OFFICIAL_LINKS,
  parisDay,
  retestDue,
  SECTION_SEAL,
  SECTIONS,
  sessionsFrom,
} from '../lib/jlpt.js'
import { formatDay } from '../lib/stats.js'
import { go } from '../router.js'
import './Jlpt.css'
import { Gate as SoftGate } from '../components/debut/Lazy.jsx'

function TestAction({ overview }) {
  const t = useT()
  const progress = overview.in_progress
  if (progress) {
    return (
      <Button variant="primary" block onClick={() => go('/jlpt/test')} sub={t('jlpt.resumeSub', { n: progress.answered })}>
        {t('jlpt.resume')}
      </Button>
    )
  }
  if (retestDue(overview.next_test_at)) {
    return (
      <Button variant="primary" block onClick={() => go('/jlpt/test')} sub={t('jlpt.startSub')}>
        {t('jlpt.start')}
      </Button>
    )
  }
  return (
    <div className="jlpt-next">
      <p className="jlpt-next__text">
        {t('jlpt.nextTest', { date: formatDay(parisDay(overview.next_test_at)) })}
      </p>
      <a href="#/jlpt/test" className="link-action">
        {t('jlpt.anyway')}
      </a>
    </div>
  )
}

function History({ history }) {
  const t = useT()
  if (history.length < 2) return null
  return (
    <section className="card jlpt-card" aria-labelledby="jlpt-history">
      <h2 id="jlpt-history" className="jlpt-card__title">
        {t('jlpt.historyTitle')}
      </h2>
      <ol className="jlpt-history">
        {[...history].reverse().map((h) => (
          <li key={h.id}>
            <span className="jlpt-history__date">{formatDay(parisDay(h.finished_at))}</span>
            <span className="jlpt-history__text">{summaryText(t, h.overall)}</span>
          </li>
        ))}
      </ol>
    </section>
  )
}

function Training({ weakest }) {
  const t = useT()
  // Listening is offered once the app has the audio of at least one item (never a broken button).
  const [listenable, setListenable] = useState(false)
  useEffect(() => {
    let ignore = false
    loadListeningIndex().then((ids) => !ignore && setListenable(ids.length > 0))
    return () => {
      ignore = true
    }
  }, [])
  return (
    <section className="card jlpt-card" aria-labelledby="jlpt-train">
      <h2 id="jlpt-train" className="jlpt-card__title">
        {t('jlpt.trainTitle')}
      </h2>
      <p className="jlpt-card__text">{t('jlpt.trainText')}</p>
      <ul className="jlpt-train">
        {SECTIONS.map((s) => (
          <li key={s}>
            <a href={`#/jlpt/drill/${s}`} className={`jlpt-train__go${weakest === s ? ' jlpt-train__go--weak' : ''}`}>
              <Seal kanji={SECTION_SEAL[s]} size="sm" />
              <span className="jlpt-train__text">
                <span className="jlpt-train__name">{t(`jlpt.section.${s}`)}</span>
                {weakest === s && <span className="jlpt-train__weak">{t('jlpt.weakest')}</span>}
              </span>
              <Icon name="chevron-right" size={20} />
            </a>
          </li>
        ))}
        <li>
          {listenable ? (
            <a href="#/jlpt/drill/listening" className="jlpt-train__go">
              <Seal kanji={SECTION_SEAL.listening} size="sm" />
              <span className="jlpt-train__text">
                <span className="jlpt-train__name">{t('jlpt.section.listening')}</span>
                <span className="jlpt-train__weak jlpt-train__weak--quiet">{t('jlpt.listenTrainNote')}</span>
              </span>
              <Icon name="chevron-right" size={20} />
            </a>
          ) : (
            <span className="jlpt-train__go jlpt-train__go--off" aria-disabled="true">
              <Seal kanji={SECTION_SEAL.listening} size="sm" locked />
              <span className="jlpt-train__text">
                <span className="jlpt-train__name">{t('jlpt.section.listening')}</span>
                <span className="jlpt-train__weak">{t('jlpt.soon')}</span>
              </span>
            </span>
          )}
        </li>
      </ul>
    </section>
  )
}

function Sessions() {
  const t = useT()
  const sessions = sessionsFrom()
  return (
    <section className="card jlpt-card" aria-labelledby="jlpt-sessions">
      <h2 id="jlpt-sessions" className="jlpt-card__title">
        {t('jlpt.sessionsTitle')}
      </h2>
      <ul className="jlpt-sessions">
        {sessions.map((s) => (
          <li key={s.id} className={`jlpt-sessions__item${s.past ? ' jlpt-sessions__item--past' : ''}`}>
            <span className={`jlpt-tag${s.next ? ' jlpt-tag--next' : ''}`}>
              {s.past ? t('jlpt.sessionPast') : s.next ? t('jlpt.sessionNext') : s.closed ? t('jlpt.sessionClosed') : ''}
            </span>
            <span>{t(`jlpt.session.${s.id}`)}</span>
          </li>
        ))}
      </ul>
      <p className="jlpt-card__text">{t('jlpt.sessionsFee')}</p>
      <p className="jlpt-card__check">{t('jlpt.sessionsCheck')}</p>
      <p className="jlpt-links">
        <a href={OFFICIAL_LINKS.jlpt} target="_blank" rel="noopener noreferrer">
          {t('jlpt.linkOfficial')}
        </a>
        <a href={OFFICIAL_LINKS.inalco} target="_blank" rel="noopener noreferrer">
          {t('jlpt.linkInalco')}
        </a>
      </p>
    </section>
  )
}

function Plan() {
  const t = useT()
  return (
    <section className="card jlpt-card" aria-labelledby="jlpt-plan">
      <h2 id="jlpt-plan" className="jlpt-card__title">
        {t('jlpt.planTitle')}
      </h2>
      <ol className="jlpt-plan">
        {['n5', 'n4', 'n3', 'always'].map((k) => (
          <li key={k}>{t(`jlpt.plan.${k}`)}</li>
        ))}
      </ol>
      <p className="jlpt-plan__hours">{t('jlpt.hours')}</p>
    </section>
  )
}

export default function Jlpt() {
  const t = useT()
  const [overview, setOverview] = useState(null)
  const [banner, setBanner] = useState('')
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let ignore = false
    getJlpt()
      .then((data) => {
        if (ignore) return
        setOverview(data)
        setBanner('')
      })
      .catch((error) => !ignore && setBanner(errorMessage(error)))
    return () => {
      ignore = true
    }
  }, [attempt])

  const last = overview?.last_result ?? null
  return (
    <main className="jlpt">
      <header className="jlpt__head">
        <a href="#/pratiquer" className="jlpt__back" aria-label={t('jlpt.toProgress')}>
          <Icon name="chevron-left" size={22} />
        </a>
        <div className="jlpt__title">
          <span lang="ja" className="jlpt__title-jp" aria-hidden="true">
            {t('jlpt.titleJp')}
          </span>
          <h1 className="jlpt__title-fr">{t('jlpt.title')}</h1>
        </div>
      </header>
      <SoftGate />

      <section className="jlpt-hero" aria-label={t('jlpt.pathLabel')}>
        <div className="jlpt-hero__lanterns" aria-hidden="true">
          <Lantern lit />
          <Lantern lit />
        </div>
        <JlptPath estimate={last?.overall} />
        <p className="jlpt-hero__intro">{t('jlpt.intro')}</p>
      </section>

      <Banner
        action={
          <Button
            variant="paper"
            size="sm"
            onClick={() => (banner === sessionExpired() ? window.location.reload() : setAttempt((n) => n + 1))}
          >
            {t(banner === sessionExpired() ? 'common.reload' : 'common.retry')}
          </Button>
        }
      >
        {banner}
      </Banner>

      {overview === null && !banner && <p className="muted">{t('jlpt.loading')}</p>}

      {overview && (
        <>
          <section className="card jlpt-card" aria-labelledby="jlpt-last">
            <h2 className="jlpt-card__kicker">{t(last ? 'jlpt.lastTitle' : 'jlpt.noneTitle')}</h2>
            {last ? (
              <JlptEstimate result={last} finishedAt={overview.last?.finished_at} titleId="jlpt-last" />
            ) : (
              <p className="jlpt-card__text" id="jlpt-last">
                {t('jlpt.noneText')}
              </p>
            )}
            <TestAction overview={overview} />
          </section>
          <History history={overview.history ?? []} />
          <Training weakest={overview.weakest} />
          <Sessions />
          <Plan />
        </>
      )}
    </main>
  )
}
