import { lazy, Suspense, useEffect, useState } from 'react'
import { getAtelierToday, postAtelierLater } from '../../api.js'
import { isAtelierRound } from '../../lib/atelier.js'

// L'atelier des composants in the daily session, kept apart from Session.jsx: the day's lesson or review round (or
// none: switched off, played or put off today), shown after the cards, Kon's notebook and the twins. The lesson and
// its texts load in their own chunk, only when there is one.
const loadLesson = () => import('./AtelierLesson.jsx')
const AtelierLesson = lazy(loadLesson)

// `ready`: asked for only once the session's first card is drawn (Session.jsx), never in its way.
export function useSessionAtelier(ready = true) {
  const [round, setRound] = useState(null)
  useEffect(() => {
    if (!ready) return
    let ignore = false
    getAtelierToday()
      .then((data) => {
        if (ignore || !isAtelierRound(data?.round)) return
        // Shown only once its chunk is here: offline or a failed load, the session ends as before.
        return loadLesson().then(() => !ignore && setRound(data.round))
      })
      .catch(() => {})
    return () => {
      ignore = true
    }
  }, [ready])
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
