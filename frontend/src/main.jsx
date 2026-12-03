import React from 'react'
import ReactDOM from 'react-dom/client'
// Theme first, so screen styles that come with App can refine it.
import './theme/tokens.css'
import './theme/base.css'
import './theme/choice.css'
import App from './App.jsx'
import { loadDictionary } from './i18n/index.js'
import { enableWebFonts } from './lib/webfonts.js'

enableWebFonts()

// An English learner's dictionary comes first (its own chunk), so the first screen is not drawn in French.
loadDictionary().then(() => {
  ReactDOM.createRoot(document.getElementById('root')).render(
    <React.StrictMode>
      <App />
    </React.StrictMode>,
  )
})
