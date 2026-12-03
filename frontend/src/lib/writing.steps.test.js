import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import {
  defaultInput,
  INPUTS,
  judge,
  planSteps,
  ratingCap,
  readInput,
  recallChars,
  recordsMisses,
  saveInput,
  SHADOW_CAP,
  suggestedRating,
  TOP_KANA,
  TOP_KANJI,
  TOPS,
  WRITING_STEPS,
} from './writing.js'

// Écrire, pas à pas (docs/superpowers/specs/2026-12-03-ecrire-progressif-design.md).

describe('the steps of a written item', () => {
  it('trace a new word over its shadow three times, then write it twice from memory', () => {
    expect(planSteps('new', 'word')).toEqual(['trace', 'trace', 'trace', 'recall', 'recall'])
  })

  it('write a word being learnt or in review once, from memory', () => {
    expect(planSteps('learning', 'word')).toEqual(['recall'])
    expect(planSteps('review', 'word')).toEqual(['recall'])
  })

  it('copy a new sentence once before writing it from memory', () => {
    expect(planSteps('new', 'sentence')).toEqual(['trace', 'recall'])
    expect(planSteps('review', 'sentence')).toEqual(['recall'])
  })

  it('always end with at least one step from memory, even for an unknown stage', () => {
    for (const kind of Object.keys(WRITING_STEPS)) {
      for (const stage of ['new', 'learning', 'review']) expect(planSteps(stage, kind).at(-1)).toBe('recall')
    }
    expect(planSteps('weird')).toEqual(['recall'])
  })
})

describe('the malus of the shadow', () => {
  it('leaves every rating without the shadow', () => {
    for (const stage of ['new', 'learning', 'review']) expect(ratingCap(stage, false)).toBe(4)
  })

  it('caps at Hard while learning, at Again in review (as the server)', () => {
    expect(ratingCap('new', true)).toBe(2)
    expect(ratingCap('learning', true)).toBe(2)
    expect(ratingCap('review', true)).toBe(1)
    expect(SHADOW_CAP).toEqual({ new: 2, learning: 2, review: 1 })
  })

  it('suggests Good when all was right the first time, Again otherwise, never above the cap', () => {
    expect(suggestedRating([{ char: '夜', ok: true }])).toBe(3)
    expect(suggestedRating([{ char: '夜', ok: true }, { char: '雨', ok: false }])).toBe(1)
    expect(suggestedRating([])).toBe(1)
    expect(suggestedRating([{ char: '夜', ok: true }], 2)).toBe(2)
    expect(suggestedRating([{ char: '夜', ok: true }], 1)).toBe(1)
  })

  it('records misses only from memory and without the shadow', () => {
    expect(recordsMisses('recall', false)).toBe(true)
    expect(recordsMisses('recall', true)).toBe(false)
    expect(recordsMisses('trace', false)).toBe(false)
  })

  // Prod: writing "done" three times, no missed kanji recorded. A square left empty, or not yet right when the shadow
  // is shown, is a miss from memory; only the squares Akane cannot read stay out.
  it('counts an empty square and a square once red as missed, from memory', () => {
    const boxes = [
      { char: '夜', write: true },
      { char: 'ご', write: true },
      { char: '飯', write: true },
      { char: '碗', write: true },
      { char: '。', write: false },
    ]
    const results = [{ status: 'ok' }, null, { status: 'ok', missed: true }, { status: 'unknown', guess: '石' }, null]
    expect(recallChars(boxes, results)).toEqual([
      { char: '夜', ok: true },
      { char: 'ご', ok: false },
      { char: '飯', ok: false },
    ])
    // Nothing written at all when the shadow is shown: every square is missed, even one Akane could not have read.
    expect(recallChars(boxes, boxes.map(() => null)).filter((c) => !c.ok).map((c) => c.char)).toEqual(['夜', 'ご', '飯', '碗'])
  })
})

describe('leniency per input', () => {
  // The expected character at rank r (0-based) among the candidates.
  const at = (char, r) => [...'甲乙丙丁戊己庚辛壬癸子丑寅'.slice(0, r)].concat(char)

  it('grows from stylus to finger to mouse', () => {
    expect(TOPS.stylus.kanji).toBeLessThan(TOPS.finger.kanji)
    expect(TOPS.finger.kanji).toBeLessThan(TOPS.mouse.kanji)
    expect(TOPS.stylus.kana).toBeLessThan(TOPS.finger.kana)
    expect(TOPS.finger.kana).toBeLessThan(TOPS.mouse.kana)
    expect([TOP_KANJI, TOP_KANA]).toEqual([5, 3]) // the finger keeps the leniency from before
  })

  it('accepts a kanji at rank 4 with a finger or a mouse, not with a stylus', () => {
    expect(judge('日', at('日', 4), null, 'stylus').status).toBe('miss')
    expect(judge('日', at('日', 4), null, 'finger').status).toBe('ok')
    expect(judge('日', at('日', 4), null, 'mouse').status).toBe('ok')
    expect(judge('日', at('日', 9), null, 'finger').status).toBe('miss')
    expect(judge('日', at('日', 9), null, 'mouse').status).toBe('ok')
    expect(judge('日', at('日', 10), null, 'mouse').status).toBe('miss')
  })

  it('accepts a kana at rank 1 with a stylus, rank 4 only with a mouse', () => {
    const kana = (r) => [...'おめぬねれ'.slice(0, r), 'あ']
    expect(judge('あ', kana(1), null, 'stylus').status).toBe('ok')
    expect(judge('あ', kana(2), null, 'stylus').status).toBe('miss')
    expect(judge('あ', kana(4), null, 'finger').status).toBe('miss')
    expect(judge('あ', kana(4), null, 'mouse').status).toBe('ok')
  })

  it('says whether it was sure (first candidate) or a near thing, never a score', () => {
    expect(judge('日', ['日', '目'])).toEqual({ status: 'ok', guess: '日', sure: true })
    expect(judge('日', ['目', '日'])).toEqual({ status: 'ok', guess: '日', sure: false })
    expect(judge('日', ['目'])).toEqual({ status: 'miss', guess: '目' })
  })

  it('falls back to the finger for an unknown input', () => {
    expect(judge('日', at('日', 4), null, 'toe').status).toBe('ok')
    expect(judge('日', at('日', 5), null, 'toe').status).toBe('miss')
  })
})

describe('the input choice, per device', () => {
  const store = new Map()
  beforeEach(() => {
    store.clear()
    vi.stubGlobal('localStorage', {
      getItem: (k) => (store.has(k) ? store.get(k) : null),
      setItem: (k, v) => store.set(k, String(v)),
    })
  })
  afterEach(() => vi.unstubAllGlobals())

  const coarse = (matches) => () => ({ matches })

  it('defaults to the finger on a touch screen, the mouse elsewhere', () => {
    expect(defaultInput(coarse(true))).toBe('finger')
    expect(defaultInput(coarse(false))).toBe('mouse')
    expect(defaultInput(undefined)).toBe('mouse')
    expect(readInput(coarse(true))).toBe('finger')
  })

  it('is remembered on the device, and only known inputs are', () => {
    saveInput('stylus')
    expect(readInput(coarse(false))).toBe('stylus')
    saveInput('foot')
    expect(readInput(coarse(false))).toBe('stylus')
    store.set('akane.writing.input', 'nonsense')
    expect(readInput(coarse(true))).toBe('finger')
    expect(INPUTS).toEqual(['finger', 'stylus', 'mouse'])
  })

  it('survives a device that refuses storage', () => {
    vi.stubGlobal('localStorage', {
      getItem: () => {
        throw new Error('private')
      },
      setItem: () => {
        throw new Error('private')
      },
    })
    expect(() => saveInput('mouse')).not.toThrow()
    expect(readInput(coarse(true))).toBe('finger')
  })
})
