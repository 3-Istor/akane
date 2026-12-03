import { beforeEach } from 'vitest'
import en from './i18n/en.js'
import { registerDictionary, setLanguage } from './i18n/index.js'

// English is fetched on demand in the app; tests have it at once.
registerDictionary('en', en)

// Every test starts in French, whatever the machine's locale; a test can switch to English.
beforeEach(() => {
  setLanguage('fr')
})
