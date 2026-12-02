import { useT } from '../i18n/index.js'

const PARTS = [
  { route: 'village', href: '#/village', jp: '隣人', label: 'village.nav.neighbours' },
  { route: 'place', href: '#/village/place', jp: '広場', label: 'village.nav.place' },
  { route: 'ideas', href: '#/village/idees', jp: '意見箱', label: 'village.nav.ideas' },
]

// The village's title and its three parts, as paper tabs.
export default function VillageHead({ active }) {
  const t = useT()
  return (
    <header className="village-head">
      <div className="village-head__title">
        <span lang="ja" className="village-head__jp" aria-hidden="true">
          村
        </span>
        <h1 className="village-head__fr">{t('village.title')}</h1>
      </div>
      <nav aria-label={t('village.nav')}>
        <ul className="village-tabs">
          {PARTS.map((p) => (
            <li key={p.route}>
              <a
                href={p.href}
                className={`village-tabs__tab${p.route === active ? ' village-tabs__tab--on' : ''}`}
                aria-current={p.route === active ? 'page' : undefined}
              >
                <span lang="ja" className="village-tabs__jp" aria-hidden="true">
                  {p.jp}
                </span>
                <span>{t(p.label)}</span>
              </a>
            </li>
          ))}
        </ul>
      </nav>
    </header>
  )
}
