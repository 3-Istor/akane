import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { parsePath } from '../router.js'
import { ACTIONS, actionFor, byVersion, formatNewsDay, KINDS } from './news.js'

const here = dirname(fileURLToPath(import.meta.url))
const NEWS = JSON.parse(readFileSync(join(here, '../../../backend/content/news.json'), 'utf8'))
const NEWS_PY = readFileSync(join(here, '../../../backend/app/content/news.py'), 'utf8')

describe('news.json', () => {
  it('links only to screens this app has', () => {
    for (const e of NEWS.entries.filter((x) => x.link)) {
      expect([e.id, parsePath(e.link).name]).not.toEqual([e.id, 'notFound'])
    }
  })

  it('uses the kinds and actions the server checks', () => {
    for (const e of NEWS.entries) expect(KINDS).toContain(e.kind)
    for (const id of Object.keys(ACTIONS)) expect(NEWS_PY).toContain(`"${id}"`)
  })
})

describe('byVersion', () => {
  it('groups consecutive entries of one version, dated by the first', () => {
    const blocks = byVersion([
      { id: 'a', version: '0.29.0', date: '2026-12-07' },
      { id: 'b', version: '0.29.0', date: '2026-12-06' },
      { id: 'c', version: '0.28.0', date: '2026-12-06' },
    ])
    expect(blocks.map((b) => [b.version, b.date, b.entries.map((e) => e.id)])).toEqual([
      ['0.29.0', '2026-12-07', ['a', 'b']],
      ['0.28.0', '2026-12-06', ['c']],
    ])
    expect(byVersion(undefined)).toEqual([])
  })
})

describe('formatNewsDay', () => {
  it('reads a calendar day in each language', () => {
    expect(formatNewsDay('2026-12-06', 'fr')).toBe('6 décembre')
    expect(formatNewsDay('2026-12-06', 'en')).toBe('6 December')
    expect(formatNewsDay('nope', 'fr')).toBe('nope')
  })
})

describe('actionFor', () => {
  const entry = { action: 'level_offer' }
  const named = (name) => () => name
  it('draws level_offer only when GET /api/me offers it and its own screen exists', () => {
    expect(actionFor(entry, { level_offer: true }, named('bienvenue'))?.href).toBe('#/bienvenue')
    expect(actionFor(entry, { level_offer: false }, named('bienvenue'))).toBeNull()
    expect(actionFor(entry, { level_offer: 'accepted' }, named('bienvenue'))).toBeNull()
    expect(actionFor(entry, {}, named('bienvenue'))).toBeNull()
    expect(actionFor(entry, null, named('bienvenue'))).toBeNull()
    expect(actionFor(entry, { level_offer: true }, named('notFound'))).toBeNull()
    expect(actionFor(entry, { level_offer: true }, named('home'))).toBeNull()
    expect(actionFor(entry, { level_offer: true })).toBeNull()
  })
  it("stays hidden with this build's router until a route named bienvenue lands", () => {
    const name = (href) => parsePath(href).name
    if (name('#/bienvenue') !== 'bienvenue') expect(actionFor(entry, { level_offer: true }, name)).toBeNull()
    else expect(actionFor(entry, { level_offer: true }, name)).not.toBeNull()
  })
  it('ignores an unknown action or none', () => {
    expect(actionFor({ action: 'nope' }, { level_offer: true }, named('bienvenue'))).toBeNull()
    expect(actionFor({ action: 'toString' }, { level_offer: true }, named('bienvenue'))).toBeNull()
    expect(actionFor({}, { level_offer: true }, named('bienvenue'))).toBeNull()
  })
})
