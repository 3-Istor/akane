import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import laboTexts from '../../i18n/labo.js'
import { addTexts, t } from '../../i18n/index.js'
import { demoRound } from '../../lib/twins.js'
import TwinsRound, { TwinsChoices } from './TwinsRound.jsx'

addTexts(laboTexts) // the Labo demo's round (demoRound), whose texts come with the Labo

describe('TwinsRound', () => {
  it('opens on the contrast card: shared part dimmed, the key kanji and its keyword, the hook', () => {
    const html = renderToStaticMarkup(
      createElement(TwinsRound, { round: demoRound(t), submit: async () => ({}), onLater: () => {}, audio: false }),
    )
    expect(html).toContain('twins-char twins-char--key">朝<')
    expect(html).toContain('twins-char twins-char--shared">飯<')
    expect(html).toContain('matin')
    expect(html).toContain('le premier kanji dit quand')
    expect(html).toContain('Je les départage')
    expect(html).toContain('Plus tard')
    expect(html).not.toContain('twins-choice') // no question before the tap
  })

  const question = {
    kind: 'meaning',
    target: 'hirugohan',
    prompt: 'déjeuner',
    choices: [
      { slug: 'asagohan', label: '朝ご飯', jp: true },
      { slug: 'hirugohan', label: '昼ご飯', jp: true },
      { slug: 'bangohan', label: '晩ご飯', jp: true },
    ],
  }
  const target = { jp: '昼ご飯', reading: 'ひるごはん', meaning: 'déjeuner' }
  const choices = (chosen) =>
    renderToStaticMarkup(createElement(TwinsChoices, { question, chosen, target, onChoose: () => {} }))

  it('uses the shared right and wrong look: nothing before an answer, an empty live region ready', () => {
    const html = choices(null)
    expect(html).not.toContain('choice--')
    expect(html).toContain('aria-live="polite"')
  })

  it('a wrong choice turns red with a cross, the right one green with a check, and a sentence says it', () => {
    const html = choices('asagohan')
    expect(html).toMatch(/choice choice--ko"[^>]*aria-pressed="true"/)
    expect(html).toContain('choice choice--answer')
    expect(html).toContain('choice choice--rest')
    expect(html).toContain('choice__mark--ko')
    expect(html).toContain('choice__mark--answer')
    expect(html).toContain('Pas tout à fait')
    expect(html).toContain('昼ご飯 se lit ひるごはん')
    expect(html).toContain('déjeuner')
  })

  it('a right choice turns green with a check and says so', () => {
    const html = choices('hirugohan')
    expect(html).toContain('choice choice--ok')
    expect(html).toContain('choice__mark--ok')
    expect(html).toContain('Juste')
    expect(html).not.toContain('choice--ko')
  })
})
