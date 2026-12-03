import { describe, expect, it } from 'vitest'
import {
  answerOf,
  demoRound,
  dueLabel,
  groupTitle,
  INTERVALS,
  isTwinRound,
  localResult,
  previewGroups,
  promptKey,
  twinHref,
  wordsClass,
} from './twins.js'

const q = (target, kind = 'meaning') => ({
  kind,
  target,
  prompt: 'x',
  choices: [
    { slug: 'a', label: 'A', jp: true },
    { slug: 'b', label: 'B', jp: true },
  ],
})
const round = { key: 'a+b', words: [{ slug: 'a' }, { slug: 'b' }], questions: [q('a'), q('b'), q('a')] }

describe('isTwinRound', () => {
  it('accepts a round with two to four words and three to six questions', () => {
    expect(isTwinRound(round)).toBe(true)
    expect(isTwinRound(null)).toBe(false)
    expect(isTwinRound({ ...round, words: [{ slug: 'a' }] })).toBe(false)
    expect(isTwinRound({ ...round, questions: [q('a')] })).toBe(false)
  })
})

describe('answers and results', () => {
  it('keeps what was chosen for each question', () => {
    expect(answerOf(q('a', 'word'), 'b')).toEqual({ kind: 'word', target: 'a', chosen: 'b' })
  })

  it('computes the result the server would give a new group', () => {
    const right = [answerOf(q('a'), 'a'), answerOf(q('b'), 'b'), answerOf(q('a'), 'a')]
    expect(localResult(right)).toEqual({ correct: 3, total: 3, step: 1, interval_days: 3 })
    const oneWrong = [answerOf(q('a'), 'b'), ...right.slice(1)]
    expect(localResult(oneWrong)).toEqual({ correct: 2, total: 3, step: 0, interval_days: 1 })
    expect(INTERVALS).toEqual([1, 3, 7, 14, 30])
  })
})

describe('labels', () => {
  it('names each kind of question', () => {
    for (const kind of ['meaning', 'word', 'reading', 'sentence']) expect(promptKey(kind)).toBe(`twins.ask.${kind}`)
  })

  it('titles a group by its words and links to its practice', () => {
    expect(groupTitle({ words: [{ jp: '朝ご飯' }, { jp: '昼ご飯' }] })).toBe('朝ご飯・昼ご飯')
    expect(twinHref('asagohan+bangohan')).toBe('#/jumeaux/asagohan%2Bbangohan')
  })

  it('says when a group comes back', () => {
    const now = new Date('2026-12-03T10:00:00Z')
    expect(dueLabel({ due_now: true }, now)).toEqual({ key: 'twins.dueNow' })
    expect(dueLabel({ due_now: false, due: '2026-12-06T09:00:00Z' }, now)).toEqual({ key: 'twins.dueIn', n: 3 })
  })

  it('lays four words out in two columns', () => {
    expect(wordsClass(2)).toBe('twins-words twins-words--2')
    expect(wordsClass(4)).toBe('twins-words twins-words--4')
  })

  it('previews the groups due first, three at most', () => {
    const groups = [{ key: 'x', due_now: false }, { key: 'y', due_now: true }, { key: 'z', due_now: true }, { key: 'w', due_now: true }]
    expect(previewGroups(groups).map((g) => g.key)).toEqual(['y', 'z', 'w'])
  })
})

describe('demoRound', () => {
  it('is a valid round on the three meals, with the shared part dimmed', () => {
    const r = demoRound((k) => k)
    expect(isTwinRound(r)).toBe(true)
    expect(r.words.map((w) => w.jp)).toEqual(['朝ご飯', '昼ご飯', '晩ご飯'])
    expect(r.words[0].parts.map((p) => p.shared)).toEqual([false, true, true])
    expect(r.questions).toHaveLength(5)
    for (const [a, b] of r.questions.slice(1).map((x, i) => [r.questions[i], x])) expect(a.target).not.toBe(b.target)
  })
})
