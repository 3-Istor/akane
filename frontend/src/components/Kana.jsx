import { Fragment } from 'react'
import { isInteractive } from '../lib/reader.js'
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

// The ruby is always there, so showing one word's furigana never moves the text: only its visibility changes.
function Surface({ segment, reveal }) {
  if (!segment.r) return <Lines text={segment.t} />
  return (
    <ruby className={reveal ? 'kana__reveal' : undefined}>
      {segment.t}
      <rp>(</rp>
      <rt>{segment.r}</rt>
      <rp>)</rp>
    </ruby>
  )
}

function wordLabel(segment) {
  const text = segmentsToText([segment])
  return segment.g ? `${text}, ${segment.g}` : text
}

// Renders story segments [{t, r?, g?, s?}] with furigana (all of them when showFurigana, otherwise only
// the indexes in `revealed`). With `on` (handlers called as handler(segment, event, index)), segments with a
// reading or a gloss become buttons: onClick, onPointerDown, onPointerEnter, onPointerLeave, onFocus, onBlur.
// activeIndex marks the word whose gloss is open, in the element with id popupId.
export default function Kana({
  segments = [],
  showFurigana = true,
  revealed,
  on,
  activeIndex = -1,
  popupId,
  className = '',
}) {
  const classes = ['kana', !showFurigana && 'kana--no-furigana', className].filter(Boolean).join(' ')
  const bind = (name, segment, i) => (on?.[name] ? (event) => on[name](segment, event, i) : undefined)
  return (
    <p className={classes} lang="ja">
      {segments.map((segment, i) => {
        const reveal = Boolean(revealed?.has(i))
        if (!on || !isInteractive(segment)) return <Surface key={i} segment={segment} reveal={reveal} />
        const wordClasses = [
          'kana__word',
          !segment.g && 'kana__word--plain',
          i === activeIndex && 'kana__word--active',
        ]
          .filter(Boolean)
          .join(' ')
        return (
          <button
            key={i}
            type="button"
            className={wordClasses}
            aria-label={wordLabel(segment)}
            aria-expanded={popupId && segment.g ? i === activeIndex : undefined}
            aria-controls={popupId && i === activeIndex ? popupId : undefined}
            onClick={bind('onClick', segment, i)}
            onPointerDown={bind('onPointerDown', segment, i)}
            onPointerEnter={bind('onPointerEnter', segment, i)}
            onPointerLeave={bind('onPointerLeave', segment, i)}
            onFocus={bind('onFocus', segment, i)}
            onBlur={bind('onBlur', segment, i)}
          >
            <Surface segment={segment} reveal={reveal} />
          </button>
        )
      })}
    </p>
  )
}
