import { useCallback, useEffect, useRef, useState } from 'react'
import { getMe, updateSettings } from '../api.js'
import { ArtImg } from '../components/Art.jsx'
import Icon from '../components/Icon.jsx'
import MidDot from '../components/MidDot.jsx'
import Seal from '../components/Seal.jsx'
import { Lantern } from '../components/WeekDots.jsx'
import AudioDemo from '../components/labo/AudioDemo.jsx'
import DojoDemo from '../components/labo/DojoDemo.jsx'
import FadeDemo from '../components/labo/FadeDemo.jsx'
import GoldenDemo from '../components/labo/GoldenDemo.jsx'
import HintDemo from '../components/labo/HintDemo.jsx'
import KanjiDemo from '../components/labo/KanjiDemo.jsx'
import KanaDemo from '../components/labo/KanaDemo.jsx'
import KonDemo from '../components/labo/KonDemo.jsx'
import MusicDemo from '../components/labo/MusicDemo.jsx'
import MysteryDemo from '../components/labo/MysteryDemo.jsx'
import QuizDemo from '../components/labo/QuizDemo.jsx'
import SpeakingDemo from '../components/labo/SpeakingDemo.jsx'
import SurvivalDemo from '../components/labo/SurvivalDemo.jsx'
import TwinsDemo from '../components/labo/TwinsDemo.jsx'
import VigilDemo from '../components/labo/VigilDemo.jsx'
import WritingDemo from '../components/labo/WritingDemo.jsx'
import laboTexts from '../i18n/labo.js'
import { addTexts, has, useT } from '../i18n/index.js'
import { EXTRA_FIELDS, featuresByStatus, sourcesOf, textKey, withDojoAudio, withMusic } from '../lib/features.js'
import { liftLoops } from '../lib/motion.js'
import { loadTracks } from '../lib/music.js'
import { loadIndex } from '../lib/dojo.js'
import { flagsOf, readVotes, saveVotes, VOTES } from '../lib/labo.js'
import { track } from '../lib/track.js'
import { daypart, sceneName, season } from '../lib/universe.js'
import '../components/labo/Demos.css'
import './Labo.css'

// This screen's texts, out of the main chunk (i18n/labo.js).
addTexts(laboTexts)

const DEMOS = {
  kana: KanaDemo,
  audio: AudioDemo,
  golden: GoldenDemo,
  hint: HintDemo,
  fade: FadeDemo,
  quiz: QuizDemo,
  mystery: MysteryDemo,
  kon: KonDemo,
  vigil: VigilDemo,
  twins: TwinsDemo,
  survival: SurvivalDemo,
  dojo: DojoDemo,
  kanji: KanjiDemo,
  writing: WritingDemo,
  speaking: SpeakingDemo,
  music: MusicDemo,
}
const GROUP_JP = { live: '在', test: '試', soon: '芽' }
// Kon on the shrine steps, framed wide.
const CROP = '150 250 960 540'

function Hero({ counts }) {
  const t = useT()
  const part = daypart()
  // The flask's bob as a Web Animation (motion.js, liftLoops); the lanterns lift their own.
  const stage = useRef(null)
  useEffect(() => liftLoops(stage.current), [])
  return (
    <header className="labo-hero" ref={stage}>
      <div className={`labo-hero__stage labo-hero__stage--${part}`}>
        <ArtImg name={sceneName(season(), part)} viewBox={CROP} className="labo-hero__scene" />
        <div className="labo-hero__lanterns" aria-hidden="true">
          <Lantern lit />
          <Lantern lit />
          <Lantern lit />
        </div>
        <span className="labo-hero__flask" aria-hidden="true">
          <Icon name="flask" size={30} strokeWidth={2.4} />
        </span>
      </div>
      <div className="labo-hero__text">
        <p className="labo-hero__jp" lang="ja" aria-hidden="true">
          {t('lab.titleJp')}
        </p>
        <h1 className="labo-hero__title">{t('lab.title')}</h1>
        <p className="labo-hero__intro">{t('lab.intro')}</p>
        <ul className="labo-hero__counts">
          {counts.map(({ status, n }) => (
            <li key={status} className={`labo-chip labo-chip--${status}`}>
              <span>{t(`lab.group.${status}`)}</span> <strong>{n}</strong>
            </li>
          ))}
        </ul>
      </div>
    </header>
  )
}

// role="switch" button: one tap flips it, its label says what it switches.
function TestSwitch({ id, on, busy, failed, onChange }) {
  const t = useT()
  const labelId = `switch-${id}`
  return (
    <div className="lab-switch">
      <span id={labelId} className="lab-switch__label">
        {t('lab.switch')}
      </span>
      <button
        type="button"
        role="switch"
        aria-checked={on}
        aria-labelledby={labelId}
        className={`lab-switch__toggle${on ? ' lab-switch__toggle--on' : ''}`}
        disabled={busy}
        onClick={() => onChange(!on)}
      >
        <span className="lab-switch__knob" aria-hidden="true" />
        <span className="lab-switch__state" aria-hidden="true">
          {t(on ? 'lab.switchOn' : 'lab.switchOff')}
        </span>
      </button>
      {failed && (
        <p className="lab-switch__failed" role="status">
          {t('lab.switchFailed')}
        </p>
      )}
    </div>
  )
}

function Votes({ id, vote, onVote }) {
  const t = useT()
  const groupId = `vote-${id}`
  return (
    <div className="lab-votes">
      <p id={groupId} className="lab-block__kicker">
        {t('lab.vote')}
      </p>
      <div className="lab-votes__buttons" role="group" aria-labelledby={groupId}>
        {VOTES.map((v) => (
          <button
            key={v}
            type="button"
            className={`lab-vote lab-vote--${v}${vote === v ? ' lab-vote--on' : ''}`}
            aria-pressed={vote === v}
            onClick={() => onVote(v)}
          >
            {vote === v && <Icon name="check" size={18} strokeWidth={3} />}
            {t(`lab.${v}`)}
          </button>
        ))}
      </div>
      <p className="lab-votes__thanks" aria-live="polite">
        {vote ? t('lab.voted') : ''}
      </p>
    </div>
  )
}

function FeatureCard({ feature, vote, onVote, flag, onFlag, onOpen, onTry }) {
  const t = useT()
  const { id, status, icon, href, demo } = feature
  const sources = sourcesOf(feature)
  const Demo = demo ? DEMOS[demo] : null
  const soon = status === 'soon'
  const off = status === 'test' && flag && !flag.on
  return (
    <li className={`lab-card lab-card--${status}${off ? ' lab-card--off' : ''}`}>
      <details onToggle={(event) => event.currentTarget.open && onOpen(id)}>
        <summary className="lab-card__summary">
          <Seal kanji={icon} size="sm" locked={soon} className={status === 'test' ? 'seal--gold' : ''} />
          <span className="lab-card__head">
            <span className="lab-card__name">{t(textKey(id, 'name'))}</span>
            {(Demo || (status === 'test' && flag)) && (
              <span className="lab-card__tags">
                {Demo && <span className="lab-tag">{t('lab.demoTag')}</span>}
                {status === 'test' && flag && (
                  <span className={`lab-tag lab-tag--${flag.on ? 'on' : 'off'}`}>{t(flag.on ? 'lab.switchOn' : 'lab.switchOff')}</span>
                )}
              </span>
            )}
          </span>
          <Icon name="chevron-right" size={20} className="lab-card__chevron" />
        </summary>
        <div className="lab-card__body">
          <section className="lab-block">
            <h3 className="lab-block__kicker">{t('lab.what')}</h3>
            <p><MidDot text={t(textKey(id, 'what'))} /></p>
          </section>
          <section className="lab-block lab-block--why">
            <h3 className="lab-block__kicker">{t(soon ? 'lab.whySoon' : 'lab.why')}</h3>
            <p>{t(textKey(id, 'why'))}</p>
            {sources.length > 0 && (
              <p className="lab-block__source">
                {t(sources.length > 1 ? 'lab.sources' : 'lab.source')}{' '}
                {sources.map((source, i) => (
                  <span key={source.url}>
                    {i > 0 && ', '}
                    <a href={source.url} target="_blank" rel="noopener noreferrer">
                      {source.label}
                    </a>
                  </span>
                ))}
              </p>
            )}
          </section>
          <section className="lab-block">
            <h3 className="lab-block__kicker">{t(soon ? 'lab.whereSoon' : 'lab.where')}</h3>
            <p>{t(textKey(id, 'where'))}</p>
            {href && (
              <a className="lab-block__go" href={href}>
                {t('lab.go')}
                <Icon name="chevron-right" size={18} />
              </a>
            )}
          </section>
          {EXTRA_FIELDS.filter((field) => has(textKey(id, field))).map((field) => (
            <section key={field} className={`lab-block lab-block--${field}`}>
              <h3 className="lab-block__kicker">{t(`lab.${field}`)}</h3>
              <p>{t(textKey(id, field))}</p>
            </section>
          ))}
          {Demo && (
            <section className="lab-block lab-block--try">
              <h3 className="lab-block__kicker">{t('lab.try')}</h3>
              <p className="lab-block__note">{t('lab.tryNote')}</p>
              <Demo onTry={() => onTry(id)} />
            </section>
          )}
          {status === 'test' && flag && <TestSwitch id={id} {...flag} onChange={(on) => onFlag(id, on)} />}
          <Votes id={id} vote={vote} onVote={(v) => onVote(id, v)} />
        </div>
      </details>
    </li>
  )
}

export default function Labo() {
  const t = useT()
  const [me, setMe] = useState(null)
  const [flags, setFlags] = useState(() => flagsOf(null))
  const [flagState, setFlagState] = useState({}) // id -> {busy, failed}
  const [votes, setVotes] = useState(readVotes)
  // The ear dojo is tested once its voices exist (/audio/dojo/index.json); until then it stays "soon".
  const [dojoReady, setDojoReady] = useState(false)
  // The background music is in place once /music/index.json lists a track.
  const [musicReady, setMusicReady] = useState(false)
  const tried = useRef(new Set())
  const opened = useRef(new Set())

  useEffect(() => {
    track('lab_open')
    let ignore = false
    getMe()
      .then((data) => {
        if (ignore) return
        setMe(data)
        setFlags(flagsOf(data))
      })
      .catch(() => {}) // Without /api/me the switches stay on and there is no admin link.
    loadIndex().then((index) => !ignore && setDojoReady(index !== null))
    loadTracks().then((list) => !ignore && setMusicReady(list.length > 0))
    return () => {
      ignore = true
    }
  }, [])

  const onOpen = useCallback((id) => {
    if (opened.current.has(id)) return
    opened.current.add(id)
    track('lab_open', { feature: id })
  }, [])

  const onTry = useCallback((id) => {
    if (tried.current.has(id)) return
    tried.current.add(id)
    track('lab_try', { feature: id })
  }, [])

  const onVote = (id, vote) => {
    if (votes[id] === vote) return
    const next = { ...votes, [id]: vote }
    setVotes(next)
    saveVotes(next)
    track('lab_vote', { feature: id, props: { vote } })
  }

  const onFlag = async (id, on) => {
    const before = flags[id]
    setFlags((f) => ({ ...f, [id]: on }))
    setFlagState((s) => ({ ...s, [id]: { busy: true, failed: false } }))
    try {
      const data = await updateSettings({ flags: { [id]: on } })
      if (data && typeof data.flags === 'object') setFlags(flagsOf(data))
      setFlagState((s) => ({ ...s, [id]: { busy: false, failed: false } }))
      track('lab_toggle', { feature: id, props: { on } })
    } catch {
      setFlags((f) => ({ ...f, [id]: before }))
      setFlagState((s) => ({ ...s, [id]: { busy: false, failed: true } }))
    }
  }

  const groups = featuresByStatus(withMusic(withDojoAudio(undefined, dojoReady), musicReady))
  return (
    <main className="labo">
      <a href="#/moi" className="labo__back" aria-label={t('me.back')}>
        <Icon name="chevron-left" size={22} />
        <span>{t('tab.me')}</span>
      </a>
      <Hero counts={groups.map((g) => ({ status: g.status, n: g.items.length }))} />

      {groups.map(({ status, items }) => (
        <section key={status} className={`labo-group labo-group--${status}`} aria-labelledby={`group-${status}`}>
          <div className="labo-group__head">
            <span className="labo-group__jp" lang="ja" aria-hidden="true">
              {GROUP_JP[status]}
            </span>
            <div>
              <h2 id={`group-${status}`} className="labo-group__title">
                {t(`lab.group.${status}`)}
                <span className="labo-group__count">{t('lab.count', { n: items.length })}</span>
              </h2>
              <p className="labo-group__text">{t(`lab.group.${status}Text`)}</p>
            </div>
          </div>
          <ul className="labo-group__list">
            {items.map((feature) => (
              <FeatureCard
                key={feature.id}
                feature={feature}
                vote={votes[feature.id] ?? null}
                onVote={onVote}
                flag={status === 'test' ? { on: flags[feature.id], ...flagState[feature.id] } : null}
                onFlag={onFlag}
                onOpen={onOpen}
                onTry={onTry}
              />
            ))}
          </ul>
        </section>
      ))}

      <a href="#/village/idees?from=labo" className="link-action labo__ideas">
        {t('ideas.link')}
      </a>

      {/* The admins' dashboard has its own screen (Moi › Tableau de bord, #/moi/admin). */}
      {me?.is_admin === true && (
        <a href="#/moi/admin" className="link-action labo__admin">
          {t('admin.open')}
        </a>
      )}
    </main>
  )
}
