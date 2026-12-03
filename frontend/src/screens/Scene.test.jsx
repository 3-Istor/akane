import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import { setLanguage } from '../i18n/index.js'
import { ClaudeLinks, Feedback, Tiles } from './Scene.jsx'
import { SceneSuggestion } from './Scenes.jsx'

const TASK = {
  id: 'combien',
  answers: [
    [{ t: '二人', r: 'ふたり' }, { t: 'です' }, { t: '。' }],
    [{ t: '二人', r: 'ふたり' }, { t: 'で' }, { t: 'お願いします', r: 'おねがいします' }, { t: '。' }],
  ],
  distractors: [{ t: '三人', r: 'さんにん' }, { t: 'ます' }],
  note: 'Pour les personnes : 一人, 二人.',
}

describe('Tiles', () => {
  it('offer the words of the model and the distractors as buttons, with furigana, and no punctuation', () => {
    setLanguage('fr')
    const html = renderToStaticMarkup(createElement(Tiles, { task: TASK, onCheck: () => {} }))
    for (const w of ['二人', 'です', '三人', 'ます']) expect(html).toContain(`aria-label="Ajouter ${w}"`)
    expect(html).toContain('<rt>ふたり</rt>')
    expect(html).not.toContain('Ajouter 。')
    expect(html).toContain('Vérifier')
  })
})

describe('Feedback', () => {
  it('shows the model, the other accepted answers and the note when wrong', () => {
    const html = renderToStaticMarkup(
      createElement(Feedback, { task: TASK, result: { verdict: 'wrong', index: -1, slip: null, given: true } }),
    )
    expect(html).toContain('Pas tout à fait.')
    expect(html).toContain('scene-feedback--no')
    expect(html).toContain('choice-verdict--ko')
    expect(html).toContain('choice__mark--ko')
    expect(html).toContain('Aussi correct')
    expect(html).toContain('お願いします')
    expect(html).toContain('Pour les personnes')
  })

  it('is green with the slip for a close answer', () => {
    const html = renderToStaticMarkup(
      createElement(Feedback, { task: TASK, result: { verdict: 'close', index: 0, slip: 'particle', given: true } }),
    )
    expect(html).toContain('scene-feedback--ok')
    expect(html).toContain('choice-verdict--ok')
    expect(html).toContain('La particule s’écrit は')
  })
})

describe('SceneSuggestion', () => {
  it('names the story read and links to its scene', () => {
    const html = renderToStaticMarkup(
      createElement(SceneSuggestion, {
        suggestion: { scene: 'restaurant-entrer', title: 'Entrer au restaurant', story_slug: 'x', story_title: 'Des ramen' },
      }),
    )
    expect(html).toContain('href="#/scenes/restaurant-entrer"')
    expect(html).toContain('Tu as lu « Des ramen » : et si tu le disais toi-même ?')
    expect(renderToStaticMarkup(createElement(SceneSuggestion, { suggestion: null }))).toBe('')
  })
})

describe('ClaudeLinks', () => {
  it('shows the text, open, before the links that send it', () => {
    setLanguage('fr')
    const data = {
      prompt: 'Joue une petite scène avec moi.',
      web_url: 'https://claude.ai/new?q=Joue%20une',
      app_url: 'claude://claude.ai/new?q=Joue%20une',
      words: 3,
    }
    const html = renderToStaticMarkup(createElement(ClaudeLinks, { data }))
    expect(html).toMatch(/<details[^>]* open=""/)
    expect(html.indexOf('Joue une petite scène')).toBeLessThan(html.indexOf('Ouvrir dans Claude'))
    expect(html).toContain('href="claude://claude.ai/new?q=Joue%20une"')
    expect(html).toContain('Copier le texte')
  })
})
