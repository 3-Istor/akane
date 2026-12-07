import { describe, expect, it } from 'vitest'
import { median, pathOf } from './rum.js'

describe('the field measures', () => {
  it('keeps no id nor word of a path', () => {
    expect(pathOf('/session/start')).toBe('/session/start')
    expect(pathOf('/api/kanji/%E6%9C%A8?x=1')).toBe('/kanji/{x}')
    expect(pathOf('/kanji/木')).toBe('/kanji/{x}')
    expect(pathOf('/village/12')).toBe('/village/{x}')
    expect(pathOf('/twins/hiru-gohan+kare')).toBe('/twins/hiru-gohan+kare'.length > 24 ? '/twins/{x}' : '/twins/hiru-gohan+kare')
    expect(pathOf('/a/b/c/d/e')).toBe('/a/b/c')
  })

  it('takes the lower median', () => {
    expect(median([5, 1, 3])).toBe(3)
    expect(median([4, 1, 3, 2])).toBe(2)
    expect(median([])).toBe(null)
  })
})
