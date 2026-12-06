import { lazy, Suspense, useEffect, useState } from 'react'
import { getMe, peekKept } from '../../api.js'

// The débutants' parts drawn inside other screens (the rōmaji crutch on cards and glosses, the soft gate of the
// advanced screens) come in their own chunk, and only for a learner on le chemin des kana: a learner who reads kana
// loads nothing more than this file, and the screens do not carry them.
const RomajiHint = lazy(() => import('./RomajiHint.jsx'))
const SoftGate = lazy(() => import('./SoftGate.jsx'))

// Whether the learner is on le chemin des kana, from /me (kept by api.js, else asked once).
function useOnPath() {
  const [on, setOn] = useState(() => Boolean(peekKept('/me')?.data?.kana_path))
  useEffect(() => {
    if (peekKept('/me')) return undefined
    let alive = true
    getMe().then((me) => alive && setOn(Boolean(me?.kana_path)), () => {})
    return () => {
      alive = false
    }
  }, [])
  return on
}

export function Romaji(props) {
  const on = useOnPath()
  if (!on || !props.text) return null
  return (
    <Suspense fallback={null}>
      <RomajiHint {...props} />
    </Suspense>
  )
}

export function Gate() {
  const on = useOnPath()
  if (!on) return null
  return (
    <Suspense fallback={null}>
      <SoftGate />
    </Suspense>
  )
}
