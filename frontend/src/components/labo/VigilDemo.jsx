import { useState } from 'react'
import { getLanguage, useT } from '../../i18n/index.js'
import Button from '../Button.jsx'
import WordFlip from '../WordFlip.jsx'

const WORDS = [
  { slug: 'demo-ame', jp: '雨', reading: 'あめ', meaning: { fr: 'pluie', en: 'rain' }, why: 'new' },
  { slug: 'demo-eki', jp: '駅', reading: 'えき', meaning: { fr: 'gare', en: 'station' }, why: 'missed' },
  { slug: 'demo-hon', jp: '本', reading: 'ほん', meaning: { fr: 'livre', en: 'book' }, why: 'new' },
]

// La veillée on three pretend words: flip, no rating, then what happens tomorrow morning.
export default function VigilDemo({ onTry }) {
  const t = useT()
  const [round, setRound] = useState(0)
  const [done, setDone] = useState(false)
  const lang = getLanguage() === 'en' ? 'en' : 'fr'
  const words = WORDS.map((w) => ({ ...w, meaning_fr: w.meaning[lang] }))
  const finish = () => {
    onTry?.()
    setDone(true)
  }
  return (
    <div className="demo demo--vigil">
      {done ? (
        <>
          <p className="demo__text">{t('demo.vigil.after')}</p>
          <Button
            variant="paper"
            size="sm"
            className="demo__again"
            onClick={() => {
              setDone(false)
              setRound((n) => n + 1)
            }}
          >
            {t('demo.again')}
          </Button>
        </>
      ) : (
        <WordFlip key={round} words={words} audio={false} tone="paper" doneLabel={t('demo.vigil.done')} onDone={finish} />
      )}
    </div>
  )
}
