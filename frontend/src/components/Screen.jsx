import Icon from './Icon.jsx'
import './Screen.css'

// The head of a screen: its kanji and its name, with a way back when it sits under a tab (a tab's own screen has
// none: the tab bar is the way).
export function ScreenHead({ jp, title, back, backLabel, children }) {
  return (
    <header className="screen-head">
      {back && (
        <a href={back} className="screen-head__back" aria-label={backLabel}>
          <Icon name="chevron-left" size={22} />
        </a>
      )}
      <div className="screen-head__title">
        <span lang="ja" className="screen-head__jp" aria-hidden="true">
          {jp}
        </span>
        <h1 className="screen-head__name">{title}</h1>
      </div>
      {children}
    </header>
  )
}

// One way into a feature: its hanko, its name, one line, a chevron. The same row on Pratiquer, Moi and Réglages.
export function EntryRow({ href, hanko, title, sub, badge, accent = false, onClick, vt }) {
  return (
    <a href={href} className={`card entry${accent ? ' entry--accent' : ''}`} onClick={onClick} data-vt={vt}>
      <span className="entry__hanko" lang="ja" aria-hidden="true">
        {hanko}
      </span>
      <span className="entry__text">
        <strong>{title}</strong>
        {sub && <span>{sub}</span>}
      </span>
      {badge != null && <span className="entry__badge">{badge}</span>}
      <Icon name="chevron-right" size={22} className="entry__chevron" />
    </a>
  )
}
