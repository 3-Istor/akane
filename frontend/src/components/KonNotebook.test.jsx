import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import KonNotebook from './KonNotebook.jsx'
import Camp from './Camp.jsx'
import WordFlip from './WordFlip.jsx'
import { matchKit } from './labo/SurvivalDemo.jsx'

const MISTAKE = {
  answer_id: 1,
  kind: 'confusion',
  word: { slug: 'kyou', jp: '今日', meaning_fr: "aujourd'hui" },
  kon_reading: 'こんにち',
  choices: ['きょう', 'こんにち', 'ぎょう'],
  confused_with: { jp: '今日中', meaning_fr: 'x' },
}

describe('KonNotebook', () => {
  it('shows the word, what Kon wrote, his line and the three choices', () => {
    const html = renderToStaticMarkup(createElement(KonNotebook, { mistake: MISTAKE, judge: async () => ({}), doneLabel: 'ok' }))
    expect(html).toContain('今日')
    expect(html).toContain('こんにち')
    expect(html).toContain('Je crois que je l&#x27;ai mélangé avec 今日中')
    for (const c of MISTAKE.choices) expect(html).toContain(`>${c}<`)
    expect(html).toContain('Pas maintenant')
  })
})

describe('WordFlip', () => {
  it('shows the first word, its count, and no reading before the tap', () => {
    const words = [{ slug: 'a', jp: '雨', reading: 'あめ', meaning_fr: 'pluie', why: 'missed' }, { slug: 'b', jp: '本', reading: 'ほん', meaning_fr: 'livre' }]
    const html = renderToStaticMarkup(createElement(WordFlip, { words, doneLabel: 'fin', audio: false }))
    expect(html).toContain('1 sur 2')
    expect(html).toContain('雨')
    expect(html).toContain('À revoir')
    expect(html).not.toContain('あめ')
    expect(html).toContain('Suivant')
  })
})

describe('the expedition', () => {
  it('draws a decorative camp with no text', () => {
    const html = renderToStaticMarkup(createElement(Camp))
    expect(html).toContain('aria-hidden="true"')
    expect(html).not.toMatch(/<text/)
  })

  it('links a demo logbook word by writing or reading', () => {
    expect(matchKit('松明').fr).toBe('torche')
    expect(matchKit('taimatsu').en).toBe('torch')
    expect(matchKit('ゾンビ').reading).toBe('ぞんび')
    expect(matchKit('ねこ')).toBeNull()
    expect(matchKit('  ')).toBeNull()
  })
})
