import { describe, expect, it } from 'vitest'
import { canTransition, findByKey, firstVisit, inkDrop, navType, onScreen, reducedMotion, rememberTap, takeTapped, vtKey } from './motion.js'

describe('navType', () => {
  it('slides between tabs in the direction of the target', () => {
    expect(navType('home', 'practice')).toBe('tab-right')
    expect(navType('me', 'stories')).toBe('tab-left')
    // A screen under a tab counts as its tab.
    expect(navType('kanji', 'settings')).toBe('tab-right')
  })

  it('enters an activity and comes back from it', () => {
    expect(navType('home', 'session')).toBe('enter')
    expect(navType('practice', 'mistakes')).toBe('enter')
    expect(navType('session', 'home')).toBe('back')
    expect(navType('mistakes', 'practice')).toBe('back')
  })

  it('plays the browser back the other way', () => {
    expect(navType('home', 'session', { traversal: true })).toBe('back')
  })

  it('fades between two screens at the same depth, and does nothing without a screen', () => {
    expect(navType('session', 'story')).toBe('fade')
    expect(navType(null, 'home')).toBe('none')
  })
})

describe('the tapped element', () => {
  it('is remembered once, fresh only', () => {
    const el = { isConnected: true, dataset: { vt: 'session' }, getAttribute: () => null }
    rememberTap({ target: { closest: () => el } }, 1000)
    expect(takeTapped(1500)).toMatchObject({ el, key: 'session' })
    expect(takeTapped(1500)).toBeNull()
    rememberTap({ target: { closest: () => el } }, 1000)
    expect(takeTapped(5000)).toBeNull()
  })

  it('is keyed by data-vt, else its link', () => {
    expect(vtKey({ dataset: {}, getAttribute: () => '#/story/matin' })).toBe('#/story/matin')
    expect(vtKey(null)).toBeNull()
  })

  it('is found again by its key on the way back', () => {
    const els = { '[data-vt="session"]': 'button', 'a[href="#/story/matin"]': 'link' }
    const doc = { querySelector: (q) => els[q] ?? null }
    expect(findByKey('#/story/matin', doc)).toBe('link')
    expect(findByKey('session', doc)).toBe('button')
    expect(findByKey(null, doc)).toBeNull()
  })

  it('morphs only when it is on screen', () => {
    const win = { innerHeight: 800 }
    expect(onScreen({ getBoundingClientRect: () => ({ top: 100, bottom: 200, width: 10, height: 10 }) }, win)).toBe(true)
    expect(onScreen({ getBoundingClientRect: () => ({ top: 900, bottom: 1000, width: 10, height: 10 }) }, win)).toBe(false)
    expect(onScreen(null, win)).toBe(false)
  })
})

describe('motion helpers', () => {
  it('read reduced motion, and never throw', () => {
    expect(reducedMotion(() => ({ matches: true }))).toBe(true)
    expect(reducedMotion(() => ({ matches: false }))).toBe(false)
    expect(reducedMotion(() => {
      throw new Error('no')
    })).toBe(false)
  })

  it('know whether the browser has View Transitions', () => {
    expect(canTransition({ startViewTransition: () => {} })).toBe(true)
    expect(canTransition({})).toBe(false)
  })

  it('let a list rise in once per visit', () => {
    expect(firstVisit('test-screen')).toBe(true)
    expect(firstVisit('test-screen')).toBe(false)
  })

  it('drop no ink under reduced motion', () => {
    expect(inkDrop({ currentTarget: { getBoundingClientRect: () => ({}), animate: () => ({}) } }, { reduced: true })).toBeNull()
  })
})
