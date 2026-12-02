import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import { FadeHint } from './Lire.jsx'

const html = (props) => renderToStaticMarkup(createElement(FadeHint, props))

describe('FadeHint', () => {
  it('says nothing when no word fades', () => {
    expect(html({ fade: {}, furigana: false, onTurnOn: () => {} })).toBe('')
  })

  it('with furigana off, explains the fade needs them on and offers a one-tap switch', () => {
    const out = html({ fade: { ame: 'gone' }, furigana: false, onTurnOn: () => {} })
    expect(out).toContain('fade-hint__on')
    expect(out).toMatch(/<button type="button" class="fade-hint__on">[^<]+<\/button>/)
  })

  it('with furigana on, counts the faded words and shows no switch', () => {
    const out = html({ fade: { ame: 'gone', kasa: 'pale' }, furigana: true, onTurnOn: () => {} })
    expect(out).not.toContain('fade-hint__on')
    expect(out).toContain('1')
  })
})
