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
// fade: 'pale' | 'gone' for a word the learner reads well (furigana fade, see lib/lire.js).
function Surface({ segment, reveal, fade }) {
  if (!segment.r) return <Lines text={segment.t} />
  const classes = [reveal && 'kana__reveal', fade && `kana__fade--${fade}`].filter(Boolean).join(' ')
  return (
    <ruby className={classes || undefined}>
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
// With `speaking` (a Set, given while a story is listened to), every segment carries data-seg={index}
// and those in the set get the class kana__speaking. `tagAll` gives every segment its data-seg too.
// Lire mieux: `fade` (Map index -> 'pale' | 'gone') fades furigana, `marked` (Set) lights segments up
// (class kana__marked), `hunt` (Set) marks the words guessed before reading, and `after` ({index: node})
// puts a node right after a segment.
export default function Kana({
  segments = [],
  showFurigana = true,
  revealed,
  on,
  activeIndex = -1,
  popupId,
  className = '',
  speaking,
  tagAll = false,
  fade,
  marked,
  hunt,
  after,
}) {
  const classes = ['kana', !showFurigana && 'kana--no-furigana', className].filter(Boolean).join(' ')
  const bind = (name, segment, i) => (on?.[name] ? (event) => on[name](segment, event, i) : undefined)
  const tagged = Boolean(speaking) || tagAll
  const render = (segment, i) => {
    const reveal = Boolean(revealed?.has(i))
    const spoken = Boolean(speaking?.has(i))
    const lit = Boolean(marked?.has(i))
    const faded = fade?.get(i)
    if (!on || !isInteractive(segment)) {
      if (!tagged && !lit) return <Surface key={i} segment={segment} reveal={reveal} fade={faded} />
      const spanClasses = [spoken && 'kana__speaking', lit && 'kana__marked'].filter(Boolean).join(' ')
      return (
        <span key={i} data-seg={tagged ? i : undefined} className={spanClasses || undefined}>
          <Surface segment={segment} reveal={reveal} fade={faded} />
        </span>
      )
    }
    const wordClasses = [
      'kana__word',
      !segment.g && 'kana__word--plain',
      i === activeIndex && 'kana__word--active',
      spoken && 'kana__speaking',
      lit && 'kana__marked',
      hunt?.has(i) && 'kana__word--hunt',
    ]
      .filter(Boolean)
      .join(' ')
    return (
      <button
        key={i}
        type="button"
        className={wordClasses}
        data-seg={tagged ? i : undefined}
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
        <Surface segment={segment} reveal={reveal} fade={faded} />
      </button>
    )
  }
  return (
    <p className={classes} lang="ja">
      {segments.map((segment, i) =>
        after?.[i] ? (
          <Fragment key={i}>
            {render(segment, i)}
            {after[i]}
          </Fragment>
        ) : (
          render(segment, i)
        ),
      )}
    </p>
  )
}
