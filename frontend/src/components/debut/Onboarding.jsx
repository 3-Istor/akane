import { useState } from 'react'
import Button from '../Button.jsx'
import { useT } from '../../i18n/index.js'
import './texts.js'
import './Debut.css'

const LEVELS = ['zero', 'hira', 'kana', 'kanji']
const JLPT = ['n5', 'n4', 'n3', 'n2', 'n1']

// "Où en es-tu ?": shown once to a new account (or one that accepted the offer), before the placement.
// `onChoose(level)` saves it; the placement goes on from there.
export default function Onboarding({ onChoose, busy }) {
  const t = useT()
  const [jlpt, setJlpt] = useState(false)
  return (
    <section className="onboarding" aria-labelledby="onboarding-title">
      <h2 id="onboarding-title" className="onboarding__title">
        {t('debut.levelTitle')}
      </h2>
      <p className="muted">{t('debut.levelIntro')}</p>
      <div className="onboarding__levels">
        {LEVELS.map((level) => (
          <Button key={level} variant="paper" block sub={t(`debut.level.${level}Sub`)} onClick={() => onChoose(level)} disabled={busy}>
            {t(`debut.level.${level}`)}
          </Button>
        ))}
        <Button variant="paper" block sub={t('debut.level.jlptSub')} aria-expanded={jlpt} onClick={() => setJlpt((x) => !x)} disabled={busy}>
          {t('debut.level.jlpt')}
        </Button>
        {jlpt && (
          <div className="onboarding__jlpt" role="group" aria-label={t('debut.level.jlpt')}>
            {JLPT.map((n) => (
              <Button key={n} variant="indigo" size="sm" onClick={() => onChoose(n)} disabled={busy}>
                {n.toUpperCase()}
              </Button>
            ))}
          </div>
        )}
      </div>
      {busy && <p className="muted" role="status">{t('debut.levelSaving')}</p>}
    </section>
  )
}
