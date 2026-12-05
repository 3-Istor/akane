import { useCallback, useEffect, useMemo, useState } from 'react'
import { getDojo, getDojoProgress, getMe, postDojoRound } from '../api.js'
import Art from '../components/Art.jsx'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import Icon from '../components/Icon.jsx'
import DojoTrial from '../components/dojo/DojoTrial.jsx'
import { getLanguage, useT } from '../i18n/index.js'
import { stop } from '../lib/audio.js'
import {
  buildRound,
  contrastLines,
  demoCatalogue,
  loadIndex,
  readyPairs,
  ROUND_SIZE,
  roundSummary,
  toResult,
  weightsFrom,
} from '../lib/dojo.js'
import { errorMessage } from '../lib/errors.js'
import { featureById } from '../lib/features.js'
import { percent } from '../lib/labo.js'
import '../components/dojo/Dojo.css'

const DEMO_SIZE = 6

function Header() {
  const t = useT()
  return (
    <header className="dojo__head">
      <a href="#/pratiquer" className="dojo__back" aria-label={t('dojo.back')}>
        <Icon name="chevron-left" size={22} />
      </a>
      <div className="dojo__title">
        <span lang="ja" className="dojo__title-jp" aria-hidden="true">
          {t('dojo.titleJp')}
        </span>
        <h1 className="dojo__title-fr">{t('dojo.title')}</h1>
      </div>
    </header>
  )
}

// Per contrast: "voyelles longues : 82 % cette semaine", with a paper meter. No score, no streak.
function EarProgress({ progress }) {
  const t = useT()
  const lines = contrastLines(progress)
  const any = lines.some((l) => l.when)
  return (
    <section className="card dojo-ear" aria-labelledby="dojo-ear-title">
      <h2 id="dojo-ear-title" className="dojo-ear__title">
        {t('dojo.ear')}
      </h2>
      {!any ? (
        <p className="dojo-ear__empty">{t('dojo.earEmpty')}</p>
      ) : (
        <ul className="dojo-ear__list">
          {lines.map((line) => (
            <li key={line.contrast} className={`dojo-ear__line${line.when ? '' : ' dojo-ear__line--none'}`}>
              <span className="dojo-ear__name">{t(`dojo.contrast.${line.contrast}`)}</span>
              <span className="dojo-ear__value">
                {line.when ? t(`dojo.line.${line.when}`, { percent: percent(line.ratio, getLanguage()) }) : t('dojo.line.none')}
              </span>
              {line.when && (
                <span className="dojo-ear__meter" aria-hidden="true">
                  <span className="dojo-ear__fill" style={{ width: `${Math.round(line.ratio * 100)}%` }} />
                </span>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

function Credits({ index }) {
  const t = useT()
  if (!index?.voices?.length) return null
  return (
    <p className="dojo__credits">
      {t('dojo.voices')}{' '}
      {index.voices.map((v, i) => (
        <span key={v.id}>
          {i > 0 && ', '}
          <span lang="ja">{v.credit}</span>
        </span>
      ))}
    </p>
  )
}

function Why() {
  const t = useT()
  const source = featureById('ear_dojo')?.source
  return (
    <p className="dojo__why">
      {t('dojo.why')}{' '}
      {source && (
        <a href={source.url} target="_blank" rel="noopener noreferrer">
          {source.label}
        </a>
      )}
    </p>
  )
}

export default function Dojo() {
  const t = useT()
  const [catalogue, setCatalogue] = useState(null)
  const [index, setIndex] = useState(undefined) // undefined: loading; null: no voices yet
  const [progress, setProgress] = useState(null)
  const [me, setMe] = useState(null)
  const [banner, setBanner] = useState('')
  const [phase, setPhase] = useState('home') // home | round | done
  const [demo, setDemo] = useState(false)
  const [round, setRound] = useState([])
  const [at, setAt] = useState(0)
  const [choice, setChoice] = useState(null)
  const [results, setResults] = useState([])
  const [startToken, setStartToken] = useState(0)
  const [saving, setSaving] = useState('idle') // idle | saving | failed | saved

  useEffect(() => {
    let ignore = false
    getDojo()
      .then((data) => !ignore && setCatalogue(data))
      .catch((error) => !ignore && setBanner(errorMessage(error)))
    loadIndex().then((data) => !ignore && setIndex(data))
    getDojoProgress()
      .then((data) => !ignore && setProgress(data))
      .catch(() => {})
    getMe()
      .then((data) => !ignore && setMe(data))
      .catch(() => {})
    return () => {
      ignore = true
      stop()
    }
  }, [])

  const words = useMemo(() => new Map((catalogue?.words ?? []).map((w) => [w.slug, w])), [catalogue])
  const ready = useMemo(() => (catalogue ? readyPairs(catalogue.pairs, index) : []), [catalogue, index])
  const demoSet = useMemo(() => (catalogue ? demoCatalogue(catalogue) : null), [catalogue])
  const off = me?.flags?.ear_dojo === false
  const activeIndex = demo ? demoSet?.index : index

  const start = (asDemo) => {
    const pairs = asDemo ? demoSet.pairs : ready
    const idx = asDemo ? demoSet.index : index
    setDemo(asDemo)
    setRound(buildRound({ pairs, index: idx, size: asDemo ? DEMO_SIZE : ROUND_SIZE, weights: weightsFrom(progress) }))
    setAt(0)
    setChoice(null)
    setResults([])
    setSaving('idle')
    setPhase('round')
    setStartToken((n) => n + 1) // this tap lets the first sound play
    window.scrollTo?.(0, 0)
  }

  const save = useCallback(
    async (list) => {
      if (demo || list.length === 0) return
      setSaving('saving')
      try {
        setProgress(await postDojoRound(list))
        setSaving('saved')
      } catch {
        setSaving('failed')
      }
    },
    [demo],
  )

  const onAnswer = (value) => {
    setChoice(value)
    setResults((list) => [...list, toResult(round[at], value)])
  }

  const advance = (list) => {
    if (at + 1 >= round.length) {
      stop()
      setPhase('done')
      save(list)
      window.scrollTo?.(0, 0)
      return
    }
    setAt((n) => n + 1)
    setChoice(null)
    setStartToken((n) => n + 1)
  }

  const quit = () => {
    stop()
    setPhase('home')
  }

  if (phase === 'round' && round[at]) {
    return (
      <main className="dojo dojo--round">
        <header className="dojo-round__head">
          <button type="button" className="dojo__back" onClick={quit} aria-label={t('dojo.quit')}>
            <Icon name="chevron-left" size={22} />
          </button>
          <p className="dojo-round__count">{t('dojo.trialOf', { n: at + 1, total: round.length })}</p>
          {demo && <span className="dojo-round__demo">{t('dojo.demoTag')}</span>}
        </header>
        <div className="dojo-round__beads" aria-hidden="true">
          {round.map((_, i) => (
            <span key={i} className={`dojo-bead${i < at ? ' dojo-bead--done' : i === at ? ' dojo-bead--now' : ''}`} />
          ))}
        </div>
        <DojoTrial
          key={at}
          trial={round[at]}
          words={words}
          index={activeIndex}
          choice={choice}
          onAnswer={onAnswer}
          onNext={() => advance(results)}
          onSkip={() => advance(results)}
          nextLabel={at + 1 >= round.length ? t('dojo.finish') : t('dojo.next')}
          keys
          startToken={startToken}
        />
        <p className="dojo__keys">{t('dojo.keys')}</p>
        <Credits index={activeIndex} />
      </main>
    )
  }

  if (phase === 'done') {
    const summary = roundSummary(results, catalogue?.pairs ?? [], catalogue?.contrasts ?? [])
    return (
      <main className="dojo">
        <Header />
        <section className="card dojo-done" aria-labelledby="dojo-done-title">
          <Art name="kon-done" className="dojo-done__kon" decorative once />
          <h2 id="dojo-done-title" className="dojo-done__title">
            {t('dojo.doneTitle')}
          </h2>
          <p className="dojo-done__text">{t('dojo.doneText')}</p>
          <ul className="dojo-done__list">
            {summary.map((s) => (
              <li key={s.contrast}>
                <span>{t(`dojo.contrast.${s.contrast}`)}</span>
                <strong>{t('dojo.doneLine', { right: s.correct, total: s.trials })}</strong>
              </li>
            ))}
          </ul>
          {demo && <p className="dojo-done__note">{t('dojo.demoDone')}</p>}
        </section>
        <Banner
          action={
            <Button variant="paper" size="sm" onClick={() => save(results)}>
              {t('dojo.saveRetry')}
            </Button>
          }
        >
          {saving === 'failed' ? t('dojo.saveFailed') : ''}
        </Banner>
        <Button block size="lg" onClick={() => start(demo)}>
          {t('dojo.again')}
        </Button>
        <Button block variant="paper" onClick={() => setPhase('home')}>
          {t('dojo.home')}
        </Button>
        {!demo && progress && <EarProgress progress={progress} />}
      </main>
    )
  }

  const loading = (catalogue === null || index === undefined) && !banner
  return (
    <main className="dojo">
      <Header />
      <Banner>{banner}</Banner>

      <section className="dojo-hero">
        <div className="dojo-hero__stage" aria-hidden="true">
          <span className="dojo-hero__taiko" />
          <Art name="kon-a" className="dojo-hero__kon" decorative />
        </div>
        <p className="dojo-hero__intro">{t('dojo.intro')}</p>
      </section>

      {loading && <p className="muted">{t('dojo.loading')}</p>}

      {!loading && catalogue && off && (
        <section className="card dojo-notice">
          <p>{t('dojo.off')}</p>
          <a className="link-action" href="#/moi/experiences">
            {t('dojo.offLink')}
          </a>
        </section>
      )}

      {!loading && catalogue && !off && ready.length > 0 && (
        <>
          <Button block size="lg" sub={t('dojo.startSub', { n: ROUND_SIZE })} onClick={() => start(false)}>
            {t('dojo.start')}
          </Button>
          <p className="dojo__ready">{t('dojo.ready', { n: ready.length, voices: index.voices.length })}</p>
        </>
      )}

      {!loading && catalogue && !off && ready.length === 0 && (
        <section className="card dojo-notice dojo-notice--coming" aria-labelledby="dojo-coming">
          <span className="dojo-notice__seal" lang="ja" aria-hidden="true">
            声
          </span>
          <h2 id="dojo-coming" className="dojo-notice__title">
            {t('dojo.comingTitle')}
          </h2>
          <p>{t('dojo.coming', { n: catalogue.pairs.length })}</p>
          {demoSet?.pairs.length > 0 && (
            <Button
              block
              variant="paper"
              sub={t('dojo.demoSub', { n: demoSet.pairs.length })}
              onClick={() => start(true)}
            >
              {t('dojo.demoStart')}
            </Button>
          )}
        </section>
      )}

      {!loading && progress && <EarProgress progress={progress} />}

      <Why />
      <Credits index={index ?? demoSet?.index} />
    </main>
  )
}
