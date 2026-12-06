import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { afterEach, describe, expect, it } from 'vitest'
import { setLanguage } from '../../i18n/index.js'
import { KanjiOrigin, WordOrigin } from './Origin.jsx'

const origin = {
  type: 'phono_semantic',
  parts: [
    { char: '言', role: 'meaning', meaning: 'parole' },
    { char: '吾', role: 'sound', meaning: 'moi' },
  ],
  text: 'Le sens vient de 言, le son de 吾.',
  variant: null,
  src: 'https://en.wiktionary.org/wiki/%E8%AA%9E#Chinese',
}
const render = (props) => renderToStaticMarkup(createElement(KanjiOrigin, props))

afterEach(() => setLanguage('fr'))

describe('KanjiOrigin', () => {
  it('is a fold closed by default, labelled history, with the parts and their roles', () => {
    const html = render({ origin })
    expect(html).toMatch(/^<details class="origin">/)
    expect(html).not.toContain(' open')
    expect(html).toContain('Pourquoi ce kanji ?')
    expect(html).toContain('Histoire')
    expect(html).toContain("pas une astuce pour le retenir")
    expect(html).toContain('Composé phono-sémantique (形声)')
    expect(html).toContain('aria-label="吾, moi, donne le son"')
    expect(html).toContain('origin__part--sound')
    expect(html).toContain('Le sens vient de 言, le son de 吾.')
  })

  it('keeps the credit and links to its source page', () => {
    const html = render({ origin })
    expect(html).toContain('Adapté du Wiktionnaire anglais')
    expect(html).toContain('href="https://creativecommons.org/licenses/by-sa/4.0/"')
    expect(html).toContain('CC BY-SA 4.0')
    expect(html).toContain('via kaikki.org')
    expect(html).toContain(`href="${origin.src}"`)
    expect(html).toContain('rel="noopener noreferrer"')
  })

  it('names the older form it explains, and draws nothing without an origin', () => {
    expect(render({ origin: { ...origin, type: 'compound', variant: '學' } })).toContain('sa forme ancienne 學')
    expect(render({ origin: null })).toBe('')
  })

  it('speaks English', () => {
    setLanguage('en')
    const html = render({ origin })
    expect(html).toContain('Why this kanji?')
    expect(html).toContain('Adapted from the English Wiktionary')
  })
})

describe('WordOrigin', () => {
  it('draws nothing until it knows the word has an explanation', () => {
    expect(renderToStaticMarkup(createElement(WordOrigin, { slug: 'sensei' }))).toBe('')
  })
})
