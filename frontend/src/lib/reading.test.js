import { describe, expect, it } from 'vitest'
import { collapseLong, editDistance, normalizeKana, verdictFor } from './reading.js'

describe('normalizeKana', () => {
  it.each([
    ['かな', 'かな'],
    ['カナ', 'かな'],
    ['  が っ こう ', 'がっこう'],
    ['toukyou', 'とうきょう'],
    ['TOUKYOU', 'とうきょう'],
    ['ｔｏｕｋｙｏｕ', 'とうきょう'], // full-width romaji from a phone keyboard
    ['ほn', 'ほん'], // WanaKana leaves a final n until the next key
    ['ラーメン', 'らあめん'],
    ['コーヒー', 'こおひい'],
    ['こーひー', 'こおひい'],
    ['らーめん', 'らあめん'],
    ['ｶﾅ', 'かな'], // half-width katakana
    ['', ''],
    [null, ''],
    [undefined, ''],
  ])('%j -> %j', (input, expected) => {
    expect(normalizeKana(input)).toBe(expected)
  })
})

describe('editDistance', () => {
  it.each([
    ['', '', 0],
    ['あ', '', 1],
    ['やま', 'やま', 0],
    ['やま', 'やめ', 1],
    ['やま', 'やまだ', 1],
    ['きょう', 'きよう', 1],
    ['あいう', 'うあい', 2],
  ])('%s / %s -> %i', (a, b, d) => {
    expect(editDistance(a, b)).toBe(d)
  })
})

describe('collapseLong', () => {
  it.each([
    ['とうきょう', 'ときょ'],
    ['ときょ', 'ときょ'],
    ['せんせい', 'せんせ'],
    ['おかあさん', 'おかさん'],
    ['がっこう', 'がこ'],
    ['らあめん', 'らめん'],
    ['いう', 'いう'], // う after an i-row kana is not a long vowel
    ['あおい', 'あおい'],
  ])('%s -> %s', (input, expected) => {
    expect(collapseLong(input)).toBe(expected)
  })
})

describe('verdictFor', () => {
  it.each([
    // correct: exact reading, katakana and hiragana alike, romaji left over by WanaKana
    ['とうきょう', 'とうきょう', 'correct'],
    ['トウキョウ', 'とうきょう', 'correct'],
    ['toukyou', 'とうきょう', 'correct'],
    [' がっこう ', 'がっこう', 'correct'],
    ['にほn', 'にほん', 'correct'],
    ['こーひー', 'コーヒー', 'correct'],
    // close: one kana off
    ['やめ', 'やま', 'close'],
    ['がくせ', 'がくせい', 'close'],
    ['きよう', 'きょう', 'close'],
    ['しんぶんし', 'しんぶん', 'close'],
    // close: long vowel
    ['ときょ', 'とうきょう', 'close'],
    ['おばさん', 'おばあさん', 'close'],
    ['せんせ', 'せんせい', 'close'],
    ['びょういん', 'びよういん', 'close'],
    // close: small tsu
    ['がこう', 'がっこう', 'close'],
    ['きって', 'きて', 'close'],
    ['いっしょ', 'いしょ', 'close'],
    // close: final n / nu
    ['ほぬ', 'ほん', 'close'],
    ['にほぬ', 'にほん', 'close'],
    // wrong
    ['あめ', 'やま', 'wrong'],
    ['にち', 'ひ', 'wrong'],
    ['め', 'て', 'wrong'], // a one-kana word with the wrong kana is not "almost"
    ['いち', 'ひとつ', 'wrong'],
    ['', 'やま', 'wrong'],
    ['   ', 'やま', 'wrong'],
    [null, 'やま', 'wrong'],
    ['xyz', 'やま', 'wrong'],
  ])('%j for %s -> %s', (typed, expected, verdict) => {
    expect(verdictFor(typed, expected)).toBe(verdict)
  })

  it('is wrong when there is no expected reading', () => {
    expect(verdictFor('やま', '')).toBe('wrong')
  })
})
