import { describe, expect, it } from 'vitest'
import { cleanLogWords, firstNight, groupCounts, notInReviews, LOG_WORD_MAX } from './survival.js'

const pack = {
  groups: [
    { id: 'blocs', words: [{ slug: 'a', first_night: true, in_reviews: true }, { slug: 'b', first_night: false, in_reviews: false }] },
    { id: 'nuit', words: [{ slug: 'c', first_night: true, in_reviews: false }] },
  ],
}

describe('survival', () => {
  it('finds the words of the first night, and those not yet in the reviews', () => {
    expect(firstNight(pack).map((w) => w.slug)).toEqual(['a', 'c'])
    expect(notInReviews(firstNight(pack))).toEqual(['c'])
    expect(notInReviews(pack.groups[0].words)).toEqual(['b'])
  })

  it('counts a group', () => {
    expect(groupCounts(pack.groups[0])).toEqual({ added: 1, total: 2 })
  })

  it('cleans the words of a log entry: trimmed, no empty one, three at most', () => {
    expect(cleanLogWords([' 木 ', '', '  ', '石'])).toEqual(['木', '石'])
    expect(cleanLogWords(['a', 'b', 'c', 'd'])).toEqual(['a', 'b', 'c'])
    expect(cleanLogWords(['あ'.repeat(30)])[0]).toHaveLength(LOG_WORD_MAX)
    expect(cleanLogWords(null)).toEqual([])
  })
})
