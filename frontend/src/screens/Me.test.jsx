import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { FEATURES } from '../lib/features.js'

describe('Mon bilan on Moi', () => {
  // He could not find it at the bottom of the cards and thought it was never built: it is the first entry of Moi,
  // right under the summary, and the only one.
  it('is the first entry, once', () => {
    const source = readFileSync(new URL('./Me.jsx', import.meta.url), 'utf8')
    const entries = source.slice(source.indexOf('const ENTRIES = ['))
    const first = entries.indexOf("href: '#")
    expect(entries.slice(first, first + 20)).toContain("'#/bilan'")
    expect(source.split("'#/bilan'").length - 1).toBe(1)
  })

  it('gathers the profile, the village, Réglages, Expériences and the admin screen', () => {
    const source = readFileSync(new URL('./Me.jsx', import.meta.url), 'utf8')
    for (const href of ['#/profil', '#/village', '#/moi/reglages', '#/moi/experiences', '#/moi/admin']) expect(source).toContain(`'${href}'`)
  })

  it('is linked from its Labo fiche', () => {
    expect(FEATURES.find((f) => f.id === 'bilan')?.href).toBe('#/bilan')
  })
})
