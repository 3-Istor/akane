import { describe, expect, it } from 'vitest'
import { demoHint, flagsOf, percent, readVotes, saveVotes, tooFewDays, topEvents, voteRows, withoutLongVowels } from './labo.js'

function memoryStorage() {
  const data = new Map()
  return { getItem: (k) => (data.has(k) ? data.get(k) : null), setItem: (k, v) => data.set(k, String(v)) }
}

describe('votes', () => {
  it('are saved and read back, unknown values dropped', () => {
    const storage = memoryStorage()
    saveVotes({ golden: 'like', hint: 'bof' }, storage)
    expect(readVotes(storage)).toEqual({ golden: 'like', hint: 'bof' })
    storage.setItem('akane.lab.votes', '{"golden":"meh","hint":"like"}')
    expect(readVotes(storage)).toEqual({ hint: 'like' })
  })

  it('survive a broken or blocked storage', () => {
    const storage = memoryStorage()
    storage.setItem('akane.lab.votes', '{oops')
    expect(readVotes(storage)).toEqual({})
    const blocked = {
      getItem: () => {
        throw new Error('denied')
      },
      setItem: () => {
        throw new Error('denied')
      },
    }
    expect(readVotes(blocked)).toEqual({})
    expect(() => saveVotes({ golden: 'like' }, blocked)).not.toThrow()
  })
})

describe('flagsOf', () => {
  it('turns the test switches on by default', () => {
    const on = { golden: true, hint: true, jlpt: true, furigana_fade: true, story_quiz: true, mystery: true, ear_dojo: true }
    Object.assign(on, { kon_learns: true, vigil: true, survival: true, night_plan: true, kanji: true })
    Object.assign(on, { writing: true })
    on.twins = true
    Object.assign(on, { kon_learns: true, vigil: true, survival: true, night_plan: true, kanji: true, speaking: true, monde: true })
    Object.assign(on, { kon_notebook: true, kon_extra: true, episodes: true })
    on.atelier = true
    expect(flagsOf(null)).toEqual(on)
    expect(flagsOf({ display_name: 'A' })).toEqual(on)
    expect(flagsOf({ flags: { golden: false, mystery: false } })).toEqual({ ...on, golden: false, mystery: false })
  })
})

describe('demoHint', () => {
  it('names each kind of slip, in the server order', () => {
    expect(demoHint('きって', 'きて')).toBe('small_tsu')
    expect(demoHint('きて', 'きって')).toBe('small_tsu')
    expect(demoHint('ときょ', 'とうきょう')).toBe('long_vowel')
    expect(demoHint('かかみ', 'かがみ')).toBe('dakuten')
    expect(demoHint('きよう', 'きょう')).toBe('small_kana')
    expect(demoHint('ほ', 'ほん')).toBe('final_n')
    expect(demoHint('きた', 'きて')).toBe('one_kana')
    expect(demoHint('kiてx', 'きて')).toBe('romaji')
  })

  it('gives nothing for a right answer or an unrelated one', () => {
    expect(demoHint('きて', 'きて')).toBeNull()
    expect(demoHint('kite', 'きて')).toBeNull()
    expect(demoHint('やま', 'かわ')).toBeNull()
    expect(demoHint('', 'きて')).toBeNull()
  })

  it('drops long vowels but keeps the small っ', () => {
    expect(withoutLongVowels('とうきょう')).toBe('ときょ')
    expect(withoutLongVowels('がっこう')).toBe('がっこ')
  })
})

describe('admin usage helpers', () => {
  it('formats a retention, or nothing', () => {
    expect(percent(0.873)).toBe('87 %')
    expect(percent(0.873, 'en')).toBe('87%')
    expect(percent(null)).toBeNull()
  })

  it('keeps the top events', () => {
    expect(topEvents({ screen_view: 40, 'lab_try:golden': 3, audio_play: 12, lab_open: 0 }, 2)).toEqual([
      { key: 'screen_view', name: 'screen_view', feature: null, count: 40 },
      { key: 'audio_play', name: 'audio_play', feature: null, count: 12 },
    ])
    expect(topEvents({ 'lab_try:golden': 3 })[0]).toMatchObject({ name: 'lab_try', feature: 'golden' })
    expect(topEvents(undefined)).toEqual([])
  })

  it('orders votes by how many there are', () => {
    expect(voteRows({ hint: { like: 1, bof: 0 }, golden: { like: 2, bof: 1 } })).toEqual([
      { feature: 'golden', like: 2, bof: 1 },
      { feature: 'hint', like: 1, bof: 0 },
    ])
  })

  it('says when there are too few days to conclude', () => {
    expect(tooFewDays({ active_days: 3 })).toBe(true)
    expect(tooFewDays({ active_days: 7 })).toBe(false)
  })
})

describe('the field measures in the dashboard', () => {
  it('never count as a use', () => {
    expect(topEvents({ perf: 90, audio_play: 2 }, 3).map((e) => e.key)).toEqual(['audio_play'])
  })
})
