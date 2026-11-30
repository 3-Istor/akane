import { Fragment } from 'react'
import { segmentsToText } from '../lib/segments.js'

// Plain text with "\n" turned into line breaks.
function Lines({ text }) {
  if (!text.includes('\n')) return text
  return text.split('\n').map((part, i) => (
    <Fragment key={i}>
      {i > 0 && <br />}
      {part}
    </Fragment>
  ))
}

function Surface({ segment }) {
  if (!segment.r) return <Lines text={segment.t} />
  return (
    <ruby>
      {segment.t}
      <rp>(</rp>
      <rt>{segment.r}</rt>
      <rp>)</rp>
    </ruby>
  )
}

// Renders story segments [{t, r?, g?}] with furigana; glossed segments become tappable when onWordTap is given.
// onWordTap(segment, event, index); activeIndex marks the word whose gloss is open, in the element with id popupId.
export default function Kana({
  segments = [],
  showFurigana = true,
  onWordTap,
  activeIndex = -1,
  popupId,
  className = '',
}) {
  const classes = ['kana', !showFurigana && 'kana--no-furigana', className].filter(Boolean).join(' ')
  return (
    <p className={classes} lang="ja">
      {segments.map((segment, i) =>
        segment.g && onWordTap ? (
          <button
            key={i}
            type="button"
            className={`kana__word${i === activeIndex ? ' kana__word--active' : ''}`}
            aria-label={`${segmentsToText([segment])}, ${segment.g}`}
            aria-expanded={popupId ? i === activeIndex : undefined}
            aria-controls={popupId && i === activeIndex ? popupId : undefined}
            onClick={(event) => onWordTap(segment, event, i)}
          >
            <Surface segment={segment} />
          </button>
        ) : (
          <Surface key={i} segment={segment} />
        ),
      )}
    </p>
  )
}
