import { useEffect, useState } from 'react'
import { getMe } from '../api.js'
import { EntryRow, ScreenHead } from '../components/Screen.jsx'
import { useT } from '../i18n/index.js'
import { flagsOf } from '../lib/labo.js'
import { firstVisit } from '../lib/motion.js'
import { PRACTICES } from '../lib/practice.js'
import './Practice.css'

// Pratiquer: every way to practise beside the daily session, each with the same row. "Mes erreurs" first: one page
// for the mistakes of every kind, and one button that runs their practice.
export default function Practice() {
  const t = useT()
  const [flags, setFlags] = useState(null)
  const [stagger] = useState(() => firstVisit('practice'))

  useEffect(() => {
    let ignore = false
    getMe()
      .then((me) => !ignore && setFlags(flagsOf(me)))
      .catch(() => !ignore && setFlags(flagsOf(null)))
    return () => {
      ignore = true
    }
  }, [])

  // While /api/me is on its way, every switch counts as on (as the Labo does): the rows do not jump in later.
  const on = flags ?? flagsOf(null)
  const shown = PRACTICES.filter((p) => !p.flag || on[p.flag])
  const off = PRACTICES.length - shown.length

  return (
    <main className="practice">
      <ScreenHead jp="練習" title={t('practice.title')} />
      <p className="screen-intro">{t('practice.intro')}</p>

      <EntryRow href="#/pratiquer/erreurs" hanko="違" title={t('mistakes.title')} sub={t('practice.mistakesSub')} accent vt="mistakes" />

      <h2 className="screen-section">{t('practice.exercises')}</h2>
      <ul className={`entry-list${stagger ? ' stagger' : ''}`}>
        {shown.map((p, i) => (
          <li key={p.id} style={{ '--i': i }}>
            <EntryRow href={p.href} hanko={p.hanko} title={t(p.title)} sub={t(p.sub)} />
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
