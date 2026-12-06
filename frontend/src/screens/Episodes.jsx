import { useEffect, useState } from 'react'
import { getEpisodes } from '../api.js'
import Banner from '../components/Banner.jsx'
import Icon from '../components/Icon.jsx'
import episodesTexts from '../i18n/episodes.js'
import { addTexts, getLanguage, useT } from '../i18n/index.js'
import { formatDay, waitWords } from '../lib/episode.js'
import { errorMessage } from '../lib/errors.js'
import './Episodes.css'
import { Gate as SoftGate } from '../components/debut/Lazy.jsx'

addTexts(episodesTexts)

// Le fil de Kon (docs/superpowers/specs/2026-12-06-episodes-design.md): the season's arc and its episodes, under Lire.
// Seen ones are watched again whenever; the next new one says why it waits; the later ones keep their story.
export default function Episodes() {
  const t = useT()
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [off, setOff] = useState(false)

  useEffect(() => {
    let ignore = false
    getEpisodes()
      .then((d) => !ignore && setData(d))
      .catch((e) => {
        if (ignore) return
        if (e?.status === 403) setOff(true)
        else setError(errorMessage(e))
      })
    return () => {
      ignore = true
    }
  }, [])

  const day = (iso) => formatDay(iso, getLanguage())

  return (
    <main className="episodes">
      <header className="scene-head episodes__head">
        <a href="#/stories" className="episodes__back" aria-label={t('tab.read')}>
          <Icon name="chevron-left" size={22} />
        </a>
        <span className="episodes__hanko" lang="ja" aria-hidden="true">
          幕
        </span>
        <div className="episodes__head-text">
          <p className="episodes__kicker">{t('episodes.kicker')}</p>
          <h1 className="episodes__title">{t('episodes.title')}</h1>
        </div>
      </header>
      <SoftGate />
      <Banner>{error}</Banner>
      <p className="episodes__intro">{t('episodes.intro')}</p>
      {off && (
        <section className="card episodes__off">
          <p>{t('episodes.off')}</p>
          <a href="#/moi/experiences" className="link-action">
            {t('episodes.offLink')}
          </a>
        </section>
      )}
      {!data && !error && !off && <p className="muted">{t('episodes.loading')}</p>}
      {data && data.arcs.length === 0 && <p className="muted">{t('episodes.empty')}</p>}
      {data?.arcs.map((arc) => (
        <section key={arc.id} className="episodes__arc" aria-labelledby={`arc-${arc.id}`}>
          <h2 id={`arc-${arc.id}`} className="episodes__arc-title">
            <ruby lang="ja" className="episodes__arc-jp">
              {arc.title_jp}
              <rt>{arc.title_reading}</rt>
            </ruby>
            <span className="episodes__arc-fr">{arc.title_fr}</span>
          </h2>
          <p className="episodes__arc-line">{arc.line_fr}</p>
          <ol className="episodes__list">
            {arc.episodes.map((ep) => (
              <li key={ep.id}>
                <EpisodeCard ep={ep} t={t} day={day} />
              </li>
            ))}
          </ol>
        </section>
      ))}
    </main>
  )
}

export function EpisodeCard({ ep, t, day }) {
  const n = t('episodes.episodeN', { n: ep.n })
  if (ep.status === 'later') {
    return (
      <div className="card episodes__item episodes__item--later" aria-label={`${n} · ${t('episodes.wait.later')}`}>
        <span className="episodes__n">{n}</span>
        <span className="episodes__closed" aria-hidden="true">
          ？
        </span>
      </div>
    )
  }
  const waiting = ep.status === 'wait'
  const words = waiting ? waitWords(ep.wait, day) : null
  // A new episode waiting only for today's session may be read before (its start is what waits).
  const href = !waiting || ep.wait?.reason === 'session' ? `#/episodes/${encodeURIComponent(ep.id)}` : null
  const action = { done: 'episodes.replay', seen: 'episodes.resume', open: 'episodes.play' }[ep.status] ?? 'episodes.read'
  const body = (
    <>
      <span className="episodes__n">
        {n}
        {ep.status !== 'wait' && <span className={`episodes__badge episodes__badge--${ep.status}`}>{t(`episodes.status.${ep.status}`)}</span>}
      </span>
      <ruby lang="ja" className="episodes__jp">
        {ep.title_jp}
        <rt>{ep.title_reading}</rt>
      </ruby>
      <span className="episodes__fr">{ep.title_fr}</span>
      <span className="episodes__summary">{ep.summary_fr}</span>
      {words && <span className="episodes__wait">{t(words.key, words.vars)}</span>}
      {href && (
        <span className="episodes__go">
          {t(action)} <Icon name="chevron-right" size={18} />
        </span>
      )}
    </>
  )
  return href ? (
    <a href={href} className={`card episodes__item episodes__item--${ep.status}`} data-vt>
      {body}
    </a>
  ) : (
    <div className={`card episodes__item episodes__item--${ep.status}`}>{body}</div>
  )
}
