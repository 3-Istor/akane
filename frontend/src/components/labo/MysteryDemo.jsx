import { useState } from 'react'
import { getLanguage, useT } from '../../i18n/index.js'
import { rangeSet, sentenceRange } from '../../lib/lire.js'
import Button from '../Button.jsx'
import Kana from '../Kana.jsx'
import { MysteryBand, MysteryNote } from '../story/Lire.jsx'

// The mystery on a three-sentence pretend story: the question first, then the answer's sentence
// lights up and the note opens, as in a real story when the sentence has been read.
const SEGMENTS = [
  { t: 'おばあさん' },
  { t: 'は' },
  { t: '箱', r: 'はこ' },
  { t: 'を' },
  { t: '開けました', r: 'あけました' },
  { t: '。' },
  { t: '中', r: 'なか' },
  { t: 'に、' },
  { t: '小さい', r: 'ちいさい' },
  { t: 'きつね' },
  { t: 'の' },
  { t: 'お守り', r: 'おまもり' },
  { t: 'が' },
  { t: 'あります' },
  { t: '。' },
]
const ANSWER_SEG = 11

export default function MysteryDemo({ onTry }) {
  const t = useT()
  const [found, setFound] = useState(false)
  const mystery = { q: t('demo.mystery.q'), a: t('demo.mystery.a'), seg: ANSWER_SEG }
  const range = sentenceRange(SEGMENTS, ANSWER_SEG)

  const read = () => {
    onTry?.()
    setFound(true)
  }

  return (
    <div className="demo demo--mystery" lang={getLanguage()}>
      <MysteryBand mystery={mystery} found={found} />
      <div className="demo-paper">
        <Kana
          segments={SEGMENTS}
          marked={found ? rangeSet(range) : undefined}
          after={found ? { [range[1]]: <MysteryNote mystery={mystery} /> } : undefined}
          className="demo-paper__kana"
        />
      </div>
      {found ? (
        <Button variant="paper" size="sm" className="demo__again" onClick={() => setFound(false)}>
          {t('demo.again')}
        </Button>
      ) : (
        <Button variant="primary" size="sm" className="demo__again" onClick={read}>
          {t('demo.mystery.read')}
        </Button>
      )}
    </div>
  )
}
