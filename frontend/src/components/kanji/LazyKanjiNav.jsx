import { lazy, Suspense } from 'react'

// The arrows from one kanji of a word to the next come in their own small chunk, with their texts, only when a word of
// several kanji opened the sheet or the page: the session, the stories and the kanji screen do not carry them.
const KanjiNav = lazy(() => import('./KanjiNav.jsx'))

export default function LazyKanjiNav(props) {
  return (
    <Suspense fallback={null}>
      <KanjiNav {...props} />
    </Suspense>
  )
}
