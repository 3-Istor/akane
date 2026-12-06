import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import laboTexts from '../i18n/labo.js'
import { addTexts, setLanguage, t } from '../i18n/index.js'
import MidDot from './MidDot.jsx'

addTexts(laboTexts) // the golden demo's button (screens/Labo.jsx registers them)

const html = (text) => renderToStaticMarkup(createElement(MidDot, { text }))

describe('MidDot', () => {
  it('draws each middle dot apart, so "Sûr·e" never reads "Sûre"', () => {
    expect(html('Sûr·e')).toBe('Sûr<span class="middot">·</span>e')
  })
  it('leaves text without a middle dot alone', () => {
    expect(html('Sure')).toBe('Sure')
  })
  it('is what the Sure button says in French', () => {
    setLanguage('fr')
    expect(t('card.sure')).toBe('Sûr·e')
    expect(t('demo.golden.sure')).toBe('Sûr·e')
  })
})
