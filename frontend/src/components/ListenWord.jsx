import { useEffect, useSyncExternalStore } from 'react'
import { getWordIndex, loadSlowIndex, loadWordIndex, subscribeWordIndex, wordUrl } from '../lib/audio.js'
import { useT } from '../i18n/index.js'
import SpeakerButton from './SpeakerButton.jsx'

export function useWordIndex() {
  const index = useSyncExternalStore(subscribeWordIndex, getWordIndex, getWordIndex)
  useEffect(() => {
    if (!index) loadWordIndex()
    loadSlowIndex() // the slow variant, for a speed below x1
  }, [index])
  return index
}

// "Écouter 晴れ": the word's own audio (VOICEVOX:四国めたん), drawn only when the audio index lists it, so a word
// without a file never shows a button. Plays through lib/audio.js: one Japanese sound at a time, sfx hushed.
export default function ListenWord({ slug, word, size = 'sm', className = '' }) {
  const t = useT()
  const index = useWordIndex()
  if (!slug || !index?.has(slug)) return null
  return <SpeakerButton url={wordUrl(slug)} size={size} label={t('common.listenWord', { word: word || '' })} className={className} />
}
