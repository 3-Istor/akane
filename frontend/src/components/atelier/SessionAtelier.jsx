import { lazy, Suspense, useEffect, useState } from 'react'
import { getAtelierToday, postAtelierLater } from '../../api.js'
import { isAtelierRound } from '../../lib/atelier.js'

// L'atelier des composants in the daily session, kept apart from Session.jsx: the day's lesson or review round (or
// none: switched off, played or put off today), shown after the cards, Kon's notebook and the twins. The lesson and
// its texts load in their own chunk, only when there is one.
const AtelierLesson = lazy(() => import('./AtelierLesson.jsx'))

export function useSessionAtelier() {
  const [round, setRound] = useState(null)
  useEffect(() => {
    let ignore = false
    getAtelierToday()
      .then((data) => !ignore && setRound(isAtelierRound(data?.round) ? data.round : null))
      .catch(() => {})
    return () => {
      ignore = true
    }
  }, [])
  return [round, () => setRound(null)]
}

export default function SessionAtelier({ round, onClose }) {
  const later = () => {
    postAtelierLater(round.component.char).catch(() => {})
    onClose()
  }
  return (
    <Suspense fallback={null}>
      <AtelierLesson round={round} source="session" onDone={onClose} onLater={later} />
    </Suspense>
  )
}
