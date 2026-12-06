import { useState } from 'react'
import { getLanguage, useT } from '../../i18n/index.js'
import { normalizeKana } from '../../lib/reading.js'
import Button from '../Button.jsx'
import Camp from '../Camp.jsx'

// A few words of the kit, to show how a logbook word links up. Judged here, nothing is sent.
const KIT = [
  { jp: '松明', reading: 'たいまつ', fr: 'torche', en: 'torch' },
  { jp: 'ゾンビ', reading: 'ぞんび', fr: 'zombie', en: 'zombie' },
  { jp: '作業台', reading: 'さぎょうだい', fr: 'établi', en: 'crafting table' },
  { jp: '丸石', reading: 'まるいし', fr: 'pierre taillée', en: 'cobblestone' },
  { jp: 'クモ', reading: 'くも', fr: 'araignée', en: 'spider' },
]

export function matchKit(text) {
  const value = String(text ?? '').trim()
  if (!value) return null
  const kana = normalizeKana(value)
  return KIT.find((w) => w.jp === value || w.reading === kana) ?? null
}

export default function SurvivalDemo({ onTry }) {
  const t = useT()
  const [text, setText] = useState('')
  const [lines, setLines] = useState([])
  const lang = getLanguage() === 'en' ? 'en' : 'fr'
  const add = (event) => {
    event.preventDefault()
    const value = text.trim()
    if (!value) return
    onTry?.()
    setLines((list) => [{ text: value, match: matchKit(value) }, ...list].slice(0, 3))
    setText('')
  }
  return (
    <div className="demo demo--survival">
      <Camp className="demo-survival__camp" />
      <p className="demo__text">{t('demo.survival.text')}</p>
      <form className="demo-survival__form" onSubmit={add}>
        <label className="demo-field">
          <span className="demo-field__label">{t('demo.survival.word')}</span>
          <input className="demo-field__input" lang="ja" value={text} maxLength={20} autoComplete="off" onChange={(e) => setText(e.target.value)} />
        </label>
        <Button type="submit" variant="primary" size="sm">
          {t('demo.survival.add')}
        </Button>
      </form>
      {lines.length > 0 && (
        <ul className="demo-survival__lines">
          {lines.map((l, i) => (
            <li key={i}>
              <span lang="ja" className="demo-survival__word">
                {l.text}
              </span>{' '}
              {l.match ? (
                <span>
                  <span lang="ja">{l.match.reading}</span> · {l.match[lang]}
                </span>
              ) : (
                <span>{t('lab.survivalNotInKit')}</span>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
