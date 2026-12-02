import { describe, expect, it } from 'vitest'
import { TABS, tabFor } from './TabBar.jsx'

describe('TabBar', () => {
  it('keeps five tabs, the village in place of the profile', () => {
    expect(TABS.map((x) => x.route)).toEqual(['home', 'stories', 'progress', 'village', 'labo'])
  })

  it('lights the Village tab on the village, its parts, a card and the profile', () => {
    for (const route of ['village', 'place', 'ideas', 'villager', 'profile']) expect(tabFor(route)).toBe('village')
    expect(tabFor('session')).toBeNull()
  })
})
