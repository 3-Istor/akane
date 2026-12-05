import { readFileSync } from 'node:fs'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { setLanguage } from '../i18n/index.js'
import { dayKey } from '../lib/universe.js'
import Omikuji from './Omikuji.jsx'

const render = () => renderToStaticMarkup(createElement(Omikuji))

function stubStorage(value) {
  vi.stubGlobal('window', { localStorage: { getItem: () => value, setItem: () => {} } })
}

afterEach(() => {
  vi.unstubAllGlobals()
  setLanguage(null)
})

describe('Omikuji', () => {
  it('says what an omikuji is and names the draw plainly, in French', () => {
    stubStorage(null)
    const html = render()
    expect(html).toContain('papier de fortune tiré au sanctuaire')
    expect(html).toContain('Tirer mon papier')
    expect(html).toContain('omikuji--closed')
  })

  it('says it in English too, with a button that is not about drawing pictures', () => {
    stubStorage(null)
    setLanguage('en')
    const html = render()
    expect(html).toContain('An omikuji is a fortune slip drawn at the shrine.')
    expect(html).toContain('Draw my fortune')
    expect(html).not.toMatch(/>Draw</)
  })

  it('folds a slip read earlier today into one line under the session button, a tap to open it again', () => {
    stubStorage(dayKey())
    const html = render()
    expect(html).toContain('omikuji-line')
    expect(html).toContain('aria-expanded="false"')
    expect(html).toMatch(/Revoir mon omikuji : [^"]+, [^"]+/)
    expect(html).not.toContain('omikuji--closed')
    expect(html).not.toContain('omikuji__slip')
    expect(html).not.toContain('Tirer mon papier')
  })

  it('says the folded line in English too', () => {
    stubStorage(dayKey())
    setLanguage('en')
    expect(render()).toContain('Open my omikuji again: ')
  })

  it('opens the slip at the draw, focused and scrolled into view (no smooth scroll with reduced motion), with a way to fold it', () => {
    const source = readFileSync(new URL('./Omikuji.jsx', import.meta.url), 'utf8')
    const draw = source.slice(source.indexOf('const draw = () => {'), source.indexOf('const reopen'))
    expect(draw).toMatch(/setOpen\(true\)/)
    expect(draw).toMatch(/setFocus\(\{ to: 'slip' \}\)/)
    expect(source).toMatch(/prefers-reduced-motion: reduce/)
    expect(source).toMatch(/behavior: still \? 'auto' : 'smooth'/)
    expect(source).toMatch(/tabIndex=\{-1\}/)
    // Folding gives the focus back to the line, so a keyboard or screen reader user is not lost.
    expect(source.slice(source.indexOf('const fold = () => {'))).toMatch(/setFocus\(\{ to: 'line' \}\)/)
    expect(source).toContain("t('omikuji.fold')")
  })

  it('offers a new draw on another day', () => {
    stubStorage('2000-01-01')
    expect(render()).toContain('omikuji--closed')
  })
})

describe('the omikuji on Home', () => {
  // The bug: rendered below the vigil card and the ema board, which load after the session, the card was
  // pushed about 600 px down (off a phone screen) just as the learner reached for its button.
  it('sits above every card that loads after the session', () => {
    const home = readFileSync(new URL('../screens/Home.jsx', import.meta.url), 'utf8')
    const at = (tag) => home.indexOf(`<${tag}`)
    expect(at('Omikuji')).toBeGreaterThan(0)
    for (const later of ['NightPlanCard', 'VigilCard', 'NextSteps', 'SceneSuggestion']) expect(at('Omikuji')).toBeLessThan(at(later))
  })

  // Same trap one card lower: shown before the ema board answered, the vigil card or the scene hint could vanish
  // (the board carries them) just as the learner reached for it. They now come in the same answer (GET /api/home).
  it('draws the cards the ema board may carry from the same answer as the board', () => {
    const home = readFileSync(new URL('../screens/Home.jsx', import.meta.url), 'utf8')
    expect(home).toMatch(/home && offerVigil\(vigil, notTonight\) && !hasSuggestion\(next, 'vigil'\)/)
    expect(home).toMatch(/const me = home\?\.me/)
    expect(home).toMatch(/me\?\.flags\?\.speaking === true && !hasSuggestion\(next, 'scene'\)/)
    expect(home).not.toMatch(/getSuggestions|getVigil|getScenes/)
  })
})
