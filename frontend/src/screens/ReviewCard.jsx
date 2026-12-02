import { forwardRef, useEffect } from 'react'
import { bind, unbind } from 'wanakana'
import SpeakerButton from '../components/SpeakerButton.jsx'
import { exampleUrl, wordUrl } from '../lib/audio.js'
import { splitExample } from '../lib/example.js'
import { VERDICTS } from '../lib/review.js'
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
      <div className="review-card__example-row">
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
        <SpeakerButton url={exampleUrl(item.slug)} label="Écouter l'exemple" size="sm" />
      </div>
      {item.example_fr && <p className="review-card__example-fr">{item.example_fr}</p>}
    </div>
  )
}

// The reading, big on the back of a reading card.
function readingSize(reading) {
  const len = [...(reading ?? '')].length || 1
  return `${Math.max(30, Math.min(56, Math.floor(220 / len)))}px`
}

// Only words written with kanji have a reading worth peeking at.
export function canPeek(item) {
  return Boolean(item?.reading && item.reading !== item.jp)
}

// The typed reading: romaji turns into hiragana as it is typed (WanaKana). Uncontrolled, as WanaKana
// writes into the field itself; Enter hands the value to onSubmit.
const ReadingInput = forwardRef(function ReadingInput({ id, onSubmit }, ref) {
  useEffect(() => {
    const input = ref.current
    if (!input) return undefined
    bind(input, { IMEMode: 'toHiragana' })
    input.focus({ preventScroll: true })
    return () => unbind(input)
  }, [ref])
  const onKeyDown = (event) => {
    if (event.key !== 'Enter' || event.nativeEvent.isComposing) return
    event.preventDefault()
    event.stopPropagation()
    const value = event.currentTarget.value.trim()
    if (value) onSubmit(value)
  }
  return (
    <div className="review-card__type">
      <label htmlFor={id} className="review-card__type-label">
        Ta lecture en kana (tape en romaji)
      </label>
      <input
        ref={ref}
        id={id}
        className="review-card__input"
        type="text"
        lang="ja"
        autoComplete="off"
        autoCapitalize="off"
        autoCorrect="off"
        spellCheck={false}
        enterKeyHint="done"
        maxLength={40}
        onKeyDown={onKeyDown}
      />
    </div>
  )
})

// Verdict of a typed reading, on the back of a reading card.
function Verdict({ answer }) {
  if (!answer?.verdict) return null
  const { verdict, typed } = answer
  return (
    <p className={`review-card__verdict review-card__verdict--${verdict}`} role="status">
      <strong>{VERDICTS[verdict]}</strong>
      {verdict === 'wrong' && (
        <>
          {' '}
          <span className="visually-hidden">tu as tapé </span>
          <del lang="ja" className="review-card__typed">
            {typed}
          </del>
        </>
      )}
      {verdict === 'close' && (
        <>
          {' '}
          <span className="review-card__typed-close">
            tu as tapé <span lang="ja">{typed}</span>
          </span>
        </>
      )}
    </p>
  )
}

// One review card, of kind "meaning" or "reading".
// Meaning, front: the word only, and a "Lecture" button that shows its reading without turning it.
// Reading, front: the word, "Comment ça se lit ?", and the typing field (shown at once on a computer,
// behind "Taper" on a phone). Back: reading, meaning, example, and the verdict when the answer was typed.
// The card is the reveal control until it is turned; keys are handled by the session screen. Buttons
// and the field sit next to the card, not inside it, so interactive elements never nest.
const ReviewCard = forwardRef(function ReviewCard(
  { card, revealed, onReveal, stamped, peek, onPeek, typing, onStartTyping, onTyped, inputRef, answer },
  ref,
) {
  const { item, is_new: isNew } = card
  const reading = card.kind === 'reading'
  const front = !revealed
  const label = reading
    ? isNew
      ? 'nouvelle lecture'
      : 'révision'
    : revealed
      ? [item.pos, isNew ? 'nouveau' : null].filter(Boolean).join(' · ')
      : isNew
        ? 'nouveau mot'
        : 'révision'
  const peekable = front && !reading && canPeek(item)
  const hint = reading && typing ? 'Entrée pour valider, ou touche la carte pour voir la réponse' : 'Touche la carte pour voir la réponse'
  return (
    <div className={`review-card-wrap${reading ? ' review-card-wrap--reading' : ''}`}>
      <div
        ref={ref}
        className={`card review-card${revealed ? ' review-card--revealed' : ''}`}
        role={front ? 'button' : undefined}
        tabIndex={front ? 0 : -1}
        aria-label={
          front
            ? reading
              ? `${item.jp}. Comment ça se lit ? Touche pour voir la réponse`
              : `${item.jp}${peek && peekable ? `, ${item.reading}` : ''}. Touche pour voir la réponse`
            : undefined
        }
        onClick={front ? onReveal : undefined}
      >
        {stamped && (
          <div className="review-card__stamp" lang="ja" aria-hidden="true">
            覚
          </div>
        )}
        <span className="review-card__label">
          {reading && <span className="review-card__chip">Lecture</span>}
          {label}
        </span>
        {peekable && (
          <p className={`review-card__peek${peek ? ' review-card__peek--shown' : ''}`} lang="ja" aria-hidden={!peek}>
            {item.reading}
          </p>
        )}
        <div
          className={`review-card__word${peekable ? ' review-card__word--peekable' : ''}${
            reading && revealed ? ' review-card__word--small' : ''
          }`}
          lang="ja"
          style={reading && revealed ? undefined : { fontSize: wordSize(item.jp) }}
        >
          {item.jp}
        </div>
        {front && reading && <p className="review-card__question">Comment ça se lit ?</p>}
        {front ? (
          <p className="review-card__hint">{hint}</p>
        ) : (
          <div className="review-card__back">
            {/* Audio only on the back: heard before the turn, the word would give the answer away. */}
            <div className="review-card__reading-row">
              <p
                className={`review-card__reading${reading ? ' review-card__reading--big' : ''}`}
                lang="ja"
                style={reading ? { fontSize: readingSize(item.reading) } : undefined}
              >
                {item.reading}
              </p>
              <SpeakerButton url={wordUrl(item.slug)} label="Écouter le mot" />
            </div>
            {reading && <Verdict answer={answer} />}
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
      {front && reading && typing && (
        <ReadingInput key={card.card_id} id={`reading-${card.card_id}`} ref={inputRef} onSubmit={onTyped} />
      )}
      {front && reading && !typing && (
        <div className="review-card__type-offer">
          <span className="review-card__type-note">Dans ta tête, ou tape ta réponse.</span>
          <button type="button" className="btn btn--paper btn--sm" onClick={onStartTyping}>
            <span>Taper</span>
          </button>
        </div>
      )}
    </div>
  )
})

export default ReviewCard
