import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { FEATURES } from '../lib/features.js'

describe('Mon bilan on Progress', () => {
  // He could not find it at the bottom of the cards and thought it was never built.
  it('is the first thing under the title, before the stats load', () => {
    const source = readFileSync(new URL('./Progress.jsx', import.meta.url), 'utf8')
    const link = source.indexOf('href="#/bilan"')
    expect(link).toBeGreaterThan(source.indexOf('</header>'))
    expect(link).toBeLessThan(source.indexOf('<Banner'))
    expect(source.indexOf('href="#/bilan"', link + 1)).toBe(-1) // one entry, not two
  })

  it('is linked from its Labo fiche', () => {
    expect(FEATURES.find((f) => f.id === 'bilan')?.href).toBe('#/bilan')
  })
})
