import { useRef, useState } from 'react'
import { useT } from '../../i18n/index.js'
import { demoVerdict } from '../../lib/labo.js'
import MidDot from '../MidDot.jsx'
import Button from '../Button.jsx'
import DemoCard from './DemoCard.jsx'
import DemoInput from './DemoInput.jsx'
import { ChoiceMark } from '../Choice.jsx'

const WORD = { jp: '今日', reading: 'きょう' }

// The golden error on a pretend card: say "sure" or "guessing", then answer. A wrong answer given
// while sure turns the back gold. Judged here, nothing is sent to the reviews.
export default function GoldenDemo({ onTry }) {
  const t = useT()
  const field = useRef(null)
  const [typed, setTyped] = useState('')
  const [result, setResult] = useState(null) // {typed, confident, verdict}

  const answer = (confident) => {
    const value = (field.current?.value() ?? typed).trim()
    if (!value) {
      field.current?.focus()
      return
    }
    onTry?.()
    setResult({ typed: value, confident, verdict: demoVerdict(value, WORD.reading) })
  }

  const again = () => {
    setResult(null)
    setTyped('')
  }

  const golden = result?.confident && result.verdict === 'wrong'
  const meaning = t('demo.golden.meaning')

  if (result) {
    return (
      <div className="demo demo--golden">
        <DemoCard word={WORD.jp} reading={WORD.reading} meaning={meaning} back tone={golden ? 'golden' : null}>
          <div className="demo-card__verdict" role="status">
            {golden ? (
              <>
                <strong className="demo-card__golden-title">
                  <span lang="ja" aria-hidden="true">
                    金
                  </span>{' '}
                  {t('demo.golden.title')}
                </strong>
                <span><MidDot text={t('demo.golden.text')} /></span>
              </>
            ) : (
              <strong className={`demo-card__said demo-card__said--${result.verdict}`}>
                {result.verdict !== 'close' && <ChoiceMark state={result.verdict === 'correct' ? 'ok' : 'ko'} />}
                {t(result.verdict === 'correct' ? 'demo.golden.right' : `verdict.${result.verdict}`)}
              </strong>
            )}
            {result.verdict === 'wrong' && !golden && <span>{t('demo.golden.wrong')}</span>}
            {result.verdict !== 'correct' && (
              <span className="demo-card__typed">
                {t('card.youTyped')}{' '}
                <del lang="ja">{result.typed}</del>
              </span>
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
    <div className="demo demo--golden">
      <DemoCard word={WORD.jp} />
      <p className="demo__tip"><MidDot text={t('demo.golden.tip')} /></p>
      {/* Enter is "guessing", as on the real cards: being sure is a choice, never a default. */}
      <DemoInput ref={field} id="demo-golden" label={t('card.typeLabel')} onValue={setTyped} onEnter={() => answer(false)} />
      <div className="demo__choice" role="group" aria-label={t('demo.golden.choose')}>
        <Button variant="primary" size="sm" className="demo__lantern" onClick={() => answer(true)}>
          <MidDot text={t('demo.golden.sure')} />
        </Button>
        <Button variant="paper" size="sm" className="demo__lantern" onClick={() => answer(false)}>
          {t('demo.golden.guess')}
        </Button>
      </div>
    </div>
  )
}
