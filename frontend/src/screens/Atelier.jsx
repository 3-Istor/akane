import { useEffect, useState } from 'react'
import { getAtelier, getAtelierRound } from '../api.js'
import AtelierLesson from '../components/atelier/AtelierLesson.jsx'
import Banner from '../components/Banner.jsx'
import Icon from '../components/Icon.jsx'
import { addTexts, useT } from '../i18n/index.js'
import texts from '../i18n/atelier.js'
import { atelierHref, dueLabel, isAtelierRound } from '../lib/atelier.js'
import { errorMessage } from '../lib/errors.js'
import { track } from '../lib/track.js'
import { go } from '../router.js'
import './Atelier.css'
import { Gate as SoftGate } from '../components/debut/Lazy.jsx'

addTexts(texts)

function Off() {
  const t = useT()
  return (
    <div className="card atelier-screen__card">
      <p>{t('atelier.off')}</p>
      <a href="#/moi/experiences" className="link-action">
        {t('atelier.offLink')}
      </a>
    </div>
  )
}

function Row({ row, next }) {
  const t = useT()
  const due = dueLabel(row)
  const cls = ['atelier-row', row.learned && 'atelier-row--learned', row.due_now && 'atelier-row--due', next && 'atelier-row--next']
    .filter(Boolean)
    .join(' ')
  return (
    <li>
      <a className={cls} href={atelierHref(row.char)} aria-label={`${row.char}, ${row.keyword}, ${t(due.key, due)}`}>
        <span className="atelier-row__char" lang="ja">
          {row.char}
        </span>
        <span className="atelier-row__keyword">{row.keyword}</span>
        <span className="atelier-row__meta">{next ? t('atelier.nextLesson') : t(due.key, due)}</span>
      </a>
    </li>
  )
}

function List() {
  const t = useT()
  const [data, setData] = useState(null)
  const [off, setOff] = useState(false)
  const [banner, setBanner] = useState('')
  useEffect(() => {
    let ignore = false
    getAtelier()
      .then((d) => !ignore && setData(d))
      .catch((e) => {
        if (ignore) return
        if (e?.status === 403) setOff(true)
        else setBanner(errorMessage(e))
      })
    return () => {
      ignore = true
    }
  }, [])
  if (off) return <Off />
  return (
    <>
      <Banner>{banner}</Banner>
      <p className="atelier-screen__intro">{t('atelier.listIntro')}</p>
      {data === null && !banner && <p className="muted">{t('atelier.loading')}</p>}
      {data && (
        <>
          <p className="atelier-screen__summary">
            {t('atelier.summary', { n: data.learned, total: data.total })}
            {data.due > 0 && ` · ${t('atelier.dueCount', { n: data.due })}`}
          </p>
          {data.today && (
            <a className="btn btn--primary btn--md btn--block" href={atelierHref(data.today.component)}>
              <span>
                {t(data.today.kind === 'lesson' ? 'atelier.learn' : 'atelier.review')}{' '}
                <span lang="ja">{data.today.component}</span>
              </span>
            </a>
          )}
          {data.paliers.map((p) => (
            <section key={p.n} className="atelier-palier" aria-labelledby={`atelier-palier-${p.n}`}>
              <h2 id={`atelier-palier-${p.n}`} className="atelier-palier__title">
                {t('atelier.palier', { n: p.n })}
                <span className="atelier-palier__count">{t('atelier.palierCount', { n: p.learned, total: p.total })}</span>
              </h2>
              <div
                className="atelier-palier__bar"
                role="progressbar"
                aria-valuemin={0}
                aria-valuemax={p.total}
                aria-valuenow={p.learned}
                aria-label={t('atelier.palier', { n: p.n })}
              >
                <span style={{ transform: `scaleX(${p.total ? p.learned / p.total : 0})` }} />
              </div>
              <ul className="atelier-grid">
                {p.components.map((row) => (
                  <Row key={row.char} row={row} next={row.char === data.next} />
                ))}
              </ul>
            </section>
          ))}
        </>
      )}
    </>
  )
}

function kindFromHash() {
  if (typeof window === 'undefined') return null
  const kind = new URLSearchParams(window.location.hash.split('?')[1] ?? '').get('kind')
  return kind === 'lesson' || kind === 'review' ? kind : null
}

function Lesson({ char }) {
  const t = useT()
  const [round, setRound] = useState(null)
  const [state, setState] = useState('loading') // loading | ready | off | missing | failed
  const [banner, setBanner] = useState('')
  const [kind, setKind] = useState(kindFromHash)
  useEffect(() => {
    let ignore = false
    setState('loading')
    getAtelierRound(char, kind)
      .then((r) => {
        if (ignore) return
        if (isAtelierRound(r)) {
          setRound(r)
          setState('ready')
          track('atelier_open', { feature: 'atelier', props: { component: char, kind: r.kind } })
        } else setState('missing')
      })
      .catch((e) => {
        if (ignore) return
        if (e?.status === 403) setState('off')
        else if (e?.status === 404) setState('missing')
        else {
          setBanner(errorMessage(e))
          setState('failed')
        }
      })
    return () => {
      ignore = true
    }
  }, [char, kind])
  if (state === 'off') return <Off />
  return (
    <>
      <Banner>{banner}</Banner>
      {state === 'loading' && <p className="muted">{t('atelier.loading')}</p>}
      {state === 'missing' && (
        <div className="card atelier-screen__card">
          <p>{t('atelier.missing')}</p>
          <a href="#/atelier" className="link-action">
            {t('atelier.backList')}
          </a>
        </div>
      )}
      {state === 'ready' && (
        <AtelierLesson
          key={`${round.kind}:${round.seed}:${kind}`}
          round={round}
          source="practice"
          doneLabel={t('atelier.backList')}
          onDone={() => go('/atelier')}
          extra={
            round.kind === 'review' ? (
              <button type="button" className="link-action atelier-screen__replay" onClick={() => setKind('lesson')}>
                {t('atelier.replay')}
              </button>
            ) : null
          }
        />
      )}
    </>
  )
}

// #/atelier: the path of components by palier, and #/atelier/<component>: its lesson or a review round, on demand.
export default function Atelier({ char = null }) {
  const t = useT()
  return (
    <main className="atelier-screen">
      <header className="atelier-screen__head">
        <a href={char ? '#/atelier' : '#/pratiquer'} className="atelier-screen__back" aria-label={t(char ? 'atelier.backList' : 'atelier.back')}>
          <Icon name="chevron-left" size={22} />
        </a>
        <div className="atelier-screen__title">
          <span lang="ja" className="atelier-screen__title-jp" aria-hidden="true">
            部首
          </span>
          <h1 className="atelier-screen__title-fr">{t('atelier.title')}</h1>
        </div>
      </header>
      <SoftGate />
      {char ? <Lesson key={char} char={char} /> : <List />}
    </main>
  )
}
