import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import { setLanguage } from '../i18n/index.js'
import { Entry } from './News.jsx'

const ENTRY = {
  id: 'atelier',
  date: '2026-12-06',
  version: '0.27.0',
  kind: 'a_tester',
  title_fr: "L'atelier des composants",
  text_fr: 'Les kanji appris par leurs parties.',
  link: '#/atelier',
  labo: 'atelier',
  action: null,
  new: true,
}

const html = (props) => renderToStaticMarkup(createElement(Entry, { me: null, flag: null, onFlag: () => {}, ...props }))

describe('Entry', () => {
  it('says its kind in words, marks it new, and offers to try it', () => {
    setLanguage('fr')
    const out = html({ entry: ENTRY })
    expect(out).toContain('À tester')
    expect(out).toContain("Pour toi, c&#x27;est nouveau")
    expect(out).toContain('href="#/atelier"')
    expect(out).toContain('Essayer')
    expect(out).not.toContain('role="switch"')
  })

  it('shows the Labo switch with its state once the account is known', () => {
    const out = html({ entry: ENTRY, flag: { on: true } })
    expect(out).toContain('role="switch"')
    expect(out).toContain('aria-checked="true"')
    expect(out).toContain('activé')
  })

  it('draws no link to a screen this build lacks, and no offer the account does not have', () => {
    const out = html({ entry: { ...ENTRY, new: false, link: '#/nulle-part', labo: null, action: 'level_offer' }, me: { level_offer: false } })
    expect(out).not.toContain('Essayer')
    expect(out).not.toContain('Pour toi')
    expect(out).not.toContain('Indiquer mon vrai niveau')
  })

  it('offers to tell the real level as a button when GET /api/me says level_offer: true', () => {
    const out = html({ entry: { ...ENTRY, link: null, labo: null, action: 'level_offer' }, me: { level_offer: true } })
    expect(out).toContain('Indiquer mon vrai niveau')
    expect(out).toMatch(/<button[^>]*news__try--offer/)
  })
})
