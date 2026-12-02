import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import Kana from './Kana.jsx'

const SEGS = [{ t: '雨', r: 'あめ', g: 'pluie', s: 'ame' }, { t: 'です' }, { t: '。' }]
const html = (props) => renderToStaticMarkup(createElement(Kana, { segments: SEGS, ...props }))
const on = { onClick: () => {} }

describe('Kana, Lire mieux', () => {
  it('renders as before without the new props', () => {
    expect(html({})).toBe('<p class="kana" lang="ja"><ruby>雨<rp>(</rp><rt>あめ</rt><rp>)</rp></ruby>です。</p>')
  })

  it('fades the furigana of a known word', () => {
    expect(html({ fade: new Map([[0, 'gone']]) })).toContain('<ruby class="kana__fade--gone">')
    expect(html({ fade: new Map([[0, 'pale']]), revealed: new Set([0]) })).toContain(
      '<ruby class="kana__reveal kana__fade--pale">',
    )
  })

  it('tags every segment, lights some up and marks the guessed words', () => {
    const out = html({ on, tagAll: true, marked: new Set([0, 1]), hunt: new Set([0]) })
    expect(out).toContain('class="kana__word kana__marked kana__word--hunt" data-seg="0"')
    expect(out).toContain('<span data-seg="1" class="kana__marked">です</span>')
    expect(out).toContain('<span data-seg="2">。</span>')
  })

  it('puts a node right after a segment', () => {
    const out = html({ after: { 2: createElement('span', { className: 'note' }, 'ok') } })
    expect(out.endsWith('。<span class="note">ok</span></p>')).toBe(true)
  })
})
