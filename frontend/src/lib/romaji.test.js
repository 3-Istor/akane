import { describe, expect, it } from 'vitest'
import { fade, needsCrutch, toRomaji, units } from './romaji.js'

const text = (parts) => parts.map((p) => p.text).join('')

describe('toRomaji (modified Hepburn)', () => {
  it('writes the basic kana and the exceptions', () => {
    expect(toRomaji('しちつふ')).toBe('shichitsufu')
    expect(toRomaji('すし')).toBe('sushi')
    expect(toRomaji('じぢずづ')).toBe('jijizuzu')
  })
  it('merges a kana and a small ゃゅょ', () => {
    expect(toRomaji('きょう')).toBe('kyō')
    expect(toRomaji('しゃしん')).toBe('shashin')
    expect(toRomaji('ちゃ')).toBe('cha')
    expect(toRomaji('じゅうしょ')).toBe('jūsho')
    expect(toRomaji('りょこう')).toBe('ryokō')
  })
  it('doubles the consonant after っ, tch before ち', () => {
    expect(toRomaji('きって')).toBe('kitte')
    expect(toRomaji('がっこう')).toBe('gakkō')
    expect(toRomaji('まっちゃ')).toBe('matcha')
    expect(toRomaji('いっしょ')).toBe('issho')
  })
  it("writes ん n, and n' before a vowel or y", () => {
    expect(toRomaji('しんぶん')).toBe('shinbun')
    expect(toRomaji('きんえん')).toBe("kin'en")
    expect(toRomaji('こんや')).toBe("kon'ya")
    expect(toRomaji('ほん')).toBe('hon')
  })
  it('writes long vowels with a macron, え い stays ei', () => {
    expect(toRomaji('おかあさん')).toBe('okāsan')
    expect(toRomaji('おおきい')).toBe('ōkii')
    expect(toRomaji('ありがとう')).toBe('arigatō')
    expect(toRomaji('せんせい')).toBe('sensei')
    expect(toRomaji('すうじ')).toBe('sūji')
  })
  it('reads katakana with ー and the extended kana', () => {
    expect(toRomaji('コーヒー')).toBe('kōhī')
    expect(toRomaji('ラーメン')).toBe('rāmen')
    expect(toRomaji('パーティー')).toBe('pātī')
    expect(toRomaji('ベッド')).toBe('beddo')
    expect(toRomaji('フォーク')).toBe('fōku')
  })
  it('reads は へ を as particles when told so', () => {
    expect(toRomaji('は', { particle: true })).toBe('wa')
    expect(toRomaji('へ', { particle: true })).toBe('e')
    expect(toRomaji('を', { particle: true })).toBe('o')
    expect(toRomaji('は')).toBe('ha')
    expect(toRomaji('を')).toBe('o')
  })
  it('leaves kanji and punctuation as they are', () => {
    expect(toRomaji('雨がふる。')).toBe('雨gafuru。')
  })
})

describe('fade', () => {
  it('keeps the kana the learner reads and writes the others in rōmaji', () => {
    const read = new Set(['あ', 'か'])
    expect(fade('あかい', read)).toEqual([
      { text: 'あか', romaji: false },
      { text: 'i', romaji: true },
    ])
    expect(text(fade('さかな', read))).toBe('saかna')
  })
  it('fades kana by kana until nothing is left in rōmaji', () => {
    expect(text(fade('すし', new Set()))).toBe('sushi')
    expect(text(fade('すし', new Set(['す'])))).toBe('すshi')
    expect(text(fade('すし', new Set(['す', 'し'])))).toBe('すし')
    expect(needsCrutch('すし', new Set(['す', 'し']))).toBe(false)
    expect(needsCrutch('すし', new Set(['す']))).toBe(true)
  })
  it('treats a yōon as one kana to read', () => {
    expect(text(fade('きょう', new Set(['き'])))).toBe('kyou'.replace('ou', 'ō'))
    expect(text(fade('きょう', new Set(['きょ', 'う'])))).toBe('きょう')
  })
  it('never needs a crutch for kanji', () => {
    expect(needsCrutch('雨', new Set())).toBe(false)
  })
  it('cuts a text as the server does', () => {
    expect(units('ティー').map((u) => u.key)).toEqual(['テ', 'ー'])
    expect(units('がっこう').map((u) => u.key)).toEqual(['が', 'っ', 'こ', 'う'])
  })
})

describe('extended katakana', () => {
  it('needs the big vowel of a small one', () => {
    expect(text(fade('ティ', new Set(['テ'])))).toBe('ti')
    expect(text(fade('ティ', new Set(['テ', 'イ'])))).toBe('ティ')
  })
})
