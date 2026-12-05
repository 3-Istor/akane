import { describe, expect, it } from 'vitest'
import { depthOf, tabIndex } from './tabs.js'

describe('tabs', () => {
  it('place each route by its tab, left to right', () => {
    expect(tabIndex('home')).toBe(0)
    expect(tabIndex('stories')).toBe(1)
    expect(tabIndex('kanji')).toBe(2)
    expect(tabIndex('settings')).toBe(3)
    expect(tabIndex('session')).toBe(-1)
  })

  it('know how deep a screen sits', () => {
    expect(depthOf('practice')).toBe(0)
    expect(depthOf('mistakes')).toBe(1)
    expect(depthOf('village')).toBe(1)
    expect(depthOf('session')).toBe(2)
  })
})
