import { readFileSync } from 'node:fs'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { afterEach, describe, expect, it } from 'vitest'
import { setLanguage } from '../i18n/index.js'
import { nextFact } from '../lib/universe.js'
import Shrine, { KON_BOX, reaction } from './Shrine.jsx'

const render = (props = {}) => renderToStaticMarkup(createElement(Shrine, props))

afterEach(() => setLanguage(null))

describe('Shrine', () => {
  it('with the world off, the whole picture is Kon\'s button, as before', () => {
    const html = render({ world: 'off' })
    expect(html).toContain('class="shrine__hit"')
    expect(html).toContain('aria-label="Toucher Kon pour une anecdote"')
    expect(html).not.toContain('shrine__kon')
    expect(html).not.toContain('href="#/monde"')
    expect(render()).toBe(html) // off by default
  })

  it('once the session is done, the picture is a link down to the world, growing from it, and Kon his own button', () => {
    const html = render({ world: 'open' })
    expect(html).toMatch(/<a href="#\/monde" class="shrine__hit" data-vt="monde-shrine" aria-label="Descendre au sanctuaire"><\/a>/)
    expect(html).toMatch(/<button type="button" class="shrine__kon"[^>]*aria-label="Toucher Kon pour une anecdote"/)
    expect(html).toContain('<div class="shrine__stage" aria-hidden="true">')
  })

  it('before the session, the picture says the shrine opens after it, and Kon still talks', () => {
    const html = render({ world: 'locked' })
    expect(html).toMatch(/<button type="button" class="shrine__hit" aria-label="Le sanctuaire ouvre après ta séance"><\/button>/)
    expect(html).not.toContain('href="#/monde"')
    expect(html).toContain('class="shrine__kon"')
  })

  it('speaks English', () => {
    setLanguage('en')
    expect(render({ world: 'open' })).toContain('aria-label="Go down to the shrine"')
    expect(render({ world: 'locked' })).toContain('aria-label="The shrine opens after your session"')
  })

  it('keeps the picture in one place whatever the state: only the control over it changes (no remount, no shift)', () => {
    const stage = (html) => html.slice(html.indexOf('<div class="shrine__stage"'))
    const strip = (html) => stage(html).replace(/<button type="button" class="shrine__kon"[^>]*><\/button>/, '')
    expect(strip(render({ world: 'open' }))).toBe(strip(render({ world: 'off' })))
    expect(strip(render({ world: 'locked' }))).toBe(strip(render({ world: 'off' })))
  })

  it('puts Kon\'s button on Kon, at least 44 px wide on the narrowest picture (300 px)', () => {
    expect(KON_BOX.left + KON_BOX.width).toBeLessThanOrEqual(100)
    expect(KON_BOX.top + KON_BOX.height).toBeLessThanOrEqual(100)
    expect((300 * KON_BOX.width) / 100).toBeGreaterThanOrEqual(44)
    expect((300 * 0.75 * KON_BOX.height) / 100).toBeGreaterThanOrEqual(44)
    const css = readFileSync(new URL('./Shrine.css', import.meta.url), 'utf8')
    expect(css).toMatch(/\.shrine__kon \{[^}]*min-width: 44px;[^}]*min-height: 44px;/)
  })

  it('keeps the controls under the avatar in the corner (their z-index inside the picture\'s own stacking context)', () => {
    const css = readFileSync(new URL('./Shrine.css', import.meta.url), 'utf8')
    expect(css).toMatch(/\.shrine__frame \{[^}]*isolation: isolate;/)
  })

  it('makes Kon tell his anecdotes on Kon, and his line about the world on the locked shrine', () => {
    expect(reaction(null, 'kon', 3)).toBe(3)
    expect(reaction(3, 'kon', 3)).toBe(nextFact(3))
    expect(reaction(null, 'locked', 3)).toBe('locked')
    expect(reaction(5, 'locked', 3)).toBe('locked')
    expect(reaction('locked', 'kon', 3)).toBe(3)
  })

  it('has his line in both languages, gentle and without a digit', () => {
    const fr = readFileSync(new URL('../i18n/fr.js', import.meta.url), 'utf8')
    const en = readFileSync(new URL('../i18n/en.js', import.meta.url), 'utf8')
    for (const src of [fr, en]) {
      const line = src.match(/'shrine\.lockedLine': "([^"]+)"/)?.[1]
      expect(line).toBeTruthy()
      expect(line).not.toMatch(/\d/)
      expect(line).not.toContain('\u2014')
    }
  })
})

describe('Home and the shrine', () => {
  const home = readFileSync(new URL('../screens/Home.jsx', import.meta.url), 'utf8')
  it('tells the shrine the world\'s state from the monde switch and the day\'s session', () => {
    expect(home).toContain("world={me?.flags?.monde === true ? (session?.completed_today ? 'open' : 'locked') : 'off'}")
  })
  it('goes down by the hash, never importing the world', () => {
    const shrine = readFileSync(new URL('./Shrine.jsx', import.meta.url), 'utf8')
    for (const src of [home, shrine]) expect(src).not.toMatch(/import[^\n]*(Monde|monde\/)/)
  })
})
