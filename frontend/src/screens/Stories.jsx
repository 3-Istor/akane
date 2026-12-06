import { useState } from 'react'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import Art from '../components/Art.jsx'
import { useAfterMove } from '../components/AfterMove.jsx'
import Icon from '../components/Icon.jsx'
import { useT } from '../i18n/index.js'
import { companionForTheme, themeLabel } from '../lib/universe.js'
import { errorMessage, sessionExpired } from '../lib/errors.js'
import { useKept } from '../lib/kept.js'
import './Stories.css'

// Stories drawn inside the move into Lire (a screen and a half); the rest once it has ended (AfterMove).
const FIRST = 6

export default function Stories() {
  const t = useT()
  const [attempt, setAttempt] = useState(0)
  // Lire: the stories, and the scenes to say what they taught (Labo switch `speaking`, on by default: shown at once,
  // gone only once /api/me says it is off). Both drawn at once when Home fetched them (lib/kept.js).
  const list = useKept('/stories', attempt)
  const account = useKept('/me')
  const stories = list.data ? (Array.isArray(list.data) ? list.data : []) : null
  const banner = list.error && !list.data ? errorMessage(list.error) : ''
  const speaking = account.data?.flags?.speaking !== false
  const episodes = account.data?.flags?.episodes !== false

  const readCount = stories?.filter((s) => s.read).length ?? 0
  const all = useAfterMove()

  return (
    <main className="stories">
      <header className="stories__head">
        <div className="stories__title">
          <span lang="ja" className="stories__title-jp" aria-hidden="true">
            物語
          </span>
          <h1 className="stories__title-fr">{t('stories.title')}</h1>
        </div>
        {stories && stories.length > 0 && (
          <span className="stories__count">
            {t('stories.read', { read: readCount, total: stories.length })}
          </span>
        )}
      </header>

      <Banner
        action={
          banner === sessionExpired() ? (
            <Button variant="paper" size="sm" onClick={() => window.location.reload()}>
              {t('common.reload')}
            </Button>
          ) : (
            <Button variant="paper" size="sm" onClick={() => setAttempt((n) => n + 1)}>
              {t('common.retry')}
            </Button>
          )
        }
      >
        {banner}
      </Banner>

      {speaking && (
        <a href="#/scenes" className="card stories__scenes">
          <span lang="ja" className="stories__scenes-jp" aria-hidden="true">
            言
          </span>
          <span className="stories__scenes-text">
            <strong>{t('scenes.progressLink')}</strong>
            <span>{t('scenes.progressSub')}</span>
          </span>
          <Icon name="chevron-right" size={22} />
        </a>
      )}

      {episodes && (
        <a href="#/episodes" className="card stories__scenes">
          <span lang="ja" className="stories__scenes-jp" aria-hidden="true">
            幕
          </span>
          <span className="stories__scenes-text">
            <strong>{t('stories.episodesLink')}</strong>
            <span>{t('stories.episodesSub')}</span>
          </span>
          <Icon name="chevron-right" size={22} />
        </a>
      )}

      {stories === null && !banner && <p className="muted">{t('stories.loading')}</p>}

      {stories && stories.length === 0 && <p className="muted">{t('stories.empty')}</p>}

      {stories && stories.length > 0 && (
        <ul className="stories__list">
          {(all ? stories : stories.slice(0, FIRST)).map((story) => (
            <li key={story.slug}>
              <a
                href={`#/story/${encodeURIComponent(story.slug)}`}
                className={`card stories__item${story.read ? ' stories__item--read' : ''}`}
              >
                <span className={`stories__teller stories__teller--${companionForTheme(story.theme).id}`} aria-hidden="true">
                  <Art name={companionForTheme(story.theme).art} decorative still />
                </span>
                <span className="stories__meta">
                  {t('stories.meta', { theme: themeLabel(story.theme), level: story.level })}
                </span>
                <span lang="ja" className="stories__jp">
                  {story.title_jp}
                </span>
                <span className="stories__fr">{story.title_fr}</span>
                <span className="stories__state">
                  {story.read ? (
                    <>
                      <Icon name="check" size={18} /> {t('stories.isRead')}
                    </>
                  ) : (
                    t('stories.toRead')
                  )}
                </span>
              </a>
            </li>
          ))}
        </ul>
      )}
    </main>
  )
}
