import { forwardRef } from 'react'
import { splitExample } from '../lib/example.js'
import './ReviewCard.css'

// Big word sizes down with its length so it never overflows a 375px card.
function wordSize(jp) {
  const len = [...(jp ?? '')].length || 1
  return `${Math.max(36, Math.min(80, Math.floor(250 / len)))}px`
}

function Example({ item }) {
  const parts = splitExample(item.example_jp, item.jp)
  if (parts.length === 0) return null
  return (
    <div className="review-card__example">
      <p lang="ja" className="review-card__example-jp">
        {parts.map((part, i) =>
          part.hit ? (
            <span key={i} className="review-card__hit">
              {part.text}
            </span>
          ) : (
            part.text
          ),
        )}
      </p>
      {item.example_fr && <p className="review-card__example-fr">{item.example_fr}</p>}
    </div>
  )
}

// Only words written with kanji have a reading worth peeking at.
export function canPeek(item) {
  return Boolean(item?.reading && item.reading !== item.jp)
}

// One review card. Front: the word only, and a "Lecture" button that shows its reading without turning it.
// Back: reading, meaning, example. The card is the reveal control until it is turned; keys are handled by
// the session screen. The Lecture button sits next to the card, not inside it, so buttons never nest.
const ReviewCard = forwardRef(function ReviewCard({ card, revealed, onReveal, stamped, peek, onPeek }, ref) {
  const { item, is_new: isNew } = card
  const label = [item.pos, isNew ? 'nouveau' : null].filter(Boolean).join(' · ')
  const front = !revealed
  const peekable = front && canPeek(item)
  return (
    <div className="review-card-wrap">
      <div
        ref={ref}
        className={`card review-card${revealed ? ' review-card--revealed' : ''}`}
        role={front ? 'button' : undefined}
        tabIndex={front ? 0 : -1}
        aria-label={front ? `${item.jp}${peek && peekable ? `, ${item.reading}` : ''}. Touche pour voir la réponse` : undefined}
        onClick={front ? onReveal : undefined}
      >
        {stamped && (
          <div className="review-card__stamp" lang="ja" aria-hidden="true">
            覚
          </div>
        )}
        <span className="review-card__label">{revealed ? label : isNew ? 'nouveau mot' : 'révision'}</span>
        {peekable && (
          <p className={`review-card__peek${peek ? ' review-card__peek--shown' : ''}`} lang="ja" aria-hidden={!peek}>
            {item.reading}
          </p>
        )}
        <div
          className={`review-card__word${peekable ? ' review-card__word--peekable' : ''}`}
          lang="ja"
          style={{ fontSize: wordSize(item.jp) }}
        >
          {item.jp}
        </div>
        {front ? (
          <p className="review-card__hint">Touche la carte pour voir la réponse</p>
        ) : (
          <div className="review-card__back">
            <p className="review-card__reading" lang="ja">
              {item.reading}
            </p>
            <hr className="review-card__rule" />
            <p className="review-card__meaning">{item.meaning_fr}</p>
            <Example item={item} />
          </div>
        )}
      </div>
      {peekable && (
        <button
          type="button"
          className="review-card__peek-btn"
          aria-pressed={Boolean(peek)}
          aria-keyshortcuts="L"
          onClick={onPeek}
        >
          Lecture
        </button>
      )}
    </div>
  )
})

export default ReviewCard
