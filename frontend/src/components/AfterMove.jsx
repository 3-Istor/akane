import { useEffect, useState } from 'react'
import { afterNavigation, isNavigating, opensAtTop } from '../router.js'

// What lies below the fold of a screen, drawn once the move into the screen has ended rather than inside it
// (docs/qualite-de-service.md, « Fluidité, troisième passe »): the slide waits for the first frame of the new screen,
// and that frame then holds only what the eye sees during it. Each waiting part is drawn in its own task, one after the
// other, so none makes a long frame. Outside a move (the first screen, no View Transitions) it is drawn at once, and so
// is it when the screen opens scrolled (a tab or the way back to where it was left): the scroll must land there and the
// eye may be on it.
const waiting = []
let draining = false

function drain() {
  if (draining) return
  draining = true
  const next = () => {
    const run = waiting.shift()
    if (!run) {
      draining = false
      return
    }
    run()
    setTimeout(next, 0)
  }
  setTimeout(next, 0)
}

// -> true once the part may be drawn. `always`: in a task of its own even outside a move (a part that comes with data
// fetched after the move, such as the village's lists under its square).
export function useAfterMove({ always = false } = {}) {
  const [shown, setShown] = useState(() => (!always && !isNavigating()) || !opensAtTop())
  useEffect(() => {
    if (shown) return undefined
    let live = true
    afterNavigation(() => {
      waiting.push(() => live && setShown(true))
      drain()
    })
    return () => {
      live = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])
  return shown
}

// `minHeight`: the room kept meanwhile, so the page's height (and the scroll bar) hardly moves.
export default function AfterMove({ children, minHeight = 0, always = false }) {
  const shown = useAfterMove({ always })
  return shown ? children : <div className="after-move" style={{ minHeight }} aria-hidden="true" />
}
