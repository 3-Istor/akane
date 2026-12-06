import { useEffect, useState } from 'react'
import Banner from '../Banner.jsx'
import Button from '../Button.jsx'
import Segments from '../Segments.jsx'
import KanaChoice from '../kana/KanaChoice.jsx'
import { useT } from '../../i18n/index.js'
import { errorMessage } from '../../lib/errors.js'
import { getKanaCheck, postKanaCheck } from '../../lib/kanaApi.js'
import { answerCheck, currentQuestion, startCheck } from '../../lib/kanaCheck.js'
import './texts.js'
import './Debut.css'

// The two-minute kana check of the placement (a learner who reads a few hiragana): a kana, four sounds, adaptive by
// rows (lib/kanaCheck.js). Judged on the device like the word placement; the kana read are saved at the end.
// `onDone(readCount)` once saved.
export default function KanaCheck({ onDone }) {
  const t = useT()
  const [state, setState] = useState(null)
  const [banner, setBanner] = useState('')
  const [saving, setSaving] = useState(false)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let ignore = false
    getKanaCheck()
      .then((data) => !ignore && setState(startCheck(data?.rows ?? [])))
      .catch((e) => !ignore && setBanner(errorMessage(e)))
    return () => {
      ignore = true
    }
  }, [attempt])

  useEffect(() => {
    if (!state?.done || saving) return
    setSaving(true)
    postKanaCheck(state.read)
      .then(() => onDone(state.read.length))
      .catch((e) => {
        setBanner(errorMessage(e))
        setSaving(false)
      })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [state?.done, attempt])

  const q = state ? currentQuestion(state) : null
  return (
    <section className="kana-check" aria-labelledby="kana-check-title">
      <h2 id="kana-check-title" className="onboarding__title">
        {t('debut.checkTitle')}
      </h2>
      <p className="muted">{t('debut.checkIntro')}</p>
      <Banner
        action={
          banner ? (
            <Button variant="paper" size="sm" onClick={() => { setBanner(''); setSaving(false); setAttempt((n) => n + 1) }}>
              {t('common.retry')}
            </Button>
          ) : null
        }
      >
        {banner}
      </Banner>
      {state && !state.done && q && (
        <>
          <Segments total={state.rows.length} done={state.row} label={t('debut.checkTitle')} />
          <KanaChoice
            key={`${state.row}:${state.asked.length}`}
            prompt={q.k}
            options={q.options}
            question={t('debut.checkQuestion')}
            extra={t('debut.checkDontKnow')}
            nextLabel={t('debut.next')}
            judge={(choice) => Promise.resolve({ ok: choice === q.r, answer: q.r })}
            onDone={(ok) => setState((s) => answerCheck(s, ok))}
          />
        </>
      )}
      {state?.done && <p className="muted" role="status">{t('debut.checkSaving')}</p>}
    </section>
  )
}
