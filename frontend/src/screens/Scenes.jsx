import { useEffect, useState } from 'react'
import { getScenes } from '../api.js'
import Banner from '../components/Banner.jsx'
import Icon from '../components/Icon.jsx'
import { useT } from '../i18n/index.js'
import { errorMessage } from '../lib/errors.js'
import { progressLabel, sceneForStory } from '../lib/scenes.js'
import './Scenes.css'

// The suggestion of Home and of this list: a story read this week leads to its scene.
export function SceneSuggestion({ suggestion, className = '' }) {
  const t = useT()
  if (!suggestion) return null
  return (
    <a href={`#/scenes/${suggestion.scene}`} className={`scenes-suggest ${className}`.trim()}>
      <span className="scenes-suggest__hanko" lang="ja" aria-hidden="true">
        話
      </span>
      <span className="scenes-suggest__text">
        <strong>{t('scenes.suggest', { story: suggestion.story_title })}</strong>
        <span>{t('scenes.suggestSub', { scene: suggestion.title })}</span>
      </span>
      <Icon name="chevron-right" size={20} />
    </a>
  )
}

// The end of a story: its scene, when the switch is on and a scene lists the story.
export function StorySceneLink({ storySlug }) {
  const t = useT()
  const [scene, setScene] = useState(null)
  useEffect(() => {
    let ignore = false
    getScenes()
      .then((data) => !ignore && data?.on && setScene(sceneForStory(data.scenes, storySlug)))
      .catch(() => {}) // Without it, the end of the story is as usual.
    return () => {
      ignore = true
    }
  }, [storySlug])
  if (!scene) return null
  return (
    <a href={`#/scenes/${scene.slug}`} className="btn btn--paper btn--md btn--block story__scene">
      <span>{t('scenes.storyEnd', { scene: scene.title })}</span>
    </a>
  )
}

export default function Scenes() {
  const t = useT()
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let ignore = false
    getScenes()
      .then((d) => !ignore && setData(d))
      .catch((e) => !ignore && setError(errorMessage(e)))
    return () => {
      ignore = true
    }
  }, [])

  return (
    <main className="scenes">
      <header className="scene-head">
        <a href="#/progress" className="scene-head__back" aria-label={t('scenes.backProgress')}>
          <Icon name="chevron-left" size={22} />
        </a>
        <span className="scene-hanko" lang="ja" aria-hidden="true">
          話
        </span>
        <div className="scene-head__text">
          <p className="scene-head__jp" lang="ja">
            話してみよう
          </p>
          <h1 className="scene-head__title">{t('scenes.title')}</h1>
        </div>
      </header>
      <Banner>{error}</Banner>
      <p className="scenes__intro">{t('scenes.intro')}</p>
      {data && !data.on && (
        <section className="card scenes-off">
          <p>{t('scenes.off')}</p>
          <a href="#/labo" className="link-action">
            {t('scenes.offLink')}
          </a>
        </section>
      )}
      {data?.on && <SceneSuggestion suggestion={data.suggestion} />}
      {data && (
        <ul className="scenes__list">
          {data.scenes.map((s) => (
            <li key={s.slug}>
              <a href={`#/scenes/${s.slug}`} className="card scenes-item">
                <span className="scenes-item__hanko" lang="ja" aria-hidden="true">
                  {s.icon}
                </span>
                <span className="scenes-item__text">
                  <span className="scenes-item__title">{s.title}</span>
                  <span className="scenes-item__jp" lang="ja">
                    {s.jp}
                  </span>
                  <span className={`scenes-item__count${s.stuck ? ' scenes-item__count--redo' : ''}`}>
                    {progressLabel(s, t)}
                  </span>
                </span>
                <Icon name="chevron-right" size={20} />
              </a>
            </li>
          ))}
        </ul>
      )}
    </main>
  )
}
