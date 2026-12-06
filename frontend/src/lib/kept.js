import { useEffect, useState } from 'react'
import { getKept, peekKept, prefetchKept } from '../api.js'
import { afterNavigation } from '../router.js'

// The data a tab's screen shows, at once when Home fetched it a moment ago (api.js, KEPT_PATHS), then refreshed on
// show: the fresh answer is drawn after the move only if it changed. -> {data, error}; `attempt` asks again.
export function useKept(path, attempt = 0) {
  const [state, setState] = useState(() => {
    const k = peekKept(path)
    return { data: k?.data ?? null, v: k?.v ?? 0, error: null }
  })
  const shown = state.data !== null
  useEffect(() => {
    let ignore = false
    // A kept answer is on screen: its refresh is asked once the move has ended, not inside the move's render (a fetch
    // costs a few ms of the main thread each; Fluidité, troisième passe). Nothing on screen: asked at once.
    const ask = (fn) => (shown ? afterNavigation(() => !ignore && fn()) : fn())
    ask(() => getKept(path).then(
      ({ data, v }) => {
        if (ignore) return
        afterNavigation(() => {
          if (!ignore) setState((s) => (s.v === v && s.data !== null && !s.error ? s : { data, v, error: null }))
        })
      },
      (error) => !ignore && setState((s) => ({ ...s, error })),
    ))
    return () => {
      ignore = true
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [path, attempt])
  return state
}

// What each tab's screen asks: fetched by Home when idle, and waited for (400 ms at most, router.js) when the tab is
// opened, so the screen is drawn with its data inside the move.
export const TAB_DATA = {
  stories: ['/stories', '/me'],
  practice: ['/me'],
  me: ['/stats', '/me', '/stories', '/map'],
}

export function prefetchTab(routeName) {
  const paths = TAB_DATA[routeName]
  return paths ? Promise.all(paths.map((p) => prefetchKept(p))) : Promise.resolve()
}

// Home at rest: the data of every tab, one request each, the ones Home's answer brought apart.
export function prefetchTabs() {
  try {
    performance.mark('akane:prefetch-tabs')
  } catch {
    // an old browser: no mark
  }
  return Promise.all(Object.keys(TAB_DATA).map(prefetchTab))
}
