import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { setLanguage } from '../../i18n/index.js'
import { useKanjiSteps } from '../../lib/kanjiNav.js'
import KanjiNav from './KanjiNav.jsx'

const render = (props) => renderToStaticMarkup(createElement(KanjiNav, { word: '先生', chars: ['先', '生'], onStep: () => {}, ...props }))

// The handlers of useKanjiSteps, taken from a render (hooks run in a server render too).
function steps(chars, current, onStep) {
  let out = null
  function Probe() {
    out = useKanjiSteps(chars, current, onStep)
    return null
  }
  renderToStaticMarkup(createElement(Probe))
  return out
}
const touch = (x, y, target = { closest: () => null }) => ({ touches: [{ clientX: x, clientY: y }], changedTouches: [{ clientX: x, clientY: y }], target })

afterEach(() => setLanguage('fr'))

describe('KanjiNav', () => {
  it('shows the word, "1 / 2" and two labelled arrows; the first end says so and stays focusable', () => {
    const html = render({ current: '先' })
    expect(html).toContain('aria-label="Les kanji du mot 先生"')
    expect(html).toContain('1 / 2')
    expect(html).toContain('<span class="kanji-nav__here">先</span>')
    expect(html).toContain('aria-label="Premier kanji du mot" aria-disabled="true"')
    expect(html).toContain('aria-label="Kanji suivant : 生"')
    expect(html).not.toContain('disabled=""')
    expect(html).toContain('aria-live="polite"')
    expect(html).toContain('aria-keyshortcuts="ArrowRight"')
  })

  it('tells the kanji in the live region when drawn after an arrow, and speaks English', () => {
    // Drawn again after an arrow, the region comes empty and is told just after (an effect), so a screen reader that
    // skips a region arriving already filled still hears it.
    expect(render({ current: '生', announce: true })).toContain('aria-live="polite" aria-atomic="true"></p>')
    expect(render({ current: '生' })).not.toContain('kanji 2 sur 2')
    setLanguage('en')
    const html = render({ current: '生' })
    expect(html).toContain('aria-label="Previous kanji: 先"')
    expect(html).toContain('aria-label="Last kanji of the word"')
    expect(html).toContain('2 / 2')
  })
})

describe('useKanjiSteps', () => {
  it('a swipe to the left shows the next kanji, to the right the previous one', () => {
    const onStep = vi.fn()
    const h = steps(['図', '書', '館'], '書', onStep)
    h.onTouchStart(touch(200, 100))
    h.onTouchEnd(touch(100, 110))
    expect(onStep).toHaveBeenLastCalledWith('館', 1)
    h.onTouchStart(touch(100, 100))
    h.onTouchEnd(touch(220, 90))
    expect(onStep).toHaveBeenLastCalledWith('図', -1)
  })

  it('ignores a scroll, a stroke on the tracing pad and an end of the word', () => {
    const onStep = vi.fn()
    const h = steps(['先', '生'], '生', onStep)
    h.onTouchStart(touch(200, 100))
    h.onTouchEnd(touch(190, 300)) // a scroll
    h.onTouchStart(touch(200, 100, { closest: () => ({}) })) // on the tracing pad
    h.onTouchEnd(touch(50, 100))
    h.onTouchStart(touch(200, 100))
    h.onTouchEnd(touch(50, 100)) // the next of the last
    expect(onStep).not.toHaveBeenCalled()
  })

  it('the arrow keys move and keep the key from the screen below', () => {
    const onStep = vi.fn()
    const h = steps(['先', '生'], '先', onStep)
    const e = { key: 'ArrowRight', target: { tagName: 'BUTTON', closest: () => null }, preventDefault: vi.fn() }
    h.onKeyDown(e)
    expect(onStep).toHaveBeenCalledWith('生', 1)
    expect(e.preventDefault).toHaveBeenCalled()
  })

  it('does nothing for a word of one kanji', () => {
    expect(steps(null, '晴', () => {})).toEqual({})
  })
})
