// Débutants: the rōmaji crutch (docs/superpowers/specs/2026-12-06-debutants-design.md). A small Hepburn converter
// (modified Hepburn: しんぶん shinbun, きんえん kin'en, がっこう gakkō, コーヒー kōhī), and the fade: only the parts
// written with kana the learner does not read yet become rōmaji, the kana they read stay kana.

const BASE = {
  あ: 'a', い: 'i', う: 'u', え: 'e', お: 'o',
  か: 'ka', き: 'ki', く: 'ku', け: 'ke', こ: 'ko',
  さ: 'sa', し: 'shi', す: 'su', せ: 'se', そ: 'so',
  た: 'ta', ち: 'chi', つ: 'tsu', て: 'te', と: 'to',
  な: 'na', に: 'ni', ぬ: 'nu', ね: 'ne', の: 'no',
  は: 'ha', ひ: 'hi', ふ: 'fu', へ: 'he', ほ: 'ho',
  ま: 'ma', み: 'mi', む: 'mu', め: 'me', も: 'mo',
  や: 'ya', ゆ: 'yu', よ: 'yo',
  ら: 'ra', り: 'ri', る: 'ru', れ: 're', ろ: 'ro',
  わ: 'wa', ゐ: 'i', ゑ: 'e', を: 'o', ん: 'n',
  が: 'ga', ぎ: 'gi', ぐ: 'gu', げ: 'ge', ご: 'go',
  ざ: 'za', じ: 'ji', ず: 'zu', ぜ: 'ze', ぞ: 'zo',
  だ: 'da', ぢ: 'ji', づ: 'zu', で: 'de', ど: 'do',
  ば: 'ba', び: 'bi', ぶ: 'bu', べ: 'be', ぼ: 'bo',
  ぱ: 'pa', ぴ: 'pi', ぷ: 'pu', ぺ: 'pe', ぽ: 'po',
  ゔ: 'vu', ぁ: 'a', ぃ: 'i', ぅ: 'u', ぇ: 'e', ぉ: 'o', ゃ: 'ya', ゅ: 'yu', ょ: 'yo', ゎ: 'wa',
}

// A kana and a small ゃゅょ: one syllable. し ち じ ぢ drop the y (しゃ sha).
const Y_DROP = { し: 'sh', ち: 'ch', じ: 'j', ぢ: 'j' }
// Extended katakana (in hiragana here): a kana and a small vowel.
const EXTENDED = {
  てぃ: 'ti', でぃ: 'di', とぅ: 'tu', どぅ: 'du', ふぁ: 'fa', ふぃ: 'fi', ふぇ: 'fe', ふぉ: 'fo', うぃ: 'wi',
  うぇ: 'we', うぉ: 'wo', しぇ: 'she', じぇ: 'je', ちぇ: 'che', ゔぁ: 'va', ゔぃ: 'vi', ゔぇ: 've', ゔぉ: 'vo',
  つぁ: 'tsa', いぇ: 'ye',
}
const SMALL_Y = new Set(['ゃ', 'ゅ', 'ょ'])
const SMALL_V = new Set(['ぁ', 'ぃ', 'ぅ', 'ぇ', 'ぉ'])
const MACRON = { a: 'ā', i: 'ī', u: 'ū', e: 'ē', o: 'ō' }

export const isKatakana = (c) => c >= 'ァ' && c <= 'ヶ'
export const isHiragana = (c) => c >= 'ぁ' && c <= 'ゖ'
export const toHiragana = (s) => [...s].map((c) => (isKatakana(c) ? String.fromCharCode(c.charCodeAt(0) - 0x60) : c)).join('')

// The kana keys a text is made of, as the server cuts them (app/content/kana.py `units`), each with its text:
// [{text, key, kana}] where `key` is the card's key (きゃ, っ, ー; a small vowel of extended katakana counts as its big
// one) and `kana` false for anything else (kanji, punctuation, Latin).
export function units(text) {
  const out = []
  for (const c of text ?? '') {
    const h = toHiragana(c)
    const last = out[out.length - 1]
    if (SMALL_Y.has(h) && last?.kana && [...last.key].length === 1) {
      last.text += c
      last.key += c
    } else if (SMALL_V.has(h) && last?.kana && EXTENDED[toHiragana(last.text) + h]) {
      last.text += c
      last.extra = String.fromCharCode(c.charCodeAt(0) + 1) // ティ needs テ and イ
    } else if (h === 'っ') out.push({ text: c, key: 'っ', kana: true })
    else if (c === 'ー') out.push({ text: c, key: 'ー', kana: true })
    else if (isHiragana(h) || isKatakana(c)) out.push({ text: c, key: c, kana: true })
    else out.push({ text: c, key: null, kana: false })
  }
  return out
}

// The rōmaji of one unit, without what the next one does to it.
function unitRomaji(text) {
  const h = toHiragana(text)
  if (EXTENDED[h]) return EXTENDED[h]
  if (h.length === 2 && SMALL_Y.has(h[1])) {
    const head = BASE[h[0]] ?? ''
    const v = BASE[h[1]].slice(1)
    return Y_DROP[h[0]] ? Y_DROP[h[0]] + v : head.slice(0, -1) + 'y' + v
  }
  return BASE[h] ?? text
}

const VOWELS = new Set(['a', 'i', 'u', 'e', 'o'])

// Hepburn of a kana text. `particle`: the text is a particle (は wa, へ e, を o).
export function toRomaji(text, { particle = false } = {}) {
  if (particle) {
    const h = toHiragana(text)
    if (h === 'は') return 'wa'
    if (h === 'へ') return 'e'
    if (h === 'を') return 'o'
  }
  return fade(text, null)
    .map((p) => p.text)
    .join('')
}

// The fade: the text cut into parts [{text, romaji}] (`romaji` true where the part is rōmaji). A kana the learner
// reads (`read`, a Set of keys; null: none) stays as written; the others become rōmaji, with っ doubling the next
// consonant, ん written n' before a vowel or y, and a long vowel written with a macron (おう ō, ー). `particle`: the
// whole text is a particle.
export function fade(text, read, { particle = false } = {}) {
  const us = units(text)
  const known = (u) => u.kana && read != null && read.has(u.key) && (!u.extra || read.has(u.extra))
  const parts = []
  const push = (t, romaji) => {
    const last = parts[parts.length - 1]
    if (last && last.romaji === romaji) last.text += t
    else parts.push({ text: t, romaji })
  }
  if (particle && us.length === 1 && us[0].kana && !known(us[0])) {
    push(toRomaji(us[0].text, { particle: true }), true)
    return parts
  }
  for (let i = 0; i < us.length; i++) {
    const u = us[i]
    if (!u.kana || known(u)) {
      push(u.text, false)
      continue
    }
    const next = us[i + 1]
    if (u.key === 'っ') {
      const r = next?.kana ? unitRomaji(next.text) : ''
      push(r.startsWith('ch') ? 't' : r[0] && !VOWELS.has(r[0]) ? r[0] : '', true)
      continue
    }
    if (u.key === 'ー') {
      lengthen(parts)
      continue
    }
    let r = unitRomaji(u.text)
    if (r === 'n' && next?.kana && /^[aiueoy]/.test(unitRomaji(next.text))) r = "n'"
    // A long vowel, when both kana are rōmaji: おう and おお ō, うう ū, ああ ā (a verb's final う too: 思う omō).
    const prev = parts[parts.length - 1]
    const h = toHiragana(u.text)
    const long = prev?.romaji && { う: /[ou]$/, お: /o$/, あ: /a$/ }[h]
    if (long && long.test(prev.text)) {
      const v = prev.text.slice(-1)
      prev.text = prev.text.slice(0, -1) + MACRON[v]
      continue
    }
    push(r, true)
  }
  return parts
}

// ー after a part in rōmaji: its last vowel gets a macron; after a kana the learner reads, a plain "-".
function lengthen(parts) {
  const last = parts[parts.length - 1]
  if (last?.romaji && VOWELS.has(last.text.slice(-1))) {
    last.text = last.text.slice(0, -1) + MACRON[last.text.slice(-1)]
    return
  }
  parts.push({ text: '-', romaji: true })
}

// Does the text hold a kana the learner does not read yet? (Then the crutch has something to show.)
export function needsCrutch(text, read) {
  return units(text).some((u) => u.kana && !(read?.has(u.key) && (!u.extra || read.has(u.extra))))
}
