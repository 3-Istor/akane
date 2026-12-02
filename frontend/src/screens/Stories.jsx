import { useEffect, useState } from 'react'
import { listStories } from '../api.js'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import Art from '../components/Art.jsx'
import Icon from '../components/Icon.jsx'
import { useT } from '../i18n/index.js'
import { companionForTheme, themeLabel } from '../lib/universe.js'
import { errorMessage, sessionExpired } from '../lib/errors.js'
import './Stories.css'

export default function Stories() {
  const t = useT()
  const [stories, setStories] = useState(null)
  const [banner, setBanner] = useState('')
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let ignore = false
    listStories()
      .then((data) => {
        if (ignore) return
        setStories(Array.isArray(data) ? data : [])
        setBanner('')
      })
      .catch((error) => !ignore && setBanner(errorMessage(error)))
    return () => {
      ignore = true
    }
  }, [attempt])

  const readCount = stories?.filter((s) => s.read).length ?? 0

  return (
    <main className="stories">
      <header className="stories__head">
        <a href="#/" className="stories__back" aria-label={t('common.backHome')}>
          <Icon name="chevron-left" size={22} />
        </a>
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

      {stories === null && !banner && <p className="muted">{t('stories.loading')}</p>}

      {stories && stories.length === 0 && <p className="muted">{t('stories.empty')}</p>}

      {stories && stories.length > 0 && (
        <ul className="stories__list">
          {stories.map((story) => (
            <li key={story.slug}>
              <a
                href={`#/story/${encodeURIComponent(story.slug)}`}
                className={`card stories__item${story.read ? ' stories__item--read' : ''}`}
              >
                <span className={`stories__teller stories__teller--${companionForTheme(story.theme).id}`} aria-hidden="true">
                  <Art name={companionForTheme(story.theme).art} decorative />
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
