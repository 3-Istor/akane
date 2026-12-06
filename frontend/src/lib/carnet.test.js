import { describe, expect, it } from 'vitest'
import enMain from '../i18n/en.js'
import frMain from '../i18n/fr.js'
import part from '../i18n/carnet.js'
import {
  bilanWordHref,
  CODES,
  endLines,
  evidence,
  familyEvidence,
  focusCounts,
  knownFindings,
  percent,
  playable,
  promptKey,
  realReview,
  results,
  seconds,
  UNKNOWNS,
  unknownKeys,
  yesterdayLines,
} from './carnet.js'

// The main dictionaries with the notebook's own part (i18n/carnet.js).
const fr = { ...frMain, ...part.fr }
const en = { ...enMain, ...part.en }
const has = (dict, key) => key in dict || `${key}_one` in dict

describe('evidence', () => {
  it('says the server numbers of each code', () => {
    expect(evidence('leech', { lapses: 4, again: 5 })).toEqual({ key: 'carnet.ev.lapses', vars: { n: 4 } })
    expect(evidence('leech', { lapses: 1, again: 5 })).toEqual({ key: 'carnet.ev.again', vars: { n: 5 } })
    expect(evidence('confused', { wrong: 2, with: [{ jp: '火曜日' }, { jp: '水曜日' }] })).toEqual({
      key: 'carnet.ev.confused',
      vars: { n: 2, with: '火曜日、水曜日' },
    })
    expect(evidence('confused', { wrong: 2, with: [] }).key).toBe('carnet.ev.confusedAlone')
    expect(evidence('looked_up', { n: 3 })).toEqual({ key: 'carnet.ev.looked_up', vars: { n: 3 } })
    expect(evidence('golden', { n: 1 })).toEqual({ key: 'carnet.ev.golden', vars: { n: 1 } })
    expect(evidence('slow', { ms: 9200, usual: 4100 }, 'fr').vars).toEqual({ time: '9,2 s', usual: '4,1 s' })
    expect(evidence('sound_not_kanji', { traces: [{ code: 'reading_wrong', n: 3 }] })).toEqual({ key: 'carnet.ev.sound.reading_wrong', vars: { n: 3 } })
    expect(evidence('sound_not_kanji', { traces: [] }).key).toBe('carnet.ev.sound.plain')
    expect(evidence('weird', {})).toBeNull()
  })

  it('never shows a number the server did not give', () => {
    expect(evidence('looked_up', { n: 'lots' }).vars.n).toBe(0)
    expect(evidence('slow', {}).vars).toEqual({ time: '?', usual: '?' })
  })

  it('says a weak family with its rate and counts', () => {
    expect(familyEvidence({ again_rate: 0.43, reviews: 14, lookups: 2, words: 7 }, 'en')).toEqual({
      key: 'carnet.ev.family',
      vars: { rate: '43%', n: 14, reviews: 14, lookups: 2, words: 7 },
    })
    expect(familyEvidence(null)).toBeNull()
  })

  it('has a text for every key, in French and in English', () => {
    const keys = ['carnet.ev.lapses', 'carnet.ev.again', 'carnet.ev.confused', 'carnet.ev.confusedAlone', 'carnet.ev.looked_up', 'carnet.ev.golden', 'carnet.ev.slow', 'carnet.ev.family', 'carnet.ev.sound.plain']
    for (const trace of ['by_ear', 'reading_looked', 'reading_card', 'reading_wrong', 'writing', 'looked_while_known']) keys.push(`carnet.ev.sound.${trace}`)
    for (const code of CODES) keys.push(`carnet.code.${code}`)
    for (const u of UNKNOWNS) keys.push(`carnet.unknown.${u}`)
    for (const form of ['reading', 'sentence', 'meaning', 'listen']) keys.push(promptKey(form))
    for (const k of ['carnet.y.followed', 'carnet.y.partly', 'carnet.y.notFollowed', 'carnet.y.focus', 'carnet.y.focusAlone', 'carnet.y.noFocusYet', 'carnet.y.storyRead', 'carnet.y.storyNot', 'extra.due.today', 'extra.due.tomorrow', 'extra.due.day'])
      keys.push(k)
    for (const key of keys) {
      expect(has(fr, key), `fr ${key}`).toBe(true)
      expect(has(en, key), `en ${key}`).toBe(true)
    }
  })

  it('never writes the long dash in its texts', () => {
    for (const dict of [fr, en])
      for (const [key, value] of Object.entries(dict)) if (/^(carnet|extra)\./.test(key)) expect(value, key).not.toContain('\u2014')
  })
})

describe('the carnet', () => {
  it('keeps known findings only', () => {
    expect(knownFindings([{ code: 'leech', items: [] }, { code: 'made_up', items: [] }, null]).map((f) => f.code)).toEqual(['leech'])
    expect(knownFindings(undefined)).toEqual([])
  })

  it('counts the focus by state', () => {
    expect(focusCounts([{ state: 'due' }, { state: 'due' }, { state: 'new' }, { state: 'later' }, { state: '?' }])).toEqual({ due: 2, new: 1, later: 1 })
  })

  it('tells yesterday plainly', () => {
    const y = { followed: true, session_done: true, focus: { n: 6, ok: 5 }, others: { n: 40, rate: 0.82 }, story: { read: false }, focus_count: 6 }
    expect(yesterdayLines(y, 'fr')).toEqual([
      { key: 'carnet.y.followed', vars: {} },
      { key: 'carnet.y.focus', vars: { ok: 5, n: 6, others: '82 %' } },
      { key: 'carnet.y.storyNot', vars: {} },
    ])
    expect(yesterdayLines({ followed: false, session_done: false, focus: { n: 0 }, focus_count: 3 })).toEqual([
      { key: 'carnet.y.notFollowed', vars: {} },
      { key: 'carnet.y.noFocusYet', vars: {} },
    ])
    expect(yesterdayLines(null)).toEqual([])
  })

  it('keeps only the known honest lines', () => {
    expect(unknownKeys(['outside', 'made_up', 'few_reviews'])).toEqual(['carnet.unknown.outside', 'carnet.unknown.few_reviews'])
  })

  it('links a word to Mon bilan', () => {
    expect(bilanWordHref('nan-youbi')).toBe('#/bilan/mot/nan-youbi')
  })

  it('formats seconds and percents', () => {
    expect(seconds(4100, 'en')).toBe('4.1 s')
    expect(seconds(null)).toBeNull()
    expect(percent(0.5, 'fr')).toBe('50 %')
  })
})

describe('the petit plus', () => {
  it('says when the real review stays planned', () => {
    expect(realReview('2026-12-03', '2026-12-03')).toEqual({ key: 'extra.due.today', vars: {} })
    expect(realReview('2026-12-01', '2026-12-03').key).toBe('extra.due.today')
    expect(realReview('2026-12-04', '2026-12-03').key).toBe('extra.due.tomorrow')
    expect(realReview('2026-12-10', '2026-12-05', 'fr')).toEqual({ key: 'extra.due.day', vars: { day: 'jeudi' } })
    expect(realReview('2026-12-10', '2026-12-05', 'en').vars.day).toBe('Thursday')
    expect(realReview('2026-12-24', '2026-12-05', 'fr').vars.day).toBe('jeudi 24 décembre')
    expect(realReview(null, '2026-12-05')).toBeNull()
  })

  it('adds up the answers per word and ends with one line each', () => {
    const answers = [
      { item_id: 1, ok: true },
      { item_id: 1, ok: true },
      { item_id: 1, ok: false },
      { item_id: 2, ok: true },
    ]
    expect(results(answers)).toEqual({ 1: { n: 3, ok: 2 }, 2: { n: 1, ok: 1 } })
    const words = [
      { id: 1, jp: '何曜日', due: '2026-12-10' },
      { id: 2, jp: '何時', due: '2026-12-06' },
      { id: 3, jp: '何日', due: '2026-12-06' },
    ]
    const lines = endLines(words, answers, '2026-12-05', 'fr')
    expect(lines.map((l) => [l.word.jp, l.ok, l.n, l.due.key])).toEqual([
      ['何曜日', 2, 3, 'extra.due.day'],
      ['何時', 1, 1, 'extra.due.tomorrow'],
    ])
  })

  it('plays only items it can show', () => {
    const good = { key: 'reading:1', form: 'reading', choices: [{}, {}] }
    expect(playable([good, { ...good, form: 'draw' }, { ...good, choices: [{}] }, null])).toEqual([good])
  })
})
