import { beforeEach } from 'vitest'
import { setLanguage } from './i18n/index.js'

// Every test starts in French, whatever the machine's locale; a test can switch to English.
beforeEach(() => {
  setLanguage('fr')
})
