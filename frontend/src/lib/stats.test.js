import { describe, expect, it } from 'vitest'
import { setLanguage } from '../i18n/index.js'
import { chartBars, chartSummary, formatPercent, formatDay, lookupSummary } from './stats.js'
import { placePopover } from './popover.js'

describe('formatPercent', () => {
  it('rounds to a whole percent with French spacing', () => {
    expect(formatPercent(0.876)).toBe('88 %')
    expect(formatPercent(1)).toBe('100 %')
  })

  it('returns null when there is no data', () => {
    expect(formatPercent(null)).toBeNull()
    expect(formatPercent(undefined)).toBeNull()
  })
})

describe('formatDay', () => {
  it('reads the calendar date without a time zone shift', () => {
    expect(formatDay('2026-11-30')).toBe('30 novembre')
    expect(formatDay('2026-12-01')).toBe('1er décembre')
  })

  it('writes the date in English when the app is in English', () => {
    setLanguage('en')
    expect(formatDay('2026-11-30')).toBe('November 30')
    expect(formatDay('2026-12-01')).toBe('December 1')
    expect(formatPercent(0.876)).toBe('88%')
  })
})

describe('chartBars', () => {
  const perDay = [
    { day: '2026-11-28', reviews: 10 },
    { day: '2026-11-29', reviews: 0 },
    { day: '2026-11-30', reviews: 5 },
  ]

  it('scales to the busiest day and marks the last one as today', () => {
    const bars = chartBars(perDay)
    expect(bars.map((b) => b.ratio)).toEqual([1, 0, 0.5])
    expect(bars.map((b) => b.label)).toEqual(['28', '29', '30'])
    expect(bars.map((b) => b.today)).toEqual([false, false, true])
  })

  it('copes with an empty window', () => {
    expect(chartBars([])).toEqual([])
    expect(chartBars(perDay.map((d) => ({ ...d, reviews: 0 }))).every((b) => b.ratio === 0)).toBe(true)
  })

  it('summarises the counts for screen readers', () => {
    expect(chartSummary(perDay)).toBe(
      "Révisions par jour du 28 novembre au 30 novembre : 10, 0, 5. 15 révisions en tout, 5 aujourd'hui.",
    )
  })
})

describe('placePopover', () => {
  const container = { left: 20, top: 100, right: 340, bottom: 600, width: 320 }

  it('centres the popover under the word', () => {
    const word = { left: 150, right: 190, top: 200, bottom: 230 }
    expect(placePopover(word, container, 100)).toEqual({ left: 100, top: 136, above: false })
  })

  it('keeps the popover inside the container on both sides', () => {
    expect(placePopover({ left: 22, right: 40, top: 200, bottom: 230 }, container, 200).left).toBe(0)
    expect(placePopover({ left: 320, right: 340, top: 200, bottom: 230 }, container, 200).left).toBe(120)
  })

  it('opens above when the word is too low on the screen', () => {
    const word = { left: 150, right: 190, top: 700, bottom: 730 }
    const place = placePopover(word, container, 100, { flipBelow: 812, popHeight: 90 })
    expect(place.above).toBe(true)
    expect(place.top).toBe(700 - 100 - 6 - 90)
  })

  it('stays below when there is no room above either', () => {
    const word = { left: 150, right: 190, top: 60, bottom: 90 }
    const place = placePopover(word, container, 100, { flipBelow: 120, popHeight: 90 })
    expect(place.above).toBe(false)
    expect(place.top).toBe(90 - 100 + 6)
  })

  it('opens under the whole sentence, not over its next line', () => {
    const word = { left: 150, right: 190, top: 200, bottom: 230 }
    const place = placePopover(word, container, 100, { flipBelow: 812, popHeight: 90, avoid: { top: 160, bottom: 300 } })
    expect(place).toEqual({ left: 100, top: 300 - 100 + 6, above: false })
  })

  it('opens above the sentence when it does not fit under it', () => {
    const word = { left: 150, right: 190, top: 600, bottom: 630 }
    const place = placePopover(word, container, 100, { flipBelow: 812, popHeight: 90, avoid: { top: 560, bottom: 760 } })
    expect(place.above).toBe(true)
    expect(place.top).toBe(560 - 100 - 6 - 90)
  })

  it('falls back to the word when the sentence leaves no room on either side', () => {
    const word = { left: 150, right: 190, top: 300, bottom: 330 }
    const place = placePopover(word, container, 100, { flipBelow: 812, popHeight: 90, avoid: { top: 40, bottom: 780 } })
    expect(place).toEqual({ left: 100, top: 330 - 100 + 6, above: false })
  })
})

describe('lookupSummary', () => {
  const top = [1, 2, 3, 4, 5, 6].map((n) => ({ slug: `w${n}`, jp: '雨', reading: 'あめ', meaning_fr: 'pluie', count: 7 - n }))

  it('is null when nothing was looked up or the figures are missing', () => {
    expect(lookupSummary({ lookups_30d: { reading: 0, meaning: 0 }, top_lookups: [] })).toBeNull()
    expect(lookupSummary({})).toBeNull()
    expect(lookupSummary(null)).toBeNull()
  })

  it('keeps the two counts and at most 5 words', () => {
    const summary = lookupSummary({ lookups_30d: { reading: 12, meaning: 0 }, top_lookups: top })
    expect(summary.reading).toBe(12)
    expect(summary.meaning).toBe(0)
    expect(summary.top.map((w) => w.slug)).toEqual(['w1', 'w2', 'w3', 'w4', 'w5'])
  })
})
