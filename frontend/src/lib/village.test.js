import { beforeEach, describe, expect, it } from 'vitest'
import en from '../i18n/en.js'
import fr from '../i18n/fr.js'
import { setLanguage } from '../i18n/index.js'
import {
  activityText, ideaScreen, IDEA_CATEGORIES, IDEA_MOODS, IDEA_STATUSES, KEEP, lastId, mergeMessages, publicName,
  REACTIONS, reactionRow, since, standingSpots, STICKERS,
} from './village.js'

beforeEach(() => setLanguage('fr'))

describe('catalogues', () => {
  it('give every sticker, reaction, status, category and mood a name in both languages', () => {
    const keys = [
      ...STICKERS.map((s) => `sticker.${s}`),
      ...REACTIONS.map((r) => `reaction.${r.id}`),
      ...IDEA_STATUSES.map((s) => `ideas.status.${s}`),
      ...IDEA_CATEGORIES.map((c) => `ideas.category.${c}`),
      ...IDEA_MOODS.map((m) => `ideas.mood.${m.id}`),
    ]
    for (const key of keys) {
      expect(fr, key).toHaveProperty([key])
      expect(en, key).toHaveProperty([key])
    }
  })

  it('has 21 stickers, and every word reaction is a sticker', () => {
    expect(STICKERS).toHaveLength(21)
    expect(new Set(STICKERS).size).toBe(21)
    for (const r of REACTIONS) if (r.sticker) expect(STICKERS).toContain(r.sticker)
  })
})

describe('publicName', () => {
  it('uses the name, else a neutral one', () => {
    expect(publicName({ id: 3, name: 'Ana' })).toBe('Ana')
    expect(publicName({ id: 3, name: null })).toBe('Voyageur·se n°3')
  })
})

describe('mergeMessages', () => {
  it('adds new messages in order, drops the deleted ones and keeps no duplicate', () => {
    const now = [{ id: 1 }, { id: 2 }]
    expect(mergeMessages(now, { messages: [{ id: 3 }, { id: 2, body: 'x' }], deleted: [1] })).toEqual([
      { id: 2, body: 'x' },
      { id: 3 },
    ])
  })

  it('keeps the latest ones only', () => {
    const many = Array.from({ length: KEEP + 5 }, (_, i) => ({ id: i + 1 }))
    const out = mergeMessages([], { messages: many })
    expect(out).toHaveLength(KEEP)
    expect(out[0].id).toBe(6)
    expect(lastId(out)).toBe(KEEP + 5)
    expect(lastId([])).toBe(0)
  })
})

describe('since', () => {
  const now = new Date(2026, 11, 2, 15, 0)
  it('says how long ago, then the date', () => {
    expect(since(new Date(2026, 11, 2, 14, 59, 30).toISOString(), now)).toBe("à l'instant")
    expect(since(new Date(2026, 11, 2, 14, 55).toISOString(), now)).toBe('il y a 5 min')
    expect(since(new Date(2026, 11, 2, 12, 0).toISOString(), now)).toBe('il y a 3 h')
    expect(since(new Date(2026, 11, 1, 23, 0).toISOString(), now)).toBe('hier')
    expect(since(new Date(2026, 10, 29, 9, 0).toISOString(), now)).toBe('il y a 3 jours')
    expect(since(new Date(2026, 10, 20, 9, 0).toISOString(), now)).toBe('20 novembre')
    setLanguage('en')
    expect(since(new Date(2026, 11, 2, 14, 55).toISOString(), now)).toBe('5 min ago')
  })
})

describe('activityText', () => {
  it('says what was done', () => {
    expect(activityText({ kind: 'story', story: { title_jp: '雪の東京' } })).toBe('a lu 雪の東京')
    expect(activityText({ kind: 'achievement', achievement: { title_fr: 'Première séance' } })).toBe(
      'a obtenu le sceau « Première séance »',
    )
    expect(activityText({ kind: 'session' })).toBe('a fini sa séance du jour')
  })
})

describe('reactionRow', () => {
  it('lists every reaction with its count and whether it is mine', () => {
    const row = reactionRow([{ reaction: 'clap', count: 2, mine: true }])
    expect(row.map((r) => r.id)).toEqual(REACTIONS.map((r) => r.id))
    expect(row.find((r) => r.id === 'clap')).toMatchObject({ count: 2, mine: true, emoji: '👏' })
    expect(row.find((r) => r.id === 'sugoi')).toMatchObject({ count: 0, mine: false })
  })
})

describe('standingSpots', () => {
  it('puts up to eight learners on two rows inside the scene', () => {
    expect(standingSpots(0)).toEqual([])
    expect(standingSpots(3)).toHaveLength(3)
    const spots = standingSpots(12)
    expect(spots).toHaveLength(8)
    for (const s of spots) {
      expect(s.left).toBeGreaterThan(5)
      expect(s.left).toBeLessThan(95)
    }
    // Nobody in front stands right before someone at the back.
    const backs = spots.filter((s) => s.z === 1).map((s) => s.left)
    for (const f of spots.filter((s) => s.z === 2)) for (const b of backs) expect(Math.abs(f.left - b)).toBeGreaterThan(8)
  })
})

describe('ideaScreen', () => {
  it('reads where the learner came from, safely', () => {
    expect(ideaScreen('#/village/idees?from=labo')).toBe('labo')
    expect(ideaScreen('#/village/idees')).toBe('village')
    expect(ideaScreen('#/village/idees?from=<script>')).toBe('village')
  })
})
