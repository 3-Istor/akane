import { useState } from 'react'
import { toKatakana, toRomaji } from 'wanakana'
import { useT } from '../../i18n/index.js'
import { normalizeKana } from '../../lib/reading.js'
import DemoInput from './DemoInput.jsx'

// The field of the reading cards, on its own: type romaji, watch the kana appear.
export default function KanaDemo({ onTry }) {
  const t = useT()
  const [value, setValue] = useState('')
  const kana = normalizeKana(value)
  const onValue = (text) => {
    if (text) onTry?.()
    setValue(text)
  }
  return (
    <div className="demo demo--kana">
      <DemoInput id="demo-kana" label={t('demo.kana.label')} onValue={onValue} />
      <p className="demo__tip">{t('demo.kana.tip')}</p>
      <dl className="demo-kana__out" aria-live="polite">
        {kana ? (
          <>
            <div className="demo-kana__row">
              <dt>{t('demo.kana.hiragana')}</dt>
              <dd lang="ja" className="demo-kana__big">
                {kana}
              </dd>
            </div>
            <div className="demo-kana__row">
              <dt>{t('demo.kana.katakana')}</dt>
              <dd lang="ja">{toKatakana(kana)}</dd>
            </div>
            <div className="demo-kana__row">
              <dt>{t('demo.kana.romaji')}</dt>
              <dd>{toRomaji(kana)}</dd>
            </div>
          </>
        ) : (
          <div className="demo-kana__row">
            <dd className="demo-kana__empty">{t('demo.kana.empty')}</dd>
          </div>
        )}
      </dl>
    </div>
  )
}
