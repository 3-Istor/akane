import { useRef, useSyncExternalStore } from 'react'
import { getLanguage, useT } from '../i18n/index.js'
import { getRate, RATES, setRate, subscribeRate } from '../lib/audio.js'
import './SpeedControl.css'

export function useRate() {
  return useSyncExternalStore(subscribeRate, getRate, getRate)
}

// 0.75 -> "0,75" in French, "0.75" in English.
export function formatRate(rate, lang = getLanguage()) {
  const text = String(rate)
  return lang === 'fr' ? text.replace('.', ',') : text
}

// The voice's speed for the spoken audio (stories, words, examples): a small paper tray of four choices, the
// chosen one stamped in vermilion like a seal. A radio group: one tab stop, the arrows move the choice.
// Kept on the device (lib/audio.js, akane.audio.rate); the ear dojo and the JLPT listening stay at x1.
export default function SpeedControl({ tone = 'paper', className = '' }) {
  const t = useT()
  const rate = useRate()
  const group = useRef(null)

  const onKeyDown = (event) => {
    const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[event.key]
    const edge = { Home: 0, End: RATES.length - 1 }[event.key]
    if (step === undefined && edge === undefined) return
    event.preventDefault()
    const at = Math.max(0, RATES.indexOf(rate))
    const next = edge ?? (at + step + RATES.length) % RATES.length
    setRate(RATES[next])
    group.current?.querySelectorAll('[role="radio"]')[next]?.focus()
  }

  return (
    <div
      ref={group}
      className={`speed speed--${tone} ${className}`.trim()}
      role="radiogroup"
      aria-label={t('audio.speed')}
      onKeyDown={onKeyDown}
    >
      {RATES.map((value) => {
        const on = value === rate
        return (
          <button
            key={value}
            type="button"
            role="radio"
            aria-checked={on}
            tabIndex={on ? 0 : -1}
            className={`speed__opt${on ? ' speed__opt--on' : ''}`}
            aria-label={t('audio.speedOption', { rate: formatRate(value) })}
            onClick={() => setRate(value)}
          >
            <span className="speed__text" aria-hidden="true">
              <span className="speed__x">×</span>
              {formatRate(value)}
            </span>
          </button>
        )
      })}
    </div>
  )
}
