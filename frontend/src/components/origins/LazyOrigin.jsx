import { lazy, Suspense } from 'react'

// "Pourquoi ce mot ?" comes in its own chunk, with its texts, the first time a card back, a story gloss or Mon bilan's
// word page is drawn: the screens themselves do not carry it.
const Lazy = lazy(() => import('./Origin.jsx').then((m) => ({ default: m.WordOrigin })))

export function WordOrigin(props) {
  return (
    <Suspense fallback={null}>
      <Lazy {...props} />
    </Suspense>
  )
}
