import { useT } from '../i18n/index.js'
import { TABS, tabFor } from '../lib/tabs.js'
import Icon from './Icon.jsx'
import './TabBar.css'

export { TABS, tabFor }

// The bar at the foot of the main screens. The spacer keeps the end of the page above it. The vermilion mark is
// its own element so a tab change can slide it from one tab to the next (view-transition-name in theme/motion.css).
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
                  {on && <span className="tabbar__mark" aria-hidden="true" />}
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
