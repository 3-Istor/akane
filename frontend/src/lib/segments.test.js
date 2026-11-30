import { describe, expect, it } from 'vitest'
import { segmentsToText } from './segments.js'

describe('segmentsToText', () => {
  it('joins the surface text and drops readings and glosses', () => {
    const segments = [
      { t: '毎朝', r: 'まいあさ', g: 'chaque matin' },
      { t: '、お' },
      { t: '茶', r: 'ちゃ', g: 'thé' },
      { t: 'を' },
      { t: '食', r: 'た' },
      { t: 'べる。' },
    ]
    expect(segmentsToText(segments)).toBe('毎朝、お茶を食べる。')
  })

  it('returns an empty string for no segments', () => {
    expect(segmentsToText([])).toBe('')
    expect(segmentsToText(undefined)).toBe('')
  })
})
