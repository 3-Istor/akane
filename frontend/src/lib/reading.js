import { toHiragana } from 'wanakana'

// Typed readings are judged like on the server (spec v0.2, item 4). The server recomputes the verdict;
// this one only flips the card at once and preselects a rating.

const ROWS = {
  a: 'あかさたなはまやらわがざだばぱぁゃゎ',
  i: 'いきしちにひみりぎじぢびぴぃ',
  u: 'うくすつぬふむゆるぐずづぶぷぅゅゔ',
  e: 'えけせてねへめれげぜでべぺぇ',
  o: 'おこそとのほもよろをごぞどぼぽぉょ',
}
const VOWEL_OF = new Map()
for (const [vowel, chars] of Object.entries(ROWS)) for (const c of chars) VOWEL_OF.set(c, vowel)
const PLAIN_VOWELS = { あ: 'a', い: 'i', う: 'u', え: 'e', お: 'o' }

const VOWEL_KANA = { a: 'あ', i: 'い', u: 'う', e: 'え', o: 'お' }

// Any spelling of a reading -> plain hiragana: NFKC (full-width romaji, half-width katakana), no spaces,
// lower case, katakana and leftover romaji (a final "n" WanaKana has not converted yet) turned into hiragana.
// ー becomes the vowel it lengthens, so らーめん and ラーメン both give らあめん.
export function normalizeKana(text) {
  const plain = String(text ?? '')
    .normalize('NFKC')
    .replace(/\s+/g, '')
    .toLowerCase()
  if (!plain) return ''
  // ー is spelled out here, the same way after katakana and hiragana (WanaKana would write コー as こう).
  let out = ''
  let prev = null
  for (const c of toHiragana(plain, { convertLongVowelMark: false })) {
    if (c === 'ー' && prev) {
      out += VOWEL_KANA[prev]
      continue
    }
    out += c
    prev = VOWEL_OF.get(c) ?? (PLAIN_VOWELS[c] || null)
  }
  return out
}

// A vowel kana that only lengthens the syllable before it: the same vowel, or う after o, い after e.
function lengthens(prev, vowel) {
  return prev === vowel || (prev === 'o' && vowel === 'u') || (prev === 'e' && vowel === 'i')
}

// Hiragana without long vowels nor small っ: とうきょう -> ときょ, がっこう -> がこ.
export function collapseLong(kana) {
  let out = ''
  let prev = null
  for (const c of kana) {
    if (c === 'っ') continue
    const vowel = PLAIN_VOWELS[c]
    if (vowel && prev && lengthens(prev, vowel)) continue
    out += c
    // Small ゃゅょ give the syllable their own vowel (きょ is an o syllable); ん has none.
    prev = VOWEL_OF.get(c) ?? null
  }
  return out
}

// Levenshtein distance counted in characters (kana).
export function editDistance(a, b) {
  const x = [...a]
  const y = [...b]
  let row = Array.from({ length: y.length + 1 }, (_, j) => j)
  for (let i = 1; i <= x.length; i++) {
    const next = [i]
    for (let j = 1; j <= y.length; j++) {
      next[j] = Math.min(row[j] + 1, next[j - 1] + 1, row[j - 1] + (x[i - 1] === y[j - 1] ? 0 : 1))
    }
    row = next
  }
  return row[y.length]
}

// typed answer and expected reading -> 'correct' | 'close' | 'wrong'.
// close: one kana off (for words of two kana or more), a long vowel or a small っ off, or a final ぬ for ん.
export function verdictFor(typed, expected) {
  const t = normalizeKana(typed)
  const e = normalizeKana(expected)
  if (!t || !e) return 'wrong'
  if (t === e) return 'correct'
  if (collapseLong(t) === collapseLong(e)) return 'close'
  if (t.slice(0, -1) === e.slice(0, -1) && 'んぬ'.includes(t.slice(-1)) && 'んぬ'.includes(e.slice(-1))) return 'close'
  if ([...e].length >= 2 && editDistance(t, e) === 1) return 'close'
  return 'wrong'
}
