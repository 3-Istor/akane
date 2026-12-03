// The small bell that mutes or brings back the soft sounds at once (session header, story header),
// and the same switch in the profile. The choice is saved with the other settings
// (PATCH /api/me/settings `sound_effects`) and kept on the device for the next first screen.
import { useSyncExternalStore } from 'react'
import { updateSettings } from '../api.js'
import { useT } from '../i18n/index.js'
import { setSoundEnabled, sfx, soundEnabled, subscribeSound } from '../lib/sfx.js'
import Icon from './Icon.jsx'
import './SoundToggle.css'

export function useSoundEnabled() {
  return useSyncExternalStore(subscribeSound, soundEnabled, soundEnabled)
}

// Switches the sounds on or off now, then tells the server (a failure keeps the device's choice).
export function toggleSound(next = !soundEnabled(), save = updateSettings) {
  setSoundEnabled(next)
  if (next) sfx('tap') // you hear what you turned on
  return Promise.resolve()
    .then(() => save({ sound_effects: next }))
    .catch(() => {})
}

// tone: 'indigo' on the session's night ground, 'paper' on the story's page.
export default function SoundToggle({ tone = 'indigo', className = '' }) {
  const t = useT()
  const on = useSoundEnabled()
  return (
    <button
      type="button"
      className={`sound-toggle sound-toggle--${tone}${on ? '' : ' sound-toggle--off'} ${className}`.trim()}
      aria-pressed={on}
      aria-label={t('sfx.bell')}
      title={t(on ? 'sfx.bellOn' : 'sfx.bellOff')}
      onClick={() => toggleSound(!on)}
    >
      <Icon name={on ? 'bell' : 'bell-off'} size={22} />
    </button>
  )
}
