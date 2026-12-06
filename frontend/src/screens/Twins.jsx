import { useEffect, useState } from 'react'
import { getTwinGroup, getTwins, postTwinRound } from '../api.js'
import Banner from '../components/Banner.jsx'
import Icon from '../components/Icon.jsx'
import TwinsRound from '../components/twins/TwinsRound.jsx'
import { useT } from '../i18n/index.js'
import { errorMessage } from '../lib/errors.js'
import { track } from '../lib/track.js'
import { dueLabel, groupTitle, isTwinRound, twinHref } from '../lib/twins.js'
import { go } from '../router.js'
import './Twins.css'
import { Gate as SoftGate } from '../components/debut/Lazy.jsx'

function Off() {
  const t = useT()
  return (
    <div className="card twins-screen__off">
      <p>{t('twins.off')}</p>
      <a href="#/moi/experiences" className="link-action">
        {t('twins.toLabo')}
      </a>
    </div>
  )
}

export function TwinRow({ group }) {
  const t = useT()
  const due = dueLabel(group)
  return (
    <li>
      <a className="twins-row" href={twinHref(group.key)}>
        <span className="twins-row__jp" lang="ja">
          {groupTitle(group)}
        </span>
        <span className="twins-row__meta">
          {group.yours && <span className="twins-row__yours">{t('twins.yours')}</span>}
          <span className={group.due_now ? 'twins-row__due twins-row__due--now' : 'twins-row__due'}>{t(due.key, due)}</span>
        </span>
        <Icon name="chevron-right" size={18} className="twins-row__go" />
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
    getTwins()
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
      <p className="twins-screen__intro">{t('twins.listIntro')}</p>
      {data === null && !banner && <p className="muted">{t('twins.loading')}</p>}
      {data && data.groups.length === 0 && <p className="card twins-screen__empty">{t('twins.none')}</p>}
      {data && data.groups.length > 0 && (
        <ul className="twins-list">
          {data.groups.map((g) => (
            <TwinRow key={g.key} group={g} />
          ))}
        </ul>
      )}
      {data && data.waiting > 0 && <p className="muted twins-screen__waiting">{t('twins.waiting', { n: data.waiting })}</p>}
    </>
  )
}

function Practice({ groupKey }) {
  const t = useT()
  const [round, setRound] = useState(null)
  const [state, setState] = useState('loading') // loading | ready | off | missing | failed
  const [banner, setBanner] = useState('')
  useEffect(() => {
    let ignore = false
    getTwinGroup(groupKey)
      .then((r) => {
        if (ignore) return
        if (isTwinRound(r)) {
          setRound(r)
          setState('ready')
          track('twins_open', { feature: 'twins', props: { origin: r.origin } })
        } else setState('missing')
      })
      .catch((e) => {
        if (ignore) return
        if (e?.status === 403) setState('off')
        else if (e?.status === 404 || e?.status === 409) setState('missing')
        else {
          setBanner(errorMessage(e))
          setState('failed')
        }
      })
    return () => {
      ignore = true
    }
  }, [groupKey])
  if (state === 'off') return <Off />
  return (
    <>
      <Banner>{banner}</Banner>
      {state === 'loading' && <p className="muted">{t('twins.loading')}</p>}
      {state === 'missing' && (
        <div className="card twins-screen__empty">
          <p>{t('twins.missing')}</p>
          <a href="#/jumeaux" className="link-action">
            {t('twins.all')}
          </a>
        </div>
      )}
      {state === 'ready' && (
        <TwinsRound
          round={round}
          submit={(answers) => postTwinRound(round.key, 'practice', answers)}
          doneLabel={t('twins.backToList')}
          onDone={() => go('/jumeaux')}
        />
      )}
    </>
  )
}

// #/jumeaux: the learner's groups of look-alike words, and #/jumeaux/<key>: practise one on demand.
export default function Twins({ groupKey = null }) {
  const t = useT()
  return (
    <main className="twins-screen">
      <header className="twins-screen__head">
        <a href={groupKey ? '#/jumeaux' : '#/pratiquer'} className="twins-screen__back" aria-label={t(groupKey ? 'twins.backToList' : 'twins.backToProgress')}>
          <Icon name="chevron-left" size={22} />
        </a>
        <div className="twins-screen__title">
          <span lang="ja" className="twins-screen__title-jp" aria-hidden="true">
            双子
          </span>
          <h1 className="twins-screen__title-fr">{t('twins.title')}</h1>
        </div>
      </header>
      <SoftGate />
      {groupKey ? <Practice groupKey={groupKey} /> : <List />}
    </main>
  )
}
