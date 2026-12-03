import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import { setLanguage } from '../i18n/index.js'
import NextSteps from './NextSteps.jsx'

const items = [
  { id: 'jlpt_retest', kind: 'useful', feature: 'jlpt', href: '#/jlpt', vars: { n: 15 } },
  { id: 'try_kanji', kind: 'discover', feature: 'kanji', href: '#/kanji', vars: {} },
  { id: 'scene', kind: 'useful', feature: 'speaking', href: '#/scenes/konbini', vars: { story: 'Au konbini', scene: 'Le konbini' } },
]
const render = (props) => renderToStaticMarkup(createElement(NextSteps, { onDismiss: () => {}, ...props }))

describe('NextSteps', () => {
  it('is a titled board of tags, each a sentence, a link and "Pas aujourd\'hui"', () => {
    const html = render({ items })
    expect(html).toContain('aria-labelledby="ema-title"')
    expect(html).toContain('Et maintenant ?')
    expect(html).toContain('Ton dernier test JLPT date d&#x27;il y a 15 jours')
    expect(html).toContain('href="#/jlpt"')
    expect(html).toContain('À découvrir : Les kanji')
    expect(html).toContain('Essayer')
    expect(html).toContain('Tu as lu « Au konbini » : joue la scène « Le konbini ».')
    expect(html.match(/Pas aujourd&#x27;hui<\/button>/g)).toHaveLength(3)
    expect(html).toContain('aria-label="Pas aujourd&#x27;hui : Essayer"')
    expect(html).toContain('role="status"')
  })

  it('speaks English', () => {
    setLanguage('en')
    const html = render({ items })
    expect(html).toContain('What next?')
    expect(html).toContain('To discover: ')
    expect(html).toContain('Try it')
    expect(html).toContain('Not today')
  })

  it('says "Pas ce soir" on the evening vigil', () => {
    setLanguage('fr')
    const vigil = [{ id: 'vigil', kind: 'useful', feature: 'vigil', href: '#/veillee', vars: { n: 4 } }]
    const html = render({ items: vigil })
    expect(html).toContain('Pas ce soir</button>')
    expect(html).toContain('aria-label="Pas ce soir : Ouvrir la veillée"')
    expect(html).not.toContain('Pas aujourd&#x27;hui</button>')
    setLanguage('en')
    const en = render({ items: vigil })
    expect(en).toContain('Not tonight</button>')
    expect(en).toContain('aria-label="Not tonight: ')
    setLanguage('fr')
  })

  it('draws nothing without a suggestion it knows', () => {
    expect(render({ items: [] })).toBe('')
    expect(render({ items: [{ id: 'teleport', kind: 'useful', feature: 'x', href: '#/x', vars: {} }] })).toBe('')
  })
})
