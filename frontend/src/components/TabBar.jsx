import { useT } from '../i18n/index.js'
import Icon from './Icon.jsx'
import './TabBar.css'

export const TABS = [
  { route: 'home', href: '#/', icon: 'home', label: 'tab.home' },
  { route: 'stories', href: '#/stories', icon: 'book', label: 'tab.stories' },
  { route: 'progress', href: '#/progress', icon: 'chart', label: 'tab.progress' },
  { route: 'village', href: '#/village', icon: 'village', label: 'tab.village' },
  { route: 'labo', href: '#/labo', icon: 'flask', label: 'tab.labo' },
]

// Screens that show the bar, and the tab each one lights. Focus screens (session, story, placement) have none.
// The profile is your own card in the village: it lights the Village tab.
const TAB_OF = {
  home: 'home',
  stories: 'stories',
  progress: 'progress',
  pitfalls: 'progress',
  profile: 'village',
  labo: 'labo',
  village: 'village',
  place: 'village',
  ideas: 'village',
  villager: 'village',
  jlpt: 'progress',
  kanjiList: 'progress',
  kanji: 'progress',
  writing: 'progress',
  writingDictation: 'progress',
  writingSentence: 'progress',
  survival: 'home',
  twins: 'progress',
  twin: 'progress',
  scenes: 'progress',
  bilan: 'progress',
  bilanView: 'progress',
  bilanWord: 'progress',
}

export function tabFor(routeName) {
  return TAB_OF[routeName] ?? null
}

// The bar at the foot of the main screens. The spacer keeps the end of the page above it.
export default function TabBar({ active }) {
  const t = useT()
  return (
    <>
      <div className="tabbar-spacer" aria-hidden="true" />
      <nav className="tabbar" aria-label={t('tab.nav')}>
        <ul className="tabbar__list">
          {TABS.map((tab) => {
            const on = tab.route === active
            return (
              <li key={tab.route} className="tabbar__item">
                <a href={tab.href} className={`tabbar__tab${on ? ' tabbar__tab--on' : ''}`} aria-current={on ? 'page' : undefined}>
                  <Icon name={tab.icon} size={24} strokeWidth={on ? 2.5 : 2.2} />
                  <span className="tabbar__label">{t(tab.label)}</span>
                </a>
              </li>
            )
          })}
        </ul>
      </nav>
    </>
  )
}
