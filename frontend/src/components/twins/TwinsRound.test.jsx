import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import { t } from '../../i18n/index.js'
import { demoRound } from '../../lib/twins.js'
import TwinsRound from './TwinsRound.jsx'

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
})
