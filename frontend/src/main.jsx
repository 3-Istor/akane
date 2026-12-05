import React from 'react'
import ReactDOM from 'react-dom/client'
// Theme first, so screen styles that come with App can refine it. The fonts are Akane's own (tools/fonts), each
// file fetched only when a character of its range is drawn.
import './theme/fonts.css'
import './theme/tokens.css'
import './theme/base.css'
import './theme/choice.css'
import './theme/motion.css'
import App, { preloadRoute } from './App.jsx'
import { loadDictionary } from './i18n/index.js'
import { runOpening } from './lib/opening.js'
import { parsePath } from './router.js'

// An English learner's dictionary and the chunk of the screen the page opens on come first, fetched together, so
// the first screen is drawn at once and not in French. Neither ever rejects; on a stalled network the app is drawn
// after 4 s anyway (French text and the screen's quiet fallback until they arrive), never a blank page for good.
const FIRST_RENDER_WAIT_MS = 4000
let rendered = false
function render() {
  if (rendered) return
  rendered = true
  ReactDOM.createRoot(document.getElementById('root')).render(
    <React.StrictMode>
      <App />
    </React.StrictMode>,
  )
  // The closed shoji of index.html opens (or fades) over the screen just drawn: it never holds it back.
  runOpening({ route: parsePath(window.location.hash).name })
}
Promise.all([loadDictionary(), preloadRoute()]).then(render)
window.setTimeout(render, FIRST_RENDER_WAIT_MS)
