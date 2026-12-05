import { useSyncExternalStore } from 'react'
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

// The voice's speed for the spoken audio (stories, words, examples): four small buttons, the chosen one pressed.
// Kept on the device (lib/audio.js, akane.audio.rate); the ear dojo and the JLPT listening stay at x1.
export default function SpeedControl({ tone = 'paper', className = '' }) {
  const t = useT()
  const rate = useRate()
  return (
    <div className={`speed speed--${tone} ${className}`.trim()} role="group" aria-label={t('audio.speed')}>
      {RATES.map((value) => (
        <button
          key={value}
          type="button"
          className={`speed__opt${value === rate ? ' speed__opt--on' : ''}`}
          aria-pressed={value === rate}
          aria-label={t('audio.speedOption', { rate: formatRate(value) })}
          onClick={() => setRate(value)}
        >
          <span aria-hidden="true">×{formatRate(value)}</span>
        </button>
      ))}
    </div>
  )
}
