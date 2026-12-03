import { useRef, useState } from 'react'
import { useT } from '../../i18n/index.js'
import { demoHint, demoVerdict } from '../../lib/labo.js'
import Button from '../Button.jsx'
import DemoCard from './DemoCard.jsx'
import DemoInput from './DemoInput.jsx'
import { ChoiceMark } from '../Choice.jsx'

const WORD = { jp: '来て', reading: 'きて' }

// The hint before the answer on a pretend card: a wrong first try names the slip (never the
// reading) and leaves a second try; then the back. Judged here, nothing is sent to the reviews.
export default function HintDemo({ onTry }) {
  const t = useT()
  const field = useRef(null)
  const [hint, setHint] = useState(null) // the code shown after the first try
  const [result, setResult] = useState(null) // {typed, verdict, second}

  const check = () => {
    const value = (field.current?.value() ?? '').trim()
    if (!value) {
      field.current?.focus()
      return
    }
    onTry?.()
    const verdict = demoVerdict(value, WORD.reading)
    if (verdict !== 'correct' && hint === null) {
      const code = demoHint(value, WORD.reading)
      if (code) {
        setHint(code)
        field.current?.clear()
        field.current?.focus()
        return
      }
    }
    setResult({ typed: value, verdict, second: hint !== null })
  }

  const again = () => {
    setHint(null)
    setResult(null)
  }

  const meaning = t('demo.hint.meaning')

  if (result) {
    const right = result.verdict === 'correct'
    return (
      <div className="demo demo--hint">
        <DemoCard word={WORD.jp} reading={WORD.reading} meaning={meaning} back>
          <div className="demo-card__verdict" role="status">
            <strong className={`demo-card__said demo-card__said--${result.verdict}`}>
              {result.verdict !== 'close' && <ChoiceMark state={right ? 'ok' : 'ko'} />}
              {right ? t(result.second ? 'demo.hint.rightSecond' : 'demo.hint.rightFirst') : t(`verdict.${result.verdict}`)}
            </strong>
            {!right && (
              <>
                <span className="demo-card__typed">
                  {t('card.youTyped')} <del lang="ja">{result.typed}</del>
                </span>
                <span>{t('demo.hint.answer', { reading: WORD.reading })}</span>
              </>
            )}
          </div>
        </DemoCard>
        <Button variant="paper" size="sm" className="demo__again" onClick={again}>
          {t('demo.again')}
        </Button>
      </div>
    )
  }

  return (
    <div className="demo demo--hint">
      <DemoCard word={WORD.jp}>
        {hint && (
          <p className="demo-card__hint" role="status">
            <strong>{t('demo.hint.title')}</strong> {t(`hint.${hint}`)}
          </p>
        )}
      </DemoCard>
      {!hint && <p className="demo__tip">{t('demo.hint.tip')}</p>}
      <DemoInput
        ref={field}
        id="demo-hint"
        label={hint ? t('demo.hint.second') : t('card.typeLabel')}
        onEnter={check}
      />
      <Button variant="primary" size="sm" className="demo__check" onClick={check}>
        {t('demo.check')}
      </Button>
    </div>
  )
}
