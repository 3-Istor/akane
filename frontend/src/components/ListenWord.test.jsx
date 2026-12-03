import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { beforeEach, describe, expect, it } from 'vitest'
import { setLanguage } from '../i18n/index.js'
import { loadWordIndex, resetWordIndex } from '../lib/audio.js'
import ListenWord from './ListenWord.jsx'

const index = (list) => async () => ({ ok: true, headers: { get: () => 'application/json' }, json: async () => list })

beforeEach(() => resetWordIndex())

describe('ListenWord', () => {
  it('draws nothing until the audio index says the word has its file', () => {
    expect(renderToStaticMarkup(createElement(ListenWord, { slug: 'hare', word: '晴れ' }))).toBe('')
  })

  it('is a labelled speaker button for a word with audio', async () => {
    await loadWordIndex(index(['hare']))
    const html = renderToStaticMarkup(createElement(ListenWord, { slug: 'hare', word: '晴れ' }))
    expect(html).toContain('aria-label="Écouter 晴れ"')
    expect(html).toContain('speaker--sm')
    setLanguage('en')
    expect(renderToStaticMarkup(createElement(ListenWord, { slug: 'hare', word: '晴れ' }))).toContain('aria-label="Listen to 晴れ"')
  })

  it('draws nothing for a word without audio', async () => {
    await loadWordIndex(index(['hare']))
    expect(renderToStaticMarkup(createElement(ListenWord, { slug: 'kumo', word: '雲' }))).toBe('')
    expect(renderToStaticMarkup(createElement(ListenWord, { word: 'の' }))).toBe('')
  })
})
