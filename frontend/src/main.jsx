import React from 'react'
import ReactDOM from 'react-dom/client'
// Theme first, so screen styles that come with App can refine it.
import './theme/tokens.css'
import './theme/base.css'
import './theme/choice.css'
import App, { preloadRoute } from './App.jsx'
import { loadDictionary } from './i18n/index.js'
import { enableWebFonts } from './lib/webfonts.js'

enableWebFonts()

// An English learner's dictionary and the chunk of the screen the page opens on come first, fetched together, so
// the first screen is drawn at once and not in French. Neither ever rejects.
Promise.all([loadDictionary(), preloadRoute()]).then(() => {
  ReactDOM.createRoot(document.getElementById('root')).render(
    <React.StrictMode>
      <App />
    </React.StrictMode>,
  )
})
