import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import { setLanguage } from '../i18n/index.js'
import { ChoiceMark, ChoiceVerdict } from './Choice.jsx'

const html = (type, props, ...children) => renderToStaticMarkup(createElement(type, props, ...children))

describe('ChoiceMark', () => {
  it('draws nothing before an answer or on a quieted option', () => {
    expect(html(ChoiceMark, { state: null })).toBe('')
    expect(html(ChoiceMark, { state: 'rest' })).toBe('')
  })

  it('draws a check and says "right" to a screen reader', () => {
    const out = html(ChoiceMark, { state: 'ok' })
    expect(out).toContain('choice__mark--ok')
    expect(out).toContain('M5 12.5l4.5 4.5L19 7.5')
    expect(out).toContain('juste')
  })

  it('draws a cross on a wrong choice and a check on the right answer', () => {
    expect(html(ChoiceMark, { state: 'ko' })).toContain('M6 6l12 12M18 6L6 18')
    expect(html(ChoiceMark, { state: 'answer' })).toContain('la bonne réponse')
  })
})

describe('ChoiceVerdict', () => {
  it('is an empty live region before the answer', () => {
    const out = html(ChoiceVerdict, { right: null, answer: 'parapluie' })
    expect(out).toContain('role="status"')
    expect(out).toContain('aria-live="polite"')
    expect(out).not.toContain('parapluie')
  })

  it('says "Juste" with a check when right', () => {
    const out = html(ChoiceVerdict, { right: true, answer: 'parapluie' })
    expect(out).toContain('choice-verdict--ok')
    expect(out).toContain('Juste')
    expect(out).not.toContain('parapluie')
  })

  it('names the right answer when wrong, with a cross', () => {
    const out = html(ChoiceVerdict, { right: false, answer: 'parapluie' }, 'Tu le croiseras.')
    expect(out).toContain('choice-verdict--ko')
    expect(out.replace(/<[^>]+>/g, '').replace(/\u00a0/g, ' ')).toContain('Pas tout à fait, la réponse : parapluie')
    expect(out).toContain('<span class="choice-verdict__answer">parapluie</span>') // kept on one line
    expect(out).toContain('Tu le croiseras.')
  })

  it('can leave the announcement to a live region around it', () => {
    expect(html(ChoiceVerdict, { right: true, live: false })).not.toContain('aria-live')
  })

  it('speaks English too', () => {
    setLanguage('en')
    const out = html(ChoiceVerdict, { right: false, answer: 'umbrella' })
    expect(out.replace(/<[^>]+>/g, '')).toContain('Not quite, the answer: umbrella')
  })
})
