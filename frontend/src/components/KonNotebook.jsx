import { useRef, useState } from 'react'
import { useT } from '../i18n/index.js'
import { konLineKey, resultKey } from '../lib/kon.js'
import { wordUrl } from '../lib/audio.js'
import { normalizeKana } from '../lib/reading.js'
import Art from './Art.jsx'
import Button from './Button.jsx'
import { ChoiceMark, ChoiceVerdict, choiceClass, choiceState } from './Choice.jsx'
import { sfx, sfxVerdict } from '../lib/sfx.js'
import SpeakerButton from './SpeakerButton.jsx'
import DemoInput from './labo/DemoInput.jsx'
import './labo/Demos.css'
import './KonNotebook.css'

// Kon apprend aussi: Kon shows a word of his notebook with one of the learner's own past readings,
// and the learner corrects him by a tap on the right reading or by typing it. `judge(typed, via)` resolves to
// {verdict, reading}: the server in the session, a local judge in the Labo demo. No card is rated.
export default function KonNotebook({ mistake, judge, onDone, doneLabel, audio = true }) {
  const t = useT()
  const [typing, setTyping] = useState(false)
  const [busy, setBusy] = useState(false)
  const [result, setResult] = useState(null) // {verdict, reading, typed}
  const [failed, setFailed] = useState(false)
  const field = useRef(null)
  const { word, kon_reading: konReading, choices, confused_with: other } = mistake

  const answer = async (typed, via) => {
    if (busy || result || !typed) return
    setBusy(true)
    setFailed(false)
    sfx('tap')
    try {
      const out = await judge(normalizeKana(typed) || typed, via)
      setResult({ ...out, typed, via })
      sfxVerdict(out?.verdict === 'correct')
    } catch {
      setFailed(true)
    } finally {
      setBusy(false)
    }
  }

  const right = result?.verdict === 'correct'
  return (
    <section className="kon-notebook" aria-labelledby="kon-notebook-title">
      <div className="kon-notebook__head">
        <Art name={result ? (right ? 'kon-correct' : 'kon-again') : 'kon-a'} className="kon-notebook__kon" once decorative />
        <div className="kon-notebook__bubble">
          <h2 id="kon-notebook-title" className="kon-notebook__kicker">
            {t('kon.kicker')}
          </h2>
          <p className="kon-notebook__line" aria-live="polite">
            {result
              ? t(resultKey(result.verdict), { word: word.jp, reading: result.reading })
              : t(konLineKey(mistake.kind), { other: other?.jp ?? '' })}
          </p>
        </div>
      </div>

      <div className="kon-notebook__page">
        <p className="kon-notebook__jp" lang="ja">
          {word.jp}
        </p>
        <p className="kon-notebook__meaning">{word.meaning_fr}</p>
        <p className="kon-notebook__wrote">
          {t('kon.wrote')}{' '}
          <span lang="ja" className={`kon-notebook__kon-reading${result ? ' kon-notebook__kon-reading--struck' : ''}`}>
            {konReading}
          </span>
        </p>
        {result && (
          <p className="kon-notebook__right">
            {t('kon.rightIs')}{' '}
            <strong lang="ja" className="kon-notebook__right-reading">
              {result.reading}
            </strong>
            {audio && <SpeakerButton url={wordUrl(word.slug)} size="sm" />}
          </p>
        )}
      </div>

      {!result && (
        <>
          <p className="kon-notebook__ask" id="kon-ask">
            {t('kon.ask')}
          </p>
          {typing ? (
            <div className="kon-notebook__type">
              <DemoInput ref={field} id="kon-field" label={t('kon.typeLabel')} autoFocus onEnter={(v) => answer(v, 'typed')} />
              <Button variant="primary" block disabled={busy} onClick={() => answer(field.current?.value()?.trim(), 'typed')}>
                {t('kon.check')}
              </Button>
            </div>
          ) : (
            <div className="kon-notebook__choices" role="group" aria-labelledby="kon-ask">
              {choices.map((c) => (
                <Button key={c} variant="paper" block disabled={busy} onClick={() => answer(c, 'choice')}>
                  <span lang="ja" className="kon-notebook__choice">
                    {c}
                  </span>
                </Button>
              ))}
            </div>
          )}
          {failed && (
            <p className="kon-notebook__failed" role="status">
              {t('kon.failed')}
            </p>
          )}
          <div className="kon-notebook__links">
            <button type="button" className="link-action" onClick={() => setTyping((v) => !v)}>
              {t(typing ? 'kon.chooseInstead' : 'kon.typeInstead')}
            </button>
            <button type="button" className="link-action" onClick={() => onDone?.()}>
              {t('kon.later')}
            </button>
          </div>
        </>
      )}

      {result && result.via === 'choice' && (
        <div className="kon-notebook__choices" role="group" aria-labelledby="kon-notebook-title">
          {choices.map((c) => {
            const state = choiceState({ answered: true, chosen: c === result.typed, right: c === result.reading })
            return (
              <Button key={c} variant="paper" block className={choiceClass(state)} aria-disabled="true">
                <span lang="ja" className="kon-notebook__choice">
                  {c}
                </span>
                <ChoiceMark state={state} />
              </Button>
            )
          })}
        </div>
      )}

      {/* Kon's own line above already speaks the verdict aloud: this one only shows it. */}
      <ChoiceVerdict right={result ? right : null} answer={result?.reading} live={false} className="kon-notebook__verdict" />

      {result && (
        <Button variant="primary" block onClick={() => onDone?.()}>
          {doneLabel}
        </Button>
      )}
    </section>
  )
}
