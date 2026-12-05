import { describe, expect, it } from 'vitest'
import { mistakeSteps, nextStep, readDone, saveDone, weakWords, wordSlugs } from './mistakes.js'

function memory() {
  const map = new Map()
  return { getItem: (k) => map.get(k) ?? null, setItem: (k, v) => map.set(k, v) }
}

const pitfalls = {
  confusions: [{ item: { slug: 'ima' }, confused_with: { slug: 'kyou' } }],
  repeated: [{ item: { slug: 'mizu' } }],
}
const page = {
  rows: [
    { slug: 'kyou', tags: ['confused'] },
    { slug: 'hon', tags: ['leech', 'slow'] },
    { slug: 'neko', tags: ['slow'] },
  ],
}

describe('Mes erreurs', () => {
  it('keeps only the words that resist from Mon bilan', () => {
    expect(weakWords(page).map((r) => r.slug)).toEqual(['kyou', 'hon'])
    expect(weakWords(null)).toEqual([])
  })

  it('brings back the traps first, then the words that resist, each once', () => {
    expect(wordSlugs(pitfalls, weakWords(page))).toEqual(['ima', 'kyou', 'mizu', 'hon'])
  })

  it('sends 20 words at most, the server limit', () => {
    const many = Array.from({ length: 30 }, (_, i) => ({ slug: `w${i}`, tags: ['leech'] }))
    expect(wordSlugs(null, many)).toHaveLength(20)
  })

  it('lists each kind with something to practise, in order', () => {
    const steps = mistakeSteps({
      pitfalls,
      weak: weakWords(page),
      kon: { answer_id: 1 },
      twins: { groups: [{ key: 'a+b', due_now: false }, { key: 'c+d', due_now: true }] },
      misses: { kanji: [{ char: '日' }, { char: '本' }] },
    })
    expect(steps.map((s) => s.id)).toEqual(['words', 'kon', 'twins', 'kanji'])
    expect(steps[2]).toMatchObject({ count: 1, href: '#/jumeaux/c%2Bd' })
    expect(steps[3].href).toBe(`#/ecrire/dictee?kanji=${encodeURIComponent('日,本')}`)
  })

  it('has no step when there is nothing to practise', () => {
    expect(mistakeSteps({})).toEqual([])
    expect(nextStep([])).toBeNull()
  })

  it('goes on with the first kind not launched today', () => {
    const steps = mistakeSteps({ pitfalls, kon: { answer_id: 1 } })
    expect(nextStep(steps, []).id).toBe('words')
    expect(nextStep(steps, ['words']).id).toBe('kon')
    expect(nextStep(steps, ['words', 'kon'])).toBeNull()
  })

  it('remembers what was launched for the day only', () => {
    const storage = memory()
    saveDone('2026-12-05', ['words', 'nope'], storage)
    expect(readDone('2026-12-05', storage)).toEqual(['words'])
    expect(readDone('2026-12-06', storage)).toEqual([])
    expect(readDone('2026-12-05', { getItem: () => '{bad' })).toEqual([])
  })
})
