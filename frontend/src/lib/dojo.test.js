import { describe, expect, it } from 'vitest'
import {
  buildRound,
  commonVoices,
  contrastLines,
  demoCatalogue,
  dojoUrl,
  loadIndex,
  morae,
  pitchMarks,
  readyPairs,
  roundSummary,
  sourceFor,
  toResult,
  weightsFrom,
} from './dojo.js'

const WORDS = [
  { slug: 'yuki', jp: '雪', reading: 'ゆき', meaning: 'neige', accent: null, audio_slug: 'yuki' },
  { slug: 'yuuki', jp: '勇気', reading: 'ゆうき', meaning: 'courage', accent: null, audio_slug: null },
  { slug: 'ie', jp: '家', reading: 'いえ', meaning: 'maison', accent: null, audio_slug: 'ie' },
  { slug: 'iie', jp: 'いいえ', reading: 'いいえ', meaning: 'non', accent: null, audio_slug: 'iie' },
  { slug: 'kin', jp: '金', reading: 'きん', meaning: 'or', accent: null, audio_slug: null },
  { slug: 'gin', jp: '銀', reading: 'ぎん', meaning: 'argent', accent: null, audio_slug: null },
  { slug: 'hashi-pont', jp: '橋', reading: 'はし', meaning: 'pont', accent: 2, audio_slug: null },
  { slug: 'hashi-baguettes', jp: '箸', reading: 'はし', meaning: 'baguettes', accent: 1, audio_slug: null },
]
const PAIRS = [
  { id: 'yuki-yuuki', contrast: 'long_vowel', words: ['yuki', 'yuuki'] },
  { id: 'ie-iie', contrast: 'long_vowel', words: ['ie', 'iie'] },
  { id: 'kin-gin', contrast: 'voicing', words: ['kin', 'gin'] },
  { id: 'hashi-pont-hashi-baguettes', contrast: 'pitch', words: ['hashi-pont', 'hashi-baguettes'] },
]
const CATALOGUE = { contrasts: ['long_vowel', 'voicing', 'pitch'], words: WORDS, pairs: PAIRS }
const INDEX = {
  version: 1,
  voices: [
    { id: 'metan', name: '四国めたん', credit: 'VOICEVOX:四国めたん' },
    { id: 'zundamon', name: 'ずんだもん', credit: 'VOICEVOX:ずんだもん' },
    { id: 'akashi', name: '雀松朱司', credit: 'VOICEVOX:雀松朱司' },
  ],
  words: {
    yuki: ['metan', 'zundamon', 'akashi'],
    yuuki: ['metan', 'zundamon', 'akashi'],
    kin: ['metan', 'zundamon'],
    gin: ['zundamon'],
    ie: ['metan'],
  },
}

// A seeded generator so rounds are reproducible.
function seeded(seed = 1) {
  let s = (seed * 7919) % 2147483647
  for (let i = 0; i < 5; i += 1) s = (s * 16807) % 2147483647 // warm up: small seeds start near 0
  return () => {
    s = (s * 16807) % 2147483647
    return (s - 1) / 2147483646
  }
}

describe('morae and pitch marks', () => {
  it('split kana into morae', () => {
    expect(morae('きょう')).toEqual(['きょ', 'う'])
    expect(morae('がっこう')).toEqual(['が', 'っ', 'こ', 'う'])
  })

  it('draw the Tokyo pitch: low first mora unless the accent is on it', () => {
    expect(pitchMarks('はし', 1)).toBe('は↘し')
    expect(pitchMarks('はし', 2)).toBe('は↗し↘')
    expect(pitchMarks('あめ', 0)).toBe('あ↗め')
    expect(pitchMarks('あつい', 2)).toBe('あ↗つ↘い')
    expect(pitchMarks('かえる', 0)).toBe('か↗える')
    expect(pitchMarks('ゆき', null)).toBe(null)
  })
})

describe('index', () => {
  it('loads the index, and says null when it is missing or the SPA page answers', async () => {
    const json = (body, type = 'application/json') => async () => ({
      ok: true,
      headers: { get: () => type },
      json: async () => body,
    })
    expect(await loadIndex(json(INDEX))).toEqual(INDEX)
    expect(await loadIndex(json('<html>', 'text/html'))).toBe(null)
    expect(await loadIndex(async () => ({ ok: false, headers: { get: () => '' } }))).toBe(null)
    expect(await loadIndex(async () => { throw new Error('offline') })).toBe(null)
    expect(await loadIndex(json({ version: 1, voices: [], words: {} }))).toBe(null)
  })

  it('finds the voices common to every word of a pair, and the ready pairs', () => {
    expect(commonVoices(PAIRS[0], INDEX)).toEqual(['metan', 'zundamon', 'akashi'])
    expect(commonVoices(PAIRS[2], INDEX)).toEqual(['zundamon'])
    expect(commonVoices(PAIRS[1], INDEX)).toEqual([])
    expect(readyPairs(PAIRS, INDEX).map((p) => p.id)).toEqual(['yuki-yuuki', 'kin-gin'])
    expect(readyPairs(PAIRS, null)).toEqual([])
  })

  it('builds urls: the dojo voices, or the single-voice word audio for the demo', () => {
    expect(dojoUrl('metan', 'hashi-pont')).toBe('/audio/dojo/metan/hashi-pont.m4a')
    const word = WORDS[0]
    expect(sourceFor(word, 'zundamon')).toBe('/audio/dojo/zundamon/yuki.m4a')
    expect(sourceFor(word, 'demo')).toBe('/audio/words/yuki.m4a')
  })
})

describe('demo', () => {
  it('keeps the pairs whose words all have single-voice audio, never a pitch pair', () => {
    const demo = demoCatalogue(CATALOGUE)
    expect(demo.pairs.map((p) => p.id)).toEqual(['ie-iie'])
    expect(demo.index.voices).toEqual([{ id: 'demo', name: '四国めたん', credit: 'VOICEVOX:四国めたん' }])
    expect(demo.index.words).toEqual({ ie: ['demo'], iie: ['demo'] })
  })
})

describe('buildRound', () => {
  const ready = readyPairs(PAIRS, INDEX)

  it('makes 12 trials over the ready pairs, every fourth one an odd-one-out', () => {
    const round = buildRound({ pairs: ready, index: INDEX, rng: seeded(3) })
    expect(round).toHaveLength(12)
    round.forEach((trial, i) => {
      expect(trial.kind).toBe(i % 4 === 3 ? 'odd' : 'pick')
      expect(ready).toContain(trial.pair)
      expect(trial.pair.words).toContain(trial.target)
    })
  })

  it('never says the same pair or, when it can, the same voice twice in a row', () => {
    for (let seed = 1; seed < 20; seed += 1) {
      const round = buildRound({ pairs: ready, index: INDEX, rng: seeded(seed) })
      for (let i = 1; i < round.length; i += 1) {
        expect(round[i].pair.id).not.toBe(round[i - 1].pair.id)
        if (round[i].kind === 'pick' && round[i - 1].kind === 'pick' && commonVoices(round[i].pair, INDEX).length > 1) {
          expect(round[i].voice).not.toBe(round[i - 1].voice)
        }
      }
    }
  })

  it('gives an odd-one-out three sounds: twice one word, once the odd one, in different voices when it can', () => {
    const round = buildRound({ pairs: [ready[0], ready[1]], index: INDEX, rng: seeded(5) })
    const odd = round.filter((x) => x.kind === 'odd')
    expect(odd.length).toBe(3)
    for (const trial of odd) {
      expect(trial.slots).toHaveLength(3)
      expect(trial.slots.filter((s) => s.slug === trial.target)).toHaveLength(1)
      const others = trial.slots.filter((s) => s.slug !== trial.target)
      expect(others[0].slug).toBe(others[1].slug)
      if (trial.pair.id === 'yuki-yuuki') expect(new Set(trial.slots.map((s) => s.voice)).size).toBe(3)
    }
  })

  it('asks more often about the contrasts heard least well', () => {
    const many = { ...INDEX, words: { ...INDEX.words, gin: ['metan', 'zundamon'], iie: ['metan'] } }
    const pairs = readyPairs(PAIRS, many) // two long-vowel pairs, one voicing pair
    const first = (weights) => {
      let voicing = 0
      for (let seed = 1; seed < 400; seed += 1) {
        const [trial] = buildRound({ pairs, index: many, rng: seeded(seed), size: 1, weights })
        voicing += trial.pair.contrast === 'voicing' ? 1 : 0
      }
      return voicing / 399
    }
    const even = first({})
    expect(even).toBeGreaterThan(0.4) // each contrast weighs the same: one in two, not one in three
    expect(even).toBeLessThan(0.6)
    expect(first({ voicing: 3, long_vowel: 1 })).toBeGreaterThan(0.65) // about three in four
    expect(weightsFrom({ contrasts: [
      { contrast: 'voicing', week: { trials: 4, correct: 1 }, total: { trials: 4, correct: 1 } },
      { contrast: 'pitch', week: { trials: 0, correct: 0 }, total: { trials: 0, correct: 0 } },
    ] })).toEqual({ voicing: 1.75, pitch: 1.5 })
  })

  it('makes no round without a ready pair', () => {
    expect(buildRound({ pairs: [], index: INDEX })).toEqual([])
  })
})

describe('results', () => {
  it('turn a choice into what the server stores', () => {
    const pick = { pair: PAIRS[0], kind: 'pick', target: 'yuki', voice: 'metan' }
    expect(toResult(pick, 'yuuki')).toEqual({ pair_id: 'yuki-yuuki', kind: 'pick', voice: 'metan', target: 'yuki', answer: 'yuuki', correct: false })
    const odd = { pair: PAIRS[0], kind: 'odd', target: 'yuuki', voice: 'zundamon', slots: [
      { slug: 'yuki', voice: 'metan' }, { slug: 'yuuki', voice: 'zundamon' }, { slug: 'yuki', voice: 'akashi' }] }
    expect(toResult(odd, 1)).toMatchObject({ answer: 'yuuki', correct: true })
    expect(toResult(odd, 2)).toMatchObject({ answer: 'yuki', correct: false })
    expect(toResult({ ...pick, voice: 'demo' }, 'yuki').voice).toBe(null)
  })

  it('sum a round per contrast, in the order of the contrasts', () => {
    const results = [
      { pair_id: 'kin-gin', correct: true },
      { pair_id: 'yuki-yuuki', correct: false },
      { pair_id: 'yuki-yuuki', correct: true },
    ]
    expect(roundSummary(results, PAIRS, ['long_vowel', 'voicing', 'pitch'])).toEqual([
      { contrast: 'long_vowel', trials: 2, correct: 1 },
      { contrast: 'voicing', trials: 1, correct: 1 },
    ])
  })

  it('give a gentle line per contrast: this week, else last week, else nothing yet', () => {
    const progress = {
      contrasts: [
        { contrast: 'long_vowel', week: { trials: 11, correct: 9 }, last_week: { trials: 0, correct: 0 }, total: { trials: 11, correct: 9 } },
        { contrast: 'voicing', week: { trials: 0, correct: 0 }, last_week: { trials: 4, correct: 3 }, total: { trials: 4, correct: 3 } },
        { contrast: 'pitch', week: { trials: 0, correct: 0 }, last_week: { trials: 0, correct: 0 }, total: { trials: 0, correct: 0 } },
      ],
    }
    expect(contrastLines(progress)).toEqual([
      { contrast: 'long_vowel', when: 'week', ratio: 9 / 11, trials: 11 },
      { contrast: 'voicing', when: 'lastWeek', ratio: 0.75, trials: 4 },
      { contrast: 'pitch', when: null, ratio: null, trials: 0 },
    ])
    expect(contrastLines(null)).toEqual([])
  })
})
