import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import AtelierLesson, { KanjiFigure, KanjiStory, Question } from './AtelierLesson.jsx'

const ROUND = {
  component: {
    char: '氵',
    keyword: 'eau',
    from: '水',
    origin: "L'eau 水 tassée à gauche du kanji : trois gouttes.",
    traps: [{ kind: 'lookalike', with: '冫', text: 'Deux gouttes seulement, c’est 冫, la glace.' }],
    palier: 1,
    count: 24,
  },
  kind: 'lesson',
  seed: '2026-12-06',
  learned: false,
  kanji: [
    {
      char: '池',
      meaning: 'étang',
      strokes: ['M1,1L2,2', 'M3,3L4,4', 'M5,5L6,6', 'M7,7L8,8'],
      highlight: [0, 1, 2],
      phonetic: false,
      known: true,
      parts: [
        { char: '氵', keyword: 'eau', phonetic: false, focus: true },
        { char: '也', keyword: 'aussi', phonetic: true, focus: false },
      ],
      word: { slug: 'ike', jp: '池', reading: 'いけ', meaning: 'étang' },
    },
  ],
  questions: [
    { id: 'spot-0', kind: 'spot', prompt: '氵', keyword: 'eau', choices: ['池', '冷', '木', '口'].map((c) => ({ id: c, label: c })) },
  ],
}

describe('AtelierLesson', () => {
  it('opens on the component: big, its keyword, its full form, its origin, and a way to put it off', () => {
    const html = renderToStaticMarkup(createElement(AtelierLesson, { round: ROUND, onLater: () => {} }))
    expect(html).toContain('atelier-component__char" lang="ja">氵<')
    expect(html).toContain('eau')
    expect(html).toContain('水</span> → <span lang="ja">氵')
    expect(html).toContain('trois gouttes')
    expect(html).toContain('Dans 24 kanji')
    expect(html).toContain('Voir ses kanji')
    expect(html).toContain("Pas aujourd&#x27;hui")
    expect(html).not.toContain('atelier-choice') // no question before its kanji
  })

  it('colours the component strokes in vermilion inside a kanji, else draws it all in ink', () => {
    const html = renderToStaticMarkup(createElement(KanjiFigure, { kanji: ROUND.kanji[0] }))
    expect(html.match(/atelier-figure__focus/g)).toHaveLength(3)
    expect(html.match(/atelier-figure__rest/g)).toHaveLength(1)
    const plain = renderToStaticMarkup(createElement(KanjiFigure, { kanji: { ...ROUND.kanji[0], highlight: null } }))
    expect(plain).toContain('atelier-figure--plain')
    expect(plain).not.toContain('atelier-figure__focus')
  })

  const question = (answer) =>
    renderToStaticMarkup(createElement(Question, { round: ROUND, question: ROUND.questions[0], answer, busy: false, failed: false, onChoose: () => {} }))

  it('asks with the shared look: nothing marked before an answer, a live region ready', () => {
    const html = question(undefined)
    expect(html).toContain('Lequel contient 氵 (eau)')
    expect(html).not.toContain('choice--')
    expect(html).toContain('aria-live="polite"')
  })

  it('a wrong choice turns red, the right one green, and says why', () => {
    const why = { char: '池', meaning: 'étang', verdict: 'spot', parts: ROUND.kanji[0].parts }
    const html = question({ id: 'spot-0', choice: '冷', ok: false, answer: '池', why })
    expect(html).toMatch(/choice choice--ko"[^>]*aria-pressed="true"/)
    expect(html).toContain('choice choice--answer')
    expect(html).toContain('氵 eau + 也 aussi (son)')
  })
})

describe('the tricks', () => {
  it('labels the component trick and the kanji story as tricks, never as history', () => {
    const round = { ...ROUND, component: { ...ROUND.component, trick: 'Trois gouttes qui glissent.' } }
    const html = renderToStaticMarkup(createElement(AtelierLesson, { round }))
    expect(html).toContain('Astuce')
    expect(html).toContain('pas son histoire')
    expect(html).toContain('Trois gouttes qui glissent.')
  })

  it('shows my own story instead of Akane’s once written', () => {
    const k = { ...ROUND.kanji[0], story: 'Akane dit ceci.', own_story: null }
    const akane = renderToStaticMarkup(createElement(KanjiStory, { kanji: k }))
    expect(akane).toContain('Akane dit ceci.')
    expect(akane).toContain('Écrire la mienne')
    const mine = renderToStaticMarkup(createElement(KanjiStory, { kanji: { ...k, own_story: 'La mienne.' } }))
    expect(mine).toContain('Mon histoire')
    expect(mine).toContain('La mienne.')
    expect(mine).not.toContain('Akane dit ceci.')
    expect(mine).toContain('Modifier')
  })
})
