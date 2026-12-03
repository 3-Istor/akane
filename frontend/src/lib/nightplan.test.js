import { describe, expect, it } from 'vitest'
import { blockLabel, daysAgo, followedKey, isSmall, planBlocks, share, showPlan, SMALL_SAMPLE, tokens, trend } from './nightplan.js'

describe('planBlocks', () => {
  it('keeps known kinds with a local link only', () => {
    const plan = {
      blocks: [
        { id: 'focus_reviews', kind: 'focus_reviews', href: '#/session' },
        { id: 'x', kind: 'web', href: '#/x' },
        { id: 'story:a', kind: 'story', href: 'https://evil.example.com' },
        { id: 'jlpt_drill:grammar', kind: 'jlpt_drill', arg: 'grammar', href: '#/jlpt/drill/grammar' },
        null,
      ],
    }
    expect(planBlocks(plan).map((b) => b.id)).toEqual(['focus_reviews', 'jlpt_drill:grammar'])
    expect(planBlocks(null)).toEqual([])
  })
})

describe('blockLabel', () => {
  it('names the contrast, the section or the story', () => {
    expect(blockLabel({ kind: 'dojo_contrast', arg: 'long_vowel' })).toEqual({
      key: 'night.block.dojo_contrast',
      vars: { what: 'dojo.contrast.long_vowel' },
    })
    expect(blockLabel({ kind: 'jlpt_drill', arg: 'vocab' }).vars.what).toBe('jlpt.section.vocab')
    expect(blockLabel({ kind: 'story', title_jp: 'お茶' })).toEqual({ key: 'night.block.story', vars: { title: 'お茶' } })
    expect(blockLabel({ kind: 'kon_learns' })).toEqual({ key: 'night.block.kon_learns', vars: {} })
  })
})

describe('showPlan', () => {
  it('shows a plan until the day is done', () => {
    expect(showPlan({ plan: {} }, { completed_today: false })).toBe(true)
    expect(showPlan({ plan: {} }, null)).toBe(true)
    expect(showPlan({ plan: {} }, { completed_today: true })).toBe(false)
    expect(showPlan({ plan: null }, null)).toBe(false)
    expect(showPlan(null, null)).toBe(false)
  })
})

describe('tokens', () => {
  it('rounds to the hundred in the language', () => {
    expect(tokens(3456, 'fr')).toBe('3 500')
    expect(tokens(3456, 'en')).toBe('3,500')
    expect(tokens(null)).toBe(null)
  })
})

describe('shortDay', () => {
  it('formats a plan day without shifting it', async () => {
    const { shortDay } = await import('./nightplan.js')
    expect(shortDay('2026-12-02', 'fr')).toBe('mer. 2 déc.')
    expect(shortDay('2026-12-02', 'en')).toBe('Wed 2 Dec')
    expect(shortDay('nope')).toBe(null)
  })
})

describe('evaluation helpers', () => {
  it('shows a rate with its counts, or nothing', () => {
    expect(share(1, 2, 'fr')).toBe('50 % (1/2)')
    expect(share(2, 3, 'en')).toBe('67% (2/3)')
    expect(share(0, 0)).toBeNull()
    expect(share(null, 4)).toBeNull()
  })

  it('flags small samples', () => {
    expect(isSmall(3)).toBe(true)
    expect(isSmall(SMALL_SAMPLE)).toBe(false)
    expect(isSmall(undefined)).toBe(false)
  })

  it('says whether a plan was followed, or not yet known', () => {
    expect(followedKey({ followed: true })).toBe('admin.eval.yes')
    expect(followedKey({ followed: false })).toBe('admin.eval.no')
    expect(followedKey({ followed: null })).toBe('admin.eval.pending')
    expect(trend(2, 1)).toBe('2 → 1')
    expect(trend(undefined, 0)).toBe('0 → 0')
  })

  it('gives the first day of an export', () => {
    expect(daysAgo(28, new Date(2026, 11, 3, 9))).toBe('2026-11-05')
    expect(daysAgo(0, new Date(2026, 0, 1, 23))).toBe('2026-01-01')
  })
})
