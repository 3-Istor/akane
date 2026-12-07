// Helpers of the Labo screen: votes kept on the device, the test switches, the demo cards' judge,
// and the admin usage summary. Pure where possible, so they are tested without a browser.
import { FLAG_FEATURES } from './features.js'
import { toRomaji } from 'wanakana'
import { editDistance, normalizeKana, verdictFor } from './reading.js'

// ---------------------------------------------------------------- votes

const VOTES_KEY = 'akane.lab.votes'
export const VOTES = ['like', 'bof']

export function readVotes(storage = globalThis.localStorage) {
  try {
    const data = JSON.parse(storage?.getItem(VOTES_KEY) ?? '{}')
    if (!data || typeof data !== 'object' || Array.isArray(data)) return {}
    return Object.fromEntries(Object.entries(data).filter(([, v]) => VOTES.includes(v)))
  } catch {
    return {}
  }
}

export function saveVotes(votes, storage = globalThis.localStorage) {
  try {
    storage?.setItem(VOTES_KEY, JSON.stringify(votes))
  } catch {
    // Private mode: the votes last until the page is reloaded (the server has the events).
  }
}

// ---------------------------------------------------------------- test switches

// The switches as the server sends them (GET /api/me `flags`), on by default when absent.
export function flagsOf(me) {
  const flags = me && typeof me.flags === 'object' && me.flags ? me.flags : {}
  return Object.fromEntries(FLAG_FEATURES.map((id) => [id, flags[id] !== false]))
}

// ---------------------------------------------------------------- demo cards

const SMALL = { ぁ: 'あ', ぃ: 'い', ぅ: 'う', ぇ: 'え', ぉ: 'お', ゃ: 'や', ゅ: 'ゆ', ょ: 'よ' }
const PLAIN_VOWELS = { あ: 'a', い: 'i', う: 'u', え: 'e', お: 'o' }
const bigKana = (kana) => [...kana].map((c) => SMALL[c] ?? c).join('')
const noTsu = (kana) => kana.replace(/っ/g, '')
const noDakuten = (kana) => kana.normalize('NFD').replace(/[\u3099\u309a]/g, '').normalize('NFC')

function vowelOf(kana) {
  const last = toRomaji(kana).slice(-1)
  return 'aiueo'.includes(last) && last ? last : null
}

// A vowel kana that only lengthens the syllable before it: the same vowel, or う after o, い after e.
const lengthens = (prev, vowel) => prev === vowel || (prev === 'o' && vowel === 'u') || (prev === 'e' && vowel === 'i')

// Hiragana without its long vowels (small っ kept): とうきょう -> ときょ, がっこう -> がっこ.
export function withoutLongVowels(kana) {
  let out = ''
  let prev = null
  for (const c of kana) {
    const vowel = PLAIN_VOWELS[c]
    if (vowel && prev && lengthens(prev, vowel)) continue
    out += c
    prev = c === 'っ' || c === 'ん' ? null : vowelOf(c)
  }
  return out
}

// Only the final ん is off: missing, extra, or written ぬ.
function finalN(t, e) {
  if (`${t}ん` === e || `${e}ん` === t) return true
  return t.slice(0, -1) === e.slice(0, -1) && 'んぬ'.includes(t.slice(-1)) && 'んぬ'.includes(e.slice(-1))
}

// The kind of slip between a typed reading and the expected one, as the server's hint codes
// (kana.diagnose), tested in the same order: romaji, long_vowel, small_tsu, dakuten, small_kana,
// final_n, one_kana; null when it is none of them (or when the answer is right).
// The demo cards judge locally: they are not real cards, so they never call the server.
export function demoHint(typed, expected) {
  const t = normalizeKana(typed)
  const e = normalizeKana(expected)
  if (!t || !e || t === e) return null
  if (/[a-z]/.test(t)) return 'romaji'
  if (withoutLongVowels(t) === withoutLongVowels(e)) return 'long_vowel'
  if (noTsu(t) === noTsu(e)) return 'small_tsu'
  if (noDakuten(t) === noDakuten(e)) return 'dakuten'
  if (bigKana(t) === bigKana(e)) return 'small_kana'
  if (finalN(t, e)) return 'final_n'
  if ([...e].length >= 2 && editDistance(t, e) === 1) return 'one_kana'
  return null
}

export const demoVerdict = verdictFor

// ---------------------------------------------------------------- admin usage

export const MIN_DAYS = 7

// Retention 0..1 (or null) -> "87 %" / "87%"; null -> null.
export function percent(value, lang = 'fr') {
  if (typeof value !== 'number' || Number.isNaN(value)) return null
  const n = Math.round(value * 100)
  return lang === 'fr' ? `${n} %` : `${n}%`
}

// {"name[:feature]": n} -> the `limit` biggest, as [{key, name, feature, count}].
// The field measures (`perf`) are not a use of anything: the dashboard shows them in their own table.
const NOT_USES = new Set(['perf'])

export function topEvents(events, limit = 3) {
  return Object.entries(events ?? {})
    .filter(([key, n]) => typeof n === 'number' && n > 0 && !NOT_USES.has(key.split(':')[0]))
    .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
    .slice(0, limit)
    .map(([key, count]) => {
      const [name, feature = null] = key.split(':')
      return { key, name, feature, count }
    })
}

// {feature: {like, bof}} -> [{feature, like, bof}], most voted first.
export function voteRows(votes) {
  return Object.entries(votes ?? {})
    .map(([feature, v]) => ({ feature, like: v?.like ?? 0, bof: v?.bof ?? 0 }))
    .sort((a, b) => b.like + b.bof - (a.like + a.bof) || a.feature.localeCompare(b.feature))
}

// Fewer than 7 active days: too little to conclude anything.
export const tooFewDays = (user) => (user?.active_days ?? 0) < MIN_DAYS
