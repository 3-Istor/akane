import { useState } from 'react'
import { useT } from '../../i18n/index.js'
import { demoVerdict } from '../../lib/labo.js'
import Button from '../Button.jsx'
import KonNotebook from '../KonNotebook.jsx'

const READING = 'がっこう'

// Kon's notebook on a pretend mistake (学校 read がこう): judged here, nothing is sent.
export default function KonDemo({ onTry }) {
  const t = useT()
  const [round, setRound] = useState(0)
  const [done, setDone] = useState(false)
  const mistake = {
    answer_id: 0,
    kind: 'typo',
    word: { slug: 'gakkou', jp: '学校', meaning_fr: t('demo.kon.meaning') },
    kon_reading: 'がこう',
    choices: ['がこう', 'がっこう', 'かっこう'],
    confused_with: null,
  }
  const judge = async (typed) => {
    onTry?.()
    return { verdict: demoVerdict(typed, READING), reading: READING }
  }
  const again = () => {
    setDone(false)
    setRound((n) => n + 1)
  }
  return (
    <div className="demo demo--kon">
      {done ? (
        <Button variant="paper" size="sm" className="demo__again" onClick={again}>
          {t('demo.again')}
        </Button>
      ) : (
        <KonNotebook key={round} mistake={mistake} judge={judge} audio={false} doneLabel={t('demo.again')} onDone={again} />
      )}
    </div>
  )
}
