import { useEffect, useRef, useState } from 'react'
import { useT } from '../i18n/index.js'
import { wordUrl } from '../lib/audio.js'
import Button from './Button.jsx'
import SpeakerButton from './SpeakerButton.jsx'
import './WordFlip.css'

// Flip through words with no rating (la veillée, the morning wake-up): the word, a tap shows its reading
// and meaning, "Suivant" goes on. `audio`: the word's own recording on the back (off in the Labo demo).
export default function WordFlip({ words, onDone, doneLabel, audio = true, tone = 'night' }) {
  const t = useT()
  const [index, setIndex] = useState(0)
  const [open, setOpen] = useState(false)
  const card = useRef(null)
  const word = words[index]
  const last = index + 1 >= words.length

  useEffect(() => {
    card.current?.focus({ preventScroll: true })
  }, [index])

  if (!word) return null
  const next = () => {
    if (last) {
      onDone?.()
      return
    }
    setOpen(false)
    setIndex((i) => i + 1)
  }
  return (
    <div className={`word-flip word-flip--${tone}`}>
      <p className="word-flip__count" aria-live="polite">
        {t('flip.count', { n: index + 1, total: words.length })}
      </p>
      <div
        ref={card}
        className={`word-flip__card${open ? ' word-flip__card--open' : ''}`}
        role={open ? undefined : 'button'}
        tabIndex={open ? -1 : 0}
        aria-label={open ? undefined : t('flip.show', { word: word.jp })}
        onClick={() => setOpen(true)}
        onKeyDown={(event) => {
          if (!open && (event.key === 'Enter' || event.key === ' ')) {
            event.preventDefault()
            setOpen(true)
          }
        }}
      >
        {word.why === 'missed' && <span className="word-flip__tag">{t('flip.missed')}</span>}
        <p className="word-flip__jp" lang="ja">
          {word.jp}
        </p>
        {open ? (
          <div className="word-flip__back">
            <p className="word-flip__reading" lang="ja">
              {word.reading}
            </p>
            <p className="word-flip__meaning">{word.meaning_fr}</p>
            {word.example_jp && (
              <p className="word-flip__example">
                <span lang="ja">{word.example_jp}</span>
                {word.example_fr && <span className="word-flip__example-fr">{word.example_fr}</span>}
              </p>
            )}
            {audio && <SpeakerButton url={wordUrl(word.slug)} className="word-flip__speaker" />}
          </div>
        ) : (
          <p className="word-flip__hint">{t('flip.tap')}</p>
        )}
      </div>
      <Button variant={last ? 'primary' : 'paper'} block onClick={next}>
        {last ? doneLabel : t('flip.next')}
      </Button>
    </div>
  )
}
