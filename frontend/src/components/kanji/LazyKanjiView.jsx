import { lazy, Suspense } from 'react'
import { useT } from '../../i18n/index.js'

// The kanji page (stroke order, tracing pad, path parser) loads with the first kanji opened, in its own chunk:
// the session and the stories do not carry it. Its data comes from GET /api/kanji/<char>, never from the bundle.
const KanjiView = lazy(() => import('./KanjiView.jsx'))

export default function LazyKanjiView(props) {
  const t = useT()
  return (
    <Suspense fallback={<p className="kanji-note">{t('kanji.loading')}</p>}>
      <KanjiView {...props} />
    </Suspense>
  )
}
