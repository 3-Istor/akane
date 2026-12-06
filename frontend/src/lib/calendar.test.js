import { describe, expect, it } from 'vitest'
import { backdropKind, backdropLayers, buttonConcept, ceremonyDue, ceremonyPlayed, decorEvent, idleParticle } from './calendar.js'

const winter = { season: 'hiver', branch: 'tsubaki', decor: true, event: null }
const tanabata = { ...winter, season: 'ete', branch: 'asagao', event: { id: 'tanabata', backdrop: 'A', button: 'lantern', branch: null } }
const hanami = { ...winter, season: 'printemps', branch: 'sakura', event: { id: 'hanami', backdrop: 'C-hanami', button: 'branch', branch: 'sakura' } }
const toji = { ...winter, event: { id: 'toji', backdrop: null, button: 'sun', branch: null } }

describe('the backdrop', () => {
  it('follows the hour and the season with no event', () => {
    expect(backdropKind(winter, 'jour')).toBe('C-hiver')
    expect(backdropKind(winter, 'matin')).toBe('C-hiver')
    expect(backdropKind(winter, 'soir')).toBe('A')
    expect(backdropKind(winter, 'nuit')).toBe('A')
  })

  it('is the festival own, unless the decor is off', () => {
    expect(backdropKind(tanabata, 'jour')).toBe('A')
    expect(backdropKind(hanami, 'nuit')).toBe('C-hanami')
    // The solstice has no backdrop of its own: the rule of the hour.
    expect(backdropKind(toji, 'jour')).toBe('C-hiver')
    expect(backdropKind({ ...tanabata, decor: false }, 'jour')).toBe('C-ete')
    expect(decorEvent({ ...tanabata, decor: false })).toBe(null)
  })

  it('has its tiles', () => {
    expect(backdropLayers('A')).toEqual(['stars', 'garland', 'hills-nuit'])
    expect(backdropLayers('A', 'tanabata')).toContain('milky')
    expect(backdropLayers('C-momiji')).toEqual(['sprinkle-momiji', 'hills-momiji'])
    expect(backdropKind(null, 'jour')).toBe(null)
    expect(backdropLayers(null)).toEqual([])
  })
})

describe('the living session button', () => {
  it('is the branch of the sekki by day, the sun at evening, the round window at night', () => {
    expect(buttonConcept(winter, 'jour')).toEqual({ kind: 'branch', branch: 'tsubaki', event: null })
    expect(buttonConcept(winter, 'soir').kind).toBe('sun')
    expect(buttonConcept(winter, 'nuit').kind).toBe('window')
  })

  it('is the festival own all day', () => {
    expect(buttonConcept(tanabata, 'jour')).toEqual({ kind: 'lantern', branch: 'asagao', event: 'tanabata' })
    expect(buttonConcept(hanami, 'nuit')).toEqual({ kind: 'branch', branch: 'sakura', event: 'hanami' })
    expect(buttonConcept({ ...hanami, decor: false }, 'nuit').kind).toBe('window')
  })

  it('lets a petal, a leaf or a snowflake fall now and then on a branch only', () => {
    expect(idleParticle({ kind: 'branch', branch: 'sakura' }, 'printemps')).toBe('petal')
    expect(idleParticle({ kind: 'branch', branch: 'momiji' }, 'automne')).toBe('flower-momiji')
    expect(idleParticle({ kind: 'branch', branch: 'tsubaki' }, 'hiver')).toBe('flower-snow')
    expect(idleParticle({ kind: 'branch', branch: 'ajisai' }, 'ete')).toBe(null)
    expect(idleParticle({ kind: 'suzu' }, 'hiver')).toBe(null)
  })

  it('plays the done ceremony once a Paris day', () => {
    const store = new Map()
    const storage = { getItem: (k) => store.get(k) ?? null, setItem: (k, v) => store.set(k, v) }
    expect(ceremonyDue('2026-12-06', storage)).toBe(true)
    ceremonyPlayed('2026-12-06', storage)
    expect(ceremonyDue('2026-12-06', storage)).toBe(false)
    expect(ceremonyDue('2026-12-07', storage)).toBe(true)
  })
})
