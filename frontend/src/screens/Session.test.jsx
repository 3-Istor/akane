import { readFileSync } from 'node:fs'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { parisDay } from '../lib/writingPath.js'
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

  it('takes the calm end at once when Home said this morning that no card is left', () => {
    const items = {
      'akane.home.last': '1',
      'akane.home.1': JSON.stringify({ v: 1, user: 1, day: parisDay(), me: {}, session: { reviews: 0, readings: 0, fresh: 0 } }),
    }
    vi.stubGlobal('localStorage', { getItem: (k) => items[k] ?? null, setItem() {}, removeItem() {} })
    const html = renderToStaticMarkup(createElement(Session))
    expect(html).toMatch(/<main class="session session--calm"/)
    expect(html).not.toContain('session__card-skeleton')
  })
})

afterEach(() => vi.unstubAllGlobals())
