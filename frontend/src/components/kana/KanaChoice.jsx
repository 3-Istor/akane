import { useEffect, useRef, useState } from 'react'
import Button from '../Button.jsx'
import { ChoiceMark, ChoiceVerdict, choiceClass, choiceState } from '../Choice.jsx'
import { sfxVerdict } from '../../lib/sfx.js'

// One kana (or a rule's example word) and four sounds in rōmaji, with the look of every multiple-choice exercise
// (lib/choice.js). `judge(choice)` -> {ok, answer} (from the server on the path, on the device in the kana check);
// `extra` a last option ("Je ne sais pas") counted wrong. `onDone(ok)` once the learner moves on.
export default function KanaChoice({ prompt, options, question, judge, onDone, nextLabel, extra = null, children }) {
  const [result, setResult] = useState(null) // {choice, ok, answer}
  const [busy, setBusy] = useState(false)
  const next = useRef(null)
  useEffect(() => {
    setResult(null)
    setBusy(false)
  }, [prompt, options])
  useEffect(() => {
    if (result) next.current?.focus({ preventScroll: true })
  }, [result])

  const answer = async (choice) => {
    if (busy || result) return
    setBusy(true)
    try {
      const out = await judge(choice)
      sfxVerdict(out.ok)
      setResult({ choice, ok: out.ok, answer: out.answer })
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="kana-choice">
      <div className="card kana-choice__card">
        <p className="kana-choice__q">{question}</p>
        <p className="kana-choice__prompt" lang="ja">
          {prompt}
        </p>
        {children}
      </div>
      <div className="kana-choice__options">
        {options.map((o) => {
          const state = choiceState({ answered: Boolean(result), chosen: result?.choice === o, right: o === result?.answer })
          return (
            <Button
              key={o}
              variant="paper"
              className={choiceClass(state)}
              disabled={busy}
              aria-disabled={result ? 'true' : undefined}
              onClick={() => answer(o)}
            >
              <span className="kana-choice__option">{o}</span>
              <ChoiceMark state={state} />
            </Button>
          )
        })}
      </div>
      {extra && !result && (
        <button type="button" className="link-action kana-choice__extra" onClick={() => answer(null)} disabled={busy}>
          {extra}
        </button>
      )}
      <ChoiceVerdict right={result ? result.ok : null} answer={result?.answer} onIndigo />
      {result && (
        <Button ref={next} variant="primary" block onClick={() => onDone(result.ok)}>
          {nextLabel}
        </Button>
      )}
    </div>
  )
}
