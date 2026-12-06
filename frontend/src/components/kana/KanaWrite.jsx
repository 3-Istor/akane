import { useRef, useState } from 'react'
import Button from '../Button.jsx'
import { ChoiceVerdict } from '../Choice.jsx'
import WritingCredits from '../writing/Credits.jsx'
import WritingPad, { useRecognizer } from '../writing/WritingPad.jsx'
import '../writing/Writing.css'
import { useT } from '../../i18n/index.js'
import { answerKana } from '../../lib/kanaApi.js'
import { readInput } from '../../lib/writing.js'
import { sfxVerdict } from '../../lib/sfx.js'
import KanaSound from './KanaSound.jsx'

// One kana written by hand from its sound (production): the square of Écrire, read on the device by KanjiCanvas;
// "Me montrer" draws the kana's shadow (then the card is rated Hard at best, on the server). "Je ne peux pas écrire
// ici" moves on without a rating.
export default function KanaWrite({ q, onDone }) {
  const t = useT()
  const { rec, failed, retry } = useRecognizer()
  const pad = useRef(null)
  const [shadow, setShadow] = useState(false)
  const [result, setResult] = useState(null)
  const [busy, setBusy] = useState(false)

  const check = async () => {
    if (busy || result) return
    const out = pad.current?.check?.()?.results ?? []
    const ok = out.some((r) => r?.status === 'ok')
    setBusy(true)
    try {
      const res = await answerKana({ char: q.char, mode: 'write', ok, shadow })
      sfxVerdict(res.ok)
      setResult(res)
    } catch {
      setResult({ ok, answer: q.char })
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="kana-write" aria-labelledby="kana-write-title">
      <h2 id="kana-write-title" className="kana-write__title">
        {t('kana.writeTitle', { r: q.r })} <KanaSound id={q.audio} k={q.r} />
      </h2>
      <p className="muted">{t('kana.writeHint')}</p>
      {failed && (
        <Button variant="paper" size="sm" onClick={retry}>
          {t('common.retry')}
        </Button>
      )}
      {!rec && !failed && <p className="muted">{t('kana.writeLoading')}</p>}
      {rec && (
        <WritingPad ref={pad} tokens={[{ t: q.char }]} forms={['kanji']} rec={rec} shadow={shadow} revealed={Boolean(result)} input={readInput()} big />
      )}
      {!result && (
        <div className="kana-write__actions">
          <Button variant="primary" onClick={check} disabled={!rec || busy}>
            {t('kana.check')}
          </Button>
          <button type="button" className="link-action" aria-pressed={shadow} onClick={() => setShadow(true)} disabled={shadow}>
            {t('kana.showShadow')}
          </button>
        </div>
      )}
      <ChoiceVerdict right={result ? result.ok : null} answer={q.char} onIndigo />
      {result ? (
        <Button variant="primary" block onClick={() => onDone(result.ok)}>
          {t('kana.continue')}
        </Button>
      ) : (
        <button type="button" className="link-action kana-write__skip" onClick={() => onDone(null)}>
          {t('kana.writeSkip')}
        </button>
      )}
      <WritingCredits />
    </section>
  )
}
