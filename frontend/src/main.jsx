import React from 'react'
import ReactDOM from 'react-dom/client'
// Theme first, so screen styles that come with App can refine it.
import './theme/tokens.css'
import './theme/base.css'
import './theme/choice.css'
import App from './App.jsx'
import { enableWebFonts } from './lib/webfonts.js'

enableWebFonts()

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
)
