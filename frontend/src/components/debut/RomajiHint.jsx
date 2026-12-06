import { useState } from 'react'
import { useT } from '../../i18n/index.js'
import { useKanaKnown } from '../../lib/kanaApi.js'
import { fade, needsCrutch } from '../../lib/romaji.js'
import './texts.js'
import './Debut.css'

// The rōmaji crutch (débutants): for a learner on le chemin des kana only, a small "Rōmaji" toggle that shows a word
// under it with the kana they do not read yet in rōmaji, the others as kana, so it fades kana by kana. Nothing at all
// for a learner who reads kana, nor once every kana of the word is read. `particle`: the text is a particle.
export default function RomajiHint({ text, particle = false, className = '' }) {
  const t = useT()
  const known = useKanaKnown()
  const [open, setOpen] = useState(false)
  if (!known?.path || !text || !needsCrutch(text, known.read)) return null
  const parts = fade(text, known.read, { particle })
  return (
    <span className={`romaji-hint ${className}`}>
      <button
        type="button"
        className="romaji-hint__btn"
        aria-pressed={open}
        aria-label={t('debut.romajiLabel')}
        onClick={(e) => {
          e.stopPropagation()
          setOpen((o) => !o)
        }}
      >
        {t('debut.romaji')}
      </button>
      {open && (
        <span className="romaji-hint__line">
          {parts.map((p, i) => (
            <span key={i} lang={p.romaji ? 'ja-Latn' : 'ja'} className={p.romaji ? 'romaji-hint__latn' : 'romaji-hint__kana'}>
              {p.text}
            </span>
          ))}
        </span>
      )}
    </span>
  )
}
