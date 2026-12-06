import { readFileSync } from 'node:fs'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import Session from './Session.jsx'

const css = (path) => readFileSync(new URL(path, import.meta.url), 'utf8')
const rule = (text, selector) => text.match(new RegExp(`(?:^|\\n)${selector.replace(/[.*]/g, '\\$&')} \\{([^}]*)\\}`))?.[1] ?? ''
const px = (block, prop) => Number(block.match(new RegExp(`(?:^|\\n)\\s*${prop}: (\\d+)px`))?.[1])

describe('Session while it loads', () => {
  it('is laid out as the cards will be: the sun behind the card, Kon’s path and a card-sized sheet', () => {
    const html = renderToStaticMarkup(createElement(Session))
    expect(html).toMatch(/<main class="session"/) // not session--calm: the sun would drop once the card came
    expect(html).toContain('session__trail-skeleton')
    expect(html).toMatch(/class="card session__card-skeleton" aria-busy="true"/)
    expect(html).toContain('On prépare tes cartes…')
  })

  it('reserves the very boxes of the card and of Kon’s path', () => {
    const session = css('./Session.css')
    expect(px(rule(session, '.session__card-skeleton'), 'min-height')).toBe(px(rule(css('./ReviewCard.css'), '.review-card'), 'min-height'))
    const trail = css('../components/KonTrail.css')
    const segments = css('../theme/base.css')
    const path = px(rule(trail, '.kon-trail__path'), 'height')
    const gap = px(rule(trail, '.kon-trail'), 'gap')
    const bar = px(rule(segments, '.segments__item'), 'height')
    expect(px(rule(session, '.session__trail-skeleton'), 'height')).toBe(path + gap + bar)
  })
})
