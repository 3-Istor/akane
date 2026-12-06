import { useEffect, useRef, useState, useSyncExternalStore } from 'react'
import { getSnapshot, isMissing, playSpoken, probe, stop, subscribe } from '../lib/audio.js'
import { t } from '../i18n/index.js'
import { liftLoops } from '../lib/motion.js'
import Icon from './Icon.jsx'
import './SpeakerButton.css'

export function useAudioState() {
  return useSyncExternalStore(subscribe, getSnapshot, getSnapshot)
}

// Round outline button that plays `url` at the learner's speed (lib/audio.js playSpoken); vermilion while it
// plays, a second tap stops it.
// Hidden when the file turns out to be missing (HEAD probe, or an error while playing).
export default function SpeakerButton({ url, label = t('common.listen'), size = 'md', className = '' }) {
  const state = useAudioState()
  const [absent, setAbsent] = useState(() => isMissing(url))
  const button = useRef(null)
  const playing = state.url === url && state.status === 'playing'
  // The wave's pulse while it plays, as a Web Animation (motion.js): no main-thread frame at each pulse.
  useEffect(() => (playing ? liftLoops(button.current) : undefined), [playing])

  useEffect(() => {
    let ignore = false
    setAbsent(isMissing(url))
    probe(url).then((ok) => {
      if (!ignore && !ok) setAbsent(true)
    })
    return () => {
      ignore = true
    }
  }, [url])

  if (absent) return null
  const onClick = (event) => {
    event.stopPropagation()
    if (playing) stop()
    else playSpoken(url, { onError: () => setAbsent(isMissing(url)) })
  }
  return (
    <button
      ref={button}
      type="button"
      className={`speaker speaker--${size}${playing ? ' speaker--playing' : ''} ${className}`.trim()}
      aria-label={label}
      title={label}
      data-playing={playing || undefined}
      onClick={onClick}
    >
      <Icon name="speaker" size={size === 'sm' ? 18 : 22} />
    </button>
  )
}
