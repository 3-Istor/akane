import { useMemo, useState } from 'react'
import { useT } from '../../i18n/index.js'
import Kana from '../Kana.jsx'

// Furigana that fade, over six pretend weeks: one sentence, three words. 雨's reading is retained
// first, 傘's follows; a tap on a word without furigana shows them again.
const SEGMENTS = [
  { t: '雨', r: 'あめ', g: 'pluie', s: 'ame' },
  { t: 'の' },
  { t: '日', r: 'ひ', g: 'jour', s: 'hi' },
  { t: '、' },
  { t: '傘', r: 'かさ', g: 'parapluie', s: 'kasa' },
  { t: 'を' },
  { t: '持って', r: 'もって', g: 'tenir', s: 'motsu' },
  { t: '行きます', r: 'いきます', g: 'aller', s: 'iku' },
  { t: '。' },
]
const STEPS = [new Map(), new Map([[0, 'pale']]), new Map([[0, 'gone'], [4, 'pale']])]

export default function FadeDemo({ onTry }) {
  const t = useT()
  const [step, setStep] = useState(0)
  const [shown, setShown] = useState(-1)
  const revealed = useMemo(() => new Set(shown >= 0 ? [shown] : []), [shown])

  const pick = (i) => {
    onTry?.()
    setStep(i)
    setShown(-1)
  }

  const on = {
    onClick: (segment, event, index) => {
      onTry?.()
      setShown((current) => (current === index ? -1 : index))
    },
  }

  return (
    <div className="demo demo--fade">
      <div className="demo-steps" role="radiogroup" aria-label={t('demo.fade.steps')}>
        {[1, 2, 3].map((n, i) => (
          <button
            key={n}
            type="button"
            role="radio"
            aria-checked={step === i}
            className={`demo-steps__step${step === i ? ' demo-steps__step--on' : ''}`}
            onClick={() => pick(i)}
          >
            {t(`demo.fade.step${n}`)}
          </button>
        ))}
      </div>
      <div className="demo-paper">
        <Kana segments={SEGMENTS} fade={STEPS[step]} revealed={revealed} on={on} className="demo-paper__kana" />
      </div>
      <p className="demo__tip" aria-live="polite">
        {t(`demo.fade.text${step + 1}`)}
      </p>
    </div>
  )
}
