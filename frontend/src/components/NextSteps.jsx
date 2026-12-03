import { useEffect, useRef, useState } from 'react'
import { useT } from '../i18n/index.js'
import { SUGGESTION_FEATURE, shownSuggestions, suggestionWords } from '../lib/suggestions.js'
import { sfx } from '../lib/sfx.js'
import { track } from '../lib/track.js'
import './NextSteps.css'

// Et maintenant ?: a small wooden ema board with up to three paper tags, shown on Home once the day's session is
// done. Each tag: one sentence, one button to the screen, and "Pas aujourd'hui" (stored by the server: the
// suggestion stays away today and tomorrow). Never a badge, a count or a reward: it is only an offer.
export function NextTag({ item, onGo, onDismiss }) {
  const t = useT()
  const words = suggestionWords(item)
  if (!words) return null
  const textId = `next-${item.id}-text`
  const tonight = item.id === 'vigil' // the evening vigil: "Pas ce soir", as on its own card
  const label = words.name ? t('next.discoverName', { name: t(words.name) }) : t(words.kind)
  return (
    <li className={`ema-tag ema-tag--${item.kind}`}>
      <span className="ema-tag__string" aria-hidden="true" />
      <p className="ema-tag__kind">{label}</p>
      <p className="ema-tag__text" id={textId}>
        {t(words.text, words.vars)}
      </p>
      <div className="ema-tag__actions">
        <a href={item.href} className="btn btn--paper btn--sm ema-tag__go" aria-describedby={textId} onClick={() => onGo(item)}>
          <span>{t(words.button)}</span>
        </a>
        <button
          type="button"
          className="link-action ema-tag__later"
          aria-label={t(tonight ? 'next.notTonightLabel' : 'next.notTodayLabel', { what: t(words.button) })}
          onClick={() => onDismiss(item)}
        >
          {t(tonight ? 'next.notTonight' : 'next.notToday')}
        </button>
      </div>
    </li>
  )
}

export default function NextSteps({ items, onDismiss }) {
  const t = useT()
  const shown = shownSuggestions(items)
  const [said, setSaid] = useState('')
  const titleRef = useRef(null)
  const tracked = useRef(new Set())

  // One "shown" per suggestion and visit of Home: the server reads them to leave out tomorrow what was ignored.
  useEffect(() => {
    for (const s of shown) {
      if (tracked.current.has(s.id)) continue
      tracked.current.add(s.id)
      track('suggestion_shown', { feature: SUGGESTION_FEATURE, props: { id: s.id, kind: s.kind } })
    }
  }, [shown.map((s) => s.id).join(' ')]) // eslint-disable-line react-hooks/exhaustive-deps

  if (shown.length === 0 && !said) return null

  const go = (item) => {
    sfx('ema')
    track('suggestion_click', { feature: SUGGESTION_FEATURE, props: { id: item.id, kind: item.kind } })
  }
  const dismiss = (item) => {
    setSaid(t(item.id === 'vigil' ? 'next.dismissedTonight' : 'next.dismissed'))
    onDismiss(item)
    titleRef.current?.focus() // the tag is gone: keep the keyboard on the board
  }

  return (
    <section className="ema" aria-labelledby="ema-title">
      <div className="ema__roof" aria-hidden="true" />
      <div className="ema__board">
        <span className="ema__seal" lang="ja" aria-hidden="true">
          次
        </span>
        <h2 id="ema-title" className="ema__title" ref={titleRef} tabIndex={-1}>
          {t('next.title')}
        </h2>
        {shown.length > 0 && <p className="ema__sub">{t('next.sub')}</p>}
        {shown.length > 0 && (
          <ul className="ema__tags">
            {shown.map((item) => (
              <NextTag key={item.id} item={item} onGo={go} onDismiss={dismiss} />
            ))}
          </ul>
        )}
        <p className="ema__said" role="status">
          {said}
        </p>
      </div>
    </section>
  )
}
