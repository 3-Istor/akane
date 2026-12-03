import { describe, expect, it } from 'vitest'
import patterns from '../vendor/kanjicanvas/patterns.json'
import { recognize } from '../vendor/kanjicanvas/recognize.js'
import { pathPoints } from './kanji.js'
import samples from './writing.samples.json'
import {
  attemptChars,
  boxesFor,
  defaultForms,
  firstBox,
  fold,
  forRecognizer,
  formsOf,
  judge,
  nextBox,
  nextResult,
  recognisable,
  spread,
  targetText,
  typedMatches,
} from './writing.js'

const known = new Set(patterns.map((p) => p[0]))

// A deterministic wobble, so a "hand" never draws the model exactly.
function rng(seed) {
  let s = seed
  return () => {
    s = (s * 1103515245 + 12345) % 2147483648
    return s / 2147483648
  }
}

// A character written in a box of `size` px from its KanjiVG paths: shifted, scaled a little, wobbly, points
// at an uneven pace like pointer events. `order` reorders the strokes (stroke order is free).
function handwrite(char, { size = 120, seed = 1, wobble = 1.2, order = null, scale = 0.9 } = {}) {
  const r = rng(seed)
  const paths = samples.paths[char]
  const strokes = (order ?? paths.map((_, i) => i)).map((i) => pathPoints(paths[i]))
  const k = (size / 109) * scale
  const dx = (r() - 0.5) * 8
  const dy = (r() - 0.5) * 8
  return strokes.map((pts) =>
    pts.filter((_, i) => i === 0 || i === pts.length - 1 || r() > 0.3).map(([x, y]) => [
      x * k + dx + size * (1 - scale) * 0.5 + (r() - 0.5) * wobble,
      y * k + dy + size * (1 - scale) * 0.5 + (r() - 0.5) * wobble,
    ]),
  )
}

const read = (strokes, size = 120) => recognize(forRecognizer(strokes, size), patterns)

describe('the recogniser on handwriting simulated from KanjiVG', () => {
  it('has the kanji and the kana, with no small kana and no ー', () => {
    for (const c of '日本食あのすケンラ') expect(known.has(c), c).toBe(true)
    expect(known.has('っ')).toBe(false)
    expect(known.has('ー')).toBe(false)
    expect(known.size).toBe(2357)
  })

  it.each(['日', '本', '食', '雨', '私', '駅', '学', '時', '茶', '店'])('reads %s among its first five', (c) => {
    for (const seed of [1, 7, 42]) {
      const v = judge(c, read(handwrite(c, { seed })), known)
      expect([c, seed, v.status]).toEqual([c, seed, 'ok'])
    }
  })

  it.each(['あ', 'の', 'す', 'き', 'ケ', 'ン', 'ラ'])('reads the kana %s among its first three', (c) => {
    for (const seed of [3, 11]) {
      const v = judge(c, read(handwrite(c, { seed })), known)
      expect([c, seed, v.status]).toEqual([c, seed, 'ok'])
    }
  })

  it('ignores stroke order', () => {
    expect(judge('日', read(handwrite('日', { order: [3, 2, 1, 0] })), known).status).toBe('ok')
    expect(judge('本', read(handwrite('本', { order: [4, 3, 0, 1, 2] })), known).status).toBe('ok')
  })

  it('reads a small っ as つ and a ー as 一, and lets them pass', () => {
    expect(judge('っ', read(handwrite('っ', { scale: 0.5 })), known).status).toBe('ok')
    expect(judge('ー', read(handwrite('ー')), known).status).toBe('ok')
  })

  it('does not care about the size of the box', () => {
    expect(judge('雨', read(handwrite('雨', { size: 64 }), 64), known).status).toBe('ok')
    expect(judge('雨', read(handwrite('雨', { size: 300 }), 300), known).status).toBe('ok')
  })

  it('says no to another character', () => {
    expect(judge('私', read(handwrite('雨')), known)).toMatchObject({ status: 'miss' })
    expect(judge('あ', read(handwrite('ン')), known).status).toBe('miss')
    expect(judge('駅', read(handwrite('日')), known).status).toBe('miss')
  })
})

describe('judge', () => {
  it('takes the top five for a kanji and the top three for a kana', () => {
    expect(judge('日', ['目', '白', '田', '旧', '日']).status).toBe('ok')
    expect(judge('日', ['目', '白', '田', '旧', '甲', '日']).status).toBe('miss')
    expect(judge('あ', ['お', 'め', 'あ']).status).toBe('ok')
    expect(judge('あ', ['お', 'め', 'ぬ', 'あ'])).toEqual({ status: 'miss', guess: 'お' })
  })

  it('is lenient on small kana and lookalikes', () => {
    expect(fold('ゃ')).toBe('や')
    expect(fold('ャ')).toBe('ヤ')
    expect(judge('ょ', ['よ']).status).toBe('ok')
    expect(judge('ッ', ['ツ']).status).toBe('ok')
    expect(judge('カ', ['力']).status).toBe('ok')
    expect(judge('ロ', ['口']).status).toBe('ok')
    expect(judge('へ', ['ヘ']).status).toBe('ok')
    expect(judge('ー', ['一']).status).toBe('ok')
  })

  it('knows what it cannot read, and an empty box', () => {
    expect(recognisable('碗', known)).toBe(false)
    expect(recognisable('ー', known)).toBe(true)
    expect(recognisable('っ', known)).toBe(true)
    expect(judge('碗', ['腕'], known).status).toBe('unknown')
    expect(judge('日', []).status).toBe('empty')
  })
})

describe('spread and forRecognizer', () => {
  it('spreads points evenly and keeps both ends', () => {
    const out = spread([[0, 0], [10, 0]], 4)
    expect(out).toEqual([[0, 0], [4, 0], [8, 0], [10, 0]])
    expect(spread([[1, 1]])).toEqual([[1, 1]])
  })

  it('scales a box to the 256 box', () => {
    const [s] = forRecognizer([[[0, 0], [100, 0]]], 100)
    expect(s[0]).toEqual([0, 0])
    expect(s.at(-1)).toEqual([256, 0])
  })
})

const TOKENS = [
  { t: '金曜日', r: 'きんようび', accept_kana: true },
  { t: 'の' },
  { t: '夜', r: 'よる', accept_kana: false },
  { t: 'です' },
  { t: '。' },
]

describe('targets', () => {
  it('gives each token its two forms', () => {
    expect(formsOf(TOKENS[0])).toEqual({ kanji: '金曜日', kana: 'きんようび', both: true })
    expect(formsOf(TOKENS[1])).toEqual({ kanji: 'の', kana: 'の', both: false })
  })

  it('starts unknown kanji in kana from memory, as printed when copying', () => {
    expect(defaultForms(TOKENS, 'french')).toEqual(['kana', 'kanji', 'kanji', 'kanji', 'kanji'])
    expect(defaultForms(TOKENS, 'copy')).toEqual(['kanji', 'kanji', 'kanji', 'kanji', 'kanji'])
  })

  it('makes one box per character, punctuation printed', () => {
    const boxes = boxesFor(TOKENS, ['kanji', 'kanji', 'kanji', 'kanji', 'kanji'])
    expect(boxes.map((b) => b.char).join('')).toBe('金曜日の夜です。')
    expect(boxes.filter((b) => b.write)).toHaveLength(7)
    expect(boxes.at(-1)).toEqual({ char: '。', token: 4, write: false })
    expect(targetText(TOKENS, ['kana', 'kanji', 'kanji', 'kanji', 'kanji'])).toBe('きんようびの夜です。')
  })

  it('accepts typed text with either form where kana are allowed', () => {
    expect(typedMatches('金曜日の夜です。', TOKENS)).toBe(true)
    expect(typedMatches('きんようびの夜です', TOKENS)).toBe(true)
    expect(typedMatches('キンヨウビの夜です', TOKENS)).toBe(true)
    expect(typedMatches('きんようびのよるです', TOKENS)).toBe(false)
    expect(typedMatches('金曜日の夜', TOKENS)).toBe(false)
  })
})

describe('results', () => {
  const boxes = boxesFor(TOKENS.slice(1, 4), ['kanji', 'kanji', 'kanji'])
  it('moves to the next box without a verdict, and says when all are done', () => {
    expect(firstBox(boxes)).toBe(0)
    expect(nextBox(boxes, [], 0)).toBe(1)
    expect(nextBox(boxes, [null, { status: 'ok' }, null, null], 0)).toBe(2)
    expect(nextBox(boxes, boxes.map(() => ({ status: 'ok' })), 1)).toBe(-1)
  })

  it('remembers a box that was red once, and sends only judged boxes', () => {
    const red = nextResult(null, { status: 'miss', guess: '目' })
    const fixed = nextResult(red, { status: 'ok', guess: '夜' })
    expect(fixed).toMatchObject({ status: 'ok', missed: true })
    const results = [{ status: 'ok' }, fixed, { status: 'unknown' }, null]
    expect(attemptChars(boxes, results)).toEqual([
      { char: 'の', ok: true },
      { char: '夜', ok: false },
    ])
  })
})

describe('review fixes', () => {
  it('keeps the page from scrolling while a stroke is drawn and just after the pen', async () => {
    const { holdScroll } = await import('./writing.js')
    expect(holdScroll({ drawing: { id: 1 }, penAt: -Infinity }, 5000)).toBe(true)
    expect(holdScroll({ drawing: null, penAt: 4500 }, 5000)).toBe(true)
    expect(holdScroll({ drawing: null, penAt: 1000 }, 5000)).toBe(false)
    expect(holdScroll({ drawing: null, penAt: null }, 5000)).toBe(false)
  })

  it('plays the shared sounds: ok when right, ko when missed, nothing for an unreadable or empty square', async () => {
    const { verdictSound } = await import('./writing.js')
    expect(verdictSound('ok')).toBe('ok')
    expect(verdictSound('miss')).toBe('ko')
    expect(verdictSound('unknown')).toBe(null)
    expect(verdictSound('empty')).toBe(null)
  })

  it('says an unreadable kanji is unknown, never a miss, so it is left out of the record', () => {
    for (const c of '碗鎧兜輿') {
      expect(known.has(c), c).toBe(false)
      expect(judge(c, ['石', '木'], known).status).toBe('unknown')
    }
    const boxes = [{ char: '茶', write: true }, { char: '碗', write: true }]
    expect(attemptChars(boxes, [{ status: 'ok' }, { status: 'unknown', guess: '石' }])).toEqual([{ char: '茶', ok: true }])
  })

  it('puts the KanjiCanvas notice, with its link, on the built chunks of the recogniser', async () => {
    const { default: plugin, noticeComment } = await import('../../vite.notices.js')
    const { readFileSync } = await import('node:fs')
    const licence = readFileSync(new URL('../vendor/kanjicanvas/LICENSE.TXT', import.meta.url), 'utf8')
    const note = noticeComment(licence)
    expect(note.startsWith('/*!')).toBe(true)
    expect(note).toContain('http://github.com/asdfjkl/kanjicanvas')
    expect(note).toContain('Copyright (c) 2019 Dominik Klein')
    const bundle = {
      a: { type: 'chunk', moduleIds: ['/app/src/vendor/kanjicanvas/recognize.js'], code: 'x()' },
      b: { type: 'chunk', moduleIds: ['/app/src/main.jsx'], code: 'y()' },
    }
    plugin().generateBundle({}, bundle)
    expect(bundle.a.code).toBe(`${note}x()`)
    expect(bundle.b.code).toBe('y()')
  })
})
