import { describe, expect, it } from 'vitest'
import { placementLists } from './placement.js'

describe('placementLists', () => {
  it('splits the answers into the three lists, in answer order', () => {
    const given = [
      { slug: 'a', answer: 'known' },
      { slug: 'b', answer: 'recognized' },
      { slug: 'c', answer: 'unknown' },
      { slug: 'd', answer: 'recognized' },
    ]
    expect(placementLists(given)).toEqual({ known: ['a'], unknown: ['c'], recognized: ['b', 'd'] })
  })

  it('gives empty lists without answers', () => {
    expect(placementLists([])).toEqual({ known: [], unknown: [], recognized: [] })
  })
})
