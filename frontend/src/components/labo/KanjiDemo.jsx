import { useState } from 'react'
import { useT } from '../../i18n/index.js'
import KanjiView from '../kanji/LazyKanjiView.jsx'

const DEMO = ['晴', '時', '海']

// The kanji page on three kanji (components, sound family, stroke order, tracing), without the words.
// Nothing is recorded but the tracing measure; the reviews are never touched.
export default function KanjiDemo({ onTry }) {
  const t = useT()
  const [char, setChar] = useState(DEMO[0])
  return (
    <div className="demo demo--kanji" onClickCapture={() => onTry?.()} onPointerDownCapture={() => onTry?.()}>
      <div className="demo-kanji__pick" role="group" aria-label={t('demo.kanji.pick')}>
        {DEMO.map((c) => (
          <button key={c} type="button" lang="ja" className="kanji-buttons__btn" aria-pressed={c === char} onClick={() => setChar(c)}>
            {c}
          </button>
        ))}
      </div>
      <p className="demo__tip">{t('demo.kanji.tip')}</p>
      <div className="demo-kanji__paper">
        <KanjiView key={char} char={char} onOpen={setChar} compact />
      </div>
    </div>
  )
}
