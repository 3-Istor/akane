import { useState } from 'react'
import { useT } from '../../i18n/index.js'
import WritingCredits from '../writing/Credits.jsx'
import WritingPad, { useRecognizer } from '../writing/WritingPad.jsx'
import '../writing/Writing.css'

const DEMO = ['日', 'あ', '本', 'ケ']

function Pad({ char }) {
  const { rec, failed, retry } = useRecognizer()
  const t = useT()
  if (failed) {
    return (
      <button type="button" className="kanji-ctl" onClick={retry}>
        {t('common.retry')}
      </button>
    )
  }
  if (!rec) return <p className="kanji-note">{t('writing.loading')}</p>
  return <WritingPad key={char} tokens={[{ t: char }]} forms={['kanji']} rec={rec} />
}

// One square of "Écrire pour de vrai": the recogniser (and its patterns) load only once the demo is opened,
// not with the Labo. Nothing is sent but the lab_try measure.
export default function WritingDemo({ onTry }) {
  const t = useT()
  const [open, setOpen] = useState(false)
  const [char, setChar] = useState(DEMO[0])
  return (
    <div className="demo demo--writing" onPointerDownCapture={() => onTry?.()}>
      <div className="demo-kanji__pick" role="group" aria-label={t('demo.writing.pick')}>
        {DEMO.map((c) => (
          <button key={c} type="button" lang="ja" className="kanji-buttons__btn" aria-pressed={c === char} onClick={() => setChar(c)}>
            {c}
          </button>
        ))}
      </div>
      <p className="demo__tip">{t('demo.writing.tip', { char })}</p>
      {open ? (
        <Pad char={char} />
      ) : (
        <button
          type="button"
          className="kanji-ctl"
          onClick={() => {
            onTry?.()
            setOpen(true)
          }}
        >
          {t('demo.writing.open')}
        </button>
      )}
      <WritingCredits />
    </div>
  )
}
