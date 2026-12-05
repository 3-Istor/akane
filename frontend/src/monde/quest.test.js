import { describe, expect, it } from 'vitest'
import { arrived, builtText, countsOf, currentSteps, goTarget, inventoryMap, lineAudio, marks, objectSrc, opensAtOnce, soonFor, stepForTarget, units } from './quest.js'
import { MONDE_STRINGS, mondeT } from './strings.js'

const quest = (id, steps, extra = {}) => ({ id, kind: 'main', giver: steps[0].npc ?? 'kon', steps, ...extra })
const content = {
  quests: {
    a: quest('a', [
      { id: 'hello', type: 'talk', npc: 'kon' },
      { id: 'walk', type: 'go', zone: 'village', place: 'ichiba' },
      { id: 'stall', type: 'pick', npc: 'obaachan', prop: 'etal' },
    ]),
    b: quest('b', [{ id: 'x', type: 'talk', npc: 'tsuru' }], { kind: 'side' }),
    c: quest('c', [{ id: 'y', type: 'talk', npc: 'gensan' }], { giver: 'gensan' }),
  },
  zones: {
    village: {
      id: 'village',
      name_jp: 'むら',
      name_fr: 'Le village',
      npcs: [{ npc: 'kon', x: 5, y: 5 }, { npc: 'obaachan', x: 10, y: 10 }, { npc: 'tsuru', x: 30, y: 30 }],
      props: [{ id: 'etal', x: 11, y: 10 }],
      places: [{ id: 'ichiba', x: 10, y: 12, name_jp: 'いちば', name_fr: 'Le marché' }],
    },
  },
}
const st = (quests) => ({ quests })

describe('what the quests ask now', () => {
  it('lists the begun quests first, then the open ones by kind', () => {
    const state = st({ b: { status: 'open', step: 'x' }, a: { status: 'active', step: 'stall' }, c: { status: 'hidden', step: 'y' } })
    expect(currentSteps(state, content).map((c) => c.quest.id)).toEqual(['a', 'b'])
  })

  it('opens the step of the inhabitant or the prop touched, never a go step', () => {
    const state = st({ a: { status: 'active', step: 'stall' }, b: { status: 'open', step: 'x' } })
    expect(stepForTarget(state, content, { kind: 'npc', npc: 'obaachan' }).step.id).toBe('stall')
    expect(stepForTarget(state, content, { kind: 'prop', id: 'etal' }).step.id).toBe('stall')
    expect(stepForTarget(state, content, { kind: 'npc', npc: 'tsuru' }).step.id).toBe('x')
    expect(stepForTarget(state, content, { kind: 'npc', npc: 'kon' })).toBeNull()
    const walking = st({ a: { status: 'active', step: 'walk' } })
    expect(stepForTarget(walking, content, { kind: 'npc', npc: 'kon' })).toBeNull()
  })

  it('marks who has something to ask in the zone', () => {
    const m = marks(st({ a: { status: 'active', step: 'stall' }, b: { status: 'open', step: 'x' } }), content, content.zones.village)
    expect([...m.npcs].sort()).toEqual(['obaachan', 'tsuru'])
    expect([...m.props]).toEqual(['etal'])
  })

  it('says where a go step leads and when one has arrived', () => {
    const target = goTarget(st({ a: { status: 'active', step: 'walk' } }), content)
    expect(target.at).toMatchObject({ x: 10, y: 12 })
    expect(arrived(target, 'village', [11, 13])).toBe(true)
    expect(arrived(target, 'village', [5, 5])).toBe(false)
    expect(arrived(target, 'sanctuaire', [10, 12])).toBe(false)
    expect(arrived({ zone: 'village', at: null }, 'village', [0, 0])).toBe(true)
    expect(goTarget(st({ a: { status: 'open', step: 'hello' } }), content)).toBeNull()
  })

  it('opens the next step at once when its speaker is here', () => {
    const zone = content.zones.village
    expect(opensAtOnce({ type: 'talk', npc: 'kon' }, { npc: 'kon' }, zone, [40, 40])).toBe(true)
    expect(opensAtOnce({ type: 'pick', npc: 'obaachan' }, { npc: 'kon' }, zone, [8, 9])).toBe(true)
    expect(opensAtOnce({ type: 'talk', npc: 'tsuru' }, { npc: 'kon' }, zone, [8, 9])).toBe(false)
    expect(opensAtOnce({ type: 'go' }, { npc: 'kon' }, zone, [8, 9])).toBe(false)
  })

  it("names a quest waiting for the learner's words", () => {
    const state = st({ c: { status: 'hidden', why: 'words', soon: 'ringo', step: 'y' } })
    expect(soonFor(state, content, 'gensan')).toMatchObject({ word: 'ringo' })
    expect(soonFor(state, content, 'kon')).toBeNull()
  })
})

describe('objects and answers', () => {
  it('turns a stall into units one taps, and back into counts', () => {
    const all = units([{ obj: 'ringo-aka', n: 3 }, { obj: 'ringo-ao', n: 2 }])
    expect(all.map((u) => u.key)).toEqual(['ringo-aka#0', 'ringo-aka#1', 'ringo-aka#2', 'ringo-ao#0', 'ringo-ao#1'])
    expect(countsOf(['ringo-aka#0', 'ringo-aka#2', 'ringo-ao#1'])).toEqual({ 'ringo-aka': 2, 'ringo-ao': 1 })
    expect(inventoryMap([{ item: 'noren', n: 1 }])).toEqual({ noren: 1 })
    expect(builtText(['を', 'さかな', 'ください'], [1, 0, 2])).toBe('さかなをください')
  })

  it('never draws a broken image nor a broken voice button', () => {
    expect(objectSrc({ art: 'ringo-aka' })).toBe('/monde/objets/ringo-aka.svg')
    expect(objectSrc({ art: null })).toBe('/monde/objets/furoshiki.svg')
    const line = { audio: 'kon/abc123def456' }
    expect(lineAudio(line, new Set(['kon/abc123def456']))).toBe('/audio/monde/kon/abc123def456.m4a')
    expect(lineAudio(line, new Set())).toBeNull()
    expect(lineAudio({}, new Set(['x']))).toBeNull()
  })
})

describe("the world's own strings", () => {
  it('has the same keys in French and English, and falls back to the main dictionary', () => {
    expect(Object.keys(MONDE_STRINGS.en).sort()).toEqual(Object.keys(MONDE_STRINGS.fr).sort())
    const t = mondeT((key) => `main:${key}`, 'en')
    expect(t('monde.have', { n: 3 })).toBe('you have 3')
    expect(t('monde.next')).toBe('main:monde.next')
    for (const text of [...Object.values(MONDE_STRINGS.fr), ...Object.values(MONDE_STRINGS.en)]) expect(text).not.toContain('—')
  })
})
