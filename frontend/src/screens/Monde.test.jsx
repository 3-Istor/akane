import { describe, expect, it } from 'vitest'
import { lineText, segsWithName, withName } from '../components/monde/MondeLine.jsx'
import { idleLine, optionState, shuffled } from './Monde.jsx'

const line = (t) => ({ who: 'kon', seg: [{ t }], fr: t })
const kon = {
  idle: [
    { when: { daypart_in: ['matin'] }, line: line('おはよう') },
    { when: { daypart_in: ['soir', 'nuit'] }, line: line('こんばんは') },
    { when: {}, line: line('コン') },
    { when: {}, line: line('すず') },
  ],
}

describe('Kon in the world', () => {
  it('greets for the hour first, then says his other lines in turn', () => {
    expect(lineText(idleLine(kon, 'nuit', 0))).toBe('こんばんは')
    expect(lineText(idleLine(kon, 'nuit', 1))).toBe('コン')
    expect(lineText(idleLine(kon, 'nuit', 2))).toBe('すず')
    expect(lineText(idleLine(kon, 'nuit', 3))).toBe('コン')
    expect(lineText(idleLine(kon, 'jour', 0))).toBe('コン') // no greeting written for the day here
  })

  it('marks options as lib/choice.js does', () => {
    expect(optionState('a', { right: null, tried: [], revealed: null })).toBeNull()
    expect(optionState('b', { right: null, tried: ['b'], revealed: null })).toBe('ko')
    expect(optionState('a', { right: null, tried: ['b', 'c'], revealed: 'a' })).toBe('answer')
    expect(optionState('a', { right: 'a', tried: ['b'], revealed: null })).toBe('ok')
    expect(optionState('b', { right: 'a', tried: ['b'], revealed: null })).toBe('rest')
  })

  it("puts the player's public name where the line says {name}", () => {
    expect(withName('Je suis {name}.', 'Brian')).toBe('Je suis Brian.')
    expect(segsWithName([{ t: '{name}' }, { t: 'です' }], 'Brian').map((s) => s.t).join('')).toBe('Brianです')
    expect(withName('{name}', '')).toBe('…')
  })

  it('shuffles the options without losing or changing any', () => {
    const list = ['a', 'b', 'c']
    expect(shuffled(list, () => 0)).toEqual(['b', 'c', 'a'])
    expect([...shuffled(list)].sort()).toEqual(list)
    expect(list).toEqual(['a', 'b', 'c'])
  })
})

describe('lines in the world', () => {
  it('never starts a line with punctuation', async () => {
    const { keepPunctuation } = await import('../components/monde/MondeLine.jsx')
    const out = keepPunctuation([{ t: 'して', g: 'fais' }, { t: '！' }, { t: ' ' }, { t: '漢字', r: 'かんじ' }, { t: '。' }])
    expect(out.map((s) => s.t)).toEqual(['して！', ' ', '漢字', '。'])
    expect(out[0].g).toBe('fais')
  })
})

describe("the house's inhabitants' tiles (the server's monde.house_npcs)", () => {
  it('frees the tile of one who came for a quest once it is done, never of one who lives there', async () => {
    const { houseNpcs } = await import('./Monde.jsx')
    const npcs = [{ npc: 'gensan', x: 6, y: 4, during: 'pilote-3-isu' }, { npc: 'neko', x: 2, y: 2 }]
    expect(houseNpcs(npcs, { 'pilote-3-isu': { status: 'active' } }).map((n) => n.npc)).toEqual(['gensan', 'neko'])
    expect(houseNpcs(npcs, { 'pilote-3-isu': { status: 'hidden' } }).map((n) => n.npc)).toEqual(['gensan', 'neko'])
    expect(houseNpcs(npcs, { 'pilote-3-isu': { status: 'done' } }).map((n) => n.npc)).toEqual(['neko'])
  })
})
