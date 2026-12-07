import { useState } from 'react'
import { EntryRow, ScreenHead } from '../components/Screen.jsx'
import { useT } from '../i18n/index.js'
import { useKept } from '../lib/kept.js'
import { flagsOf } from '../lib/labo.js'
import { firstVisit } from '../lib/motion.js'
import { PRACTICES } from '../lib/practice.js'
import './Practice.css'

// Pratiquer: every way to practise beside the daily session, each with the same row. "Mes erreurs" first: one page
// for the mistakes of every kind, and one button that runs their practice.
const SHORT = { kanji: 'Kanji', atelier: 'Atelier', writing: 'Écrire', twins: 'Jumeaux', dojo: 'Oreille', jlpt: 'Cap JLPT', scenes: 'Scènes', survival: 'Survie', kana: 'Kana' }

export default function Practice() {
  const t = useT()
  const [stagger] = useState(() => firstVisit('practice'))
  // The switches, at once when Home brought the account (lib/kept.js).
  const me = useKept('/me')
  const flags = me.data ? flagsOf(me.data) : me.error ? flagsOf(null) : null

  // While /api/me is on its way, every switch counts as on (as the Labo does): the rows do not jump in later.
  const on = flags ?? flagsOf(null)
  const shown = PRACTICES.filter((p) => !p.flag || on[p.flag])
  const off = PRACTICES.length - shown.length

  return (
    <main className="practice">
      <ScreenHead jp="練習" title={t('practice.title')} />
      <p className="screen-intro">{t('practice.intro')}</p>

      {/* Maquette UX : ce qui sert aujourd'hui en premier, le reste en grille compacte. */}
      <h2 className="screen-section">Pour toi aujourd'hui</h2>
      <ul className="entry-list">
        <li>
          <EntryRow href="#/pratiquer/erreurs" hanko="違" title={t('mistakes.title')} sub="6 mots qui résistent, 1 kanji raté à l'écrit" accent vt="mistakes" />
        </li>
        <li>
          <EntryRow href="#/jumeaux" hanko="双" title={t('twins.title')} sub="昼ご飯 et 彼 : un groupe à revoir aujourd'hui" />
        </li>
        <li>
          <EntryRow href="#/atelier" hanko="部" title={t('practice.atelierTitle')} sub="Prochaine leçon : 木, l'arbre (24 kanji)" />
        </li>
      </ul>

      <h2 className="screen-section">Toutes les pratiques</h2>
      <ul className="practice__grid">
        {shown.map((p) => (
          <li key={p.id}>
            <a href={p.href} className="practice__tile">
              <span className="practice__tile-hanko" lang="ja" aria-hidden="true">
                {p.hanko}
              </span>
              <span className="practice__tile-name">{SHORT[p.id] ?? t(p.title)}</span>
            </a>
          </li>
        ))}
      </ul>

      {off > 0 && (
        <p className="practice__off">
          {t('practice.off', { n: off })}{' '}
          <a href="#/moi/experiences" className="link-action">
            {t('practice.toLabo')}
          </a>
        </p>
      )}
    </main>
  )
}
