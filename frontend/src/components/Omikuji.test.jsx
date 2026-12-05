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

  it('shows the slip in place of the card once drawn today, ready to take the focus', () => {
    stubStorage(dayKey())
    const html = render()
    expect(html).toContain('omikuji--open')
    expect(html).toContain('tabindex="-1"')
    expect(html).not.toContain('omikuji--closed')
    expect(html).not.toContain('Tirer mon papier')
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
  // (the board carries them) just as the learner reached for it.
  it('waits for the ema board before showing the cards it may carry', () => {
    const home = readFileSync(new URL('../screens/Home.jsx', import.meta.url), 'utf8')
    expect(home).toMatch(/nextSettled && offerVigil\(/)
    expect(home).toMatch(/nextSettled && !hasSuggestion\(next, 'scene'\)/)
    expect(home).toMatch(/\.catch\(\(\) => !ignore && setNext\(\[\]\)\)/)
  })
})
