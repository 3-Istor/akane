import { useT } from '../i18n/index.js'
import Icon from './Icon.jsx'
import '../screens/Scenes.css'

// The suggestion of Home and of the list of scenes: a story read this week leads to its scene. Its own module, so
// Home does not carry the scenes screen and its judge (screens/Scenes.jsx, lib/scenes.js).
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
