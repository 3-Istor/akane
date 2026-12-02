// The world around the lessons: time of day at the shrine, Kon's anecdotes, the daily omikuji,
// and the companions met through the stories. Pure functions, tested in universe.test.js.
import { has, t } from '../i18n/index.js'

// ---- Time of day -------------------------------------------------------------------------------

// matin 5:00-10:59, jour 11:00-16:59, soir 17:00-19:59, nuit 20:00-4:59 (the device's own clock).
export function daypart(date = new Date()) {
  const h = date.getHours()
  if (h >= 5 && h < 11) return 'matin'
  if (h >= 11 && h < 17) return 'jour'
  if (h >= 17 && h < 20) return 'soir'
  return 'nuit'
}

// Seasons by month: printemps March-May, été June-August, automne September-November, hiver
// December-February. The shrine's maple, ground and weather follow them.
export function season(date = new Date()) {
  const m = date.getMonth() + 1
  if (m >= 3 && m <= 5) return 'printemps'
  if (m >= 6 && m <= 8) return 'ete'
  if (m >= 9 && m <= 11) return 'automne'
  return 'hiver'
}

// The illustration for a season and a time of day (autumn keeps the original names).
export function sceneName(seasonName, part) {
  return seasonName === 'automne' ? `scene-${part}` : `scene-${seasonName}-${part}`
}

// What Kon's shrine says when you arrive. `jp` is read aloud in kana; its meaning is greeting.<part>
// in the dictionaries.
export const GREETINGS = {
  matin: { jp: 'おはよう' },
  jour: { jp: 'こんにちは' },
  soir: { jp: 'こんばんは' },
  nuit: { jp: 'こんばんは' },
}

// ---- Kon's anecdotes ---------------------------------------------------------------------------

// Dictionary keys of Kon's anecdotes (fact.0 ... fact.13).
export const FACTS = Array.from({ length: 14 }, (_, i) => `fact.${i}`)

// The next anecdote after `index`, wrapping round.
export function nextFact(index) {
  return (index + 1) % FACTS.length
}

// ---- Omikuji -----------------------------------------------------------------------------------

// rankKey: omikuji.rank.<rankKey> in the dictionaries; key: the fortune's meaning.
export const FORTUNES = [
  { rank: '大吉', rankReading: 'だいきち', rankKey: 'daikichi', jp: '今日は何でもできます。', reading: 'きょうは なんでも できます。', key: 'omikuji.fortune.0' },
  { rank: '大吉', rankReading: 'だいきち', rankKey: 'daikichi', jp: '新しい言葉が友だちになります。', reading: 'あたらしい ことばが ともだちに なります。', key: 'omikuji.fortune.1' },
  { rank: '大吉', rankReading: 'だいきち', rankKey: 'daikichi', jp: '茜色の空がきれいです。', reading: 'あかねいろの そらが きれいです。', key: 'omikuji.fortune.2' },
  { rank: '中吉', rankReading: 'ちゅうきち', rankKey: 'chukichi', jp: 'ゆっくり行きましょう。', reading: 'ゆっくり いきましょう。', key: 'omikuji.fortune.3' },
  { rank: '中吉', rankReading: 'ちゅうきち', rankKey: 'chukichi', jp: 'お茶を飲んで、休みましょう。', reading: 'おちゃを のんで、やすみましょう。', key: 'omikuji.fortune.4' },
  { rank: '中吉', rankReading: 'ちゅうきち', rankKey: 'chukichi', jp: '読めば読むほど、楽しくなります。', reading: 'よめば よむほど、たのしく なります。', key: 'omikuji.fortune.5' },
  { rank: '小吉', rankReading: 'しょうきち', rankKey: 'shokichi', jp: '一つずつ覚えましょう。', reading: 'ひとつずつ おぼえましょう。', key: 'omikuji.fortune.6' },
  { rank: '小吉', rankReading: 'しょうきち', rankKey: 'shokichi', jp: '間違いは先生です。', reading: 'まちがいは せんせいです。', key: 'omikuji.fortune.7' },
  { rank: '吉', rankReading: 'きち', rankKey: 'kichi', jp: '明日もここで待っています。', reading: 'あしたも ここで まっています。', key: 'omikuji.fortune.8' },
  { rank: '吉', rankReading: 'きち', rankKey: 'kichi', jp: 'おいしい物を食べてください。', reading: 'おいしい ものを たべてください。', key: 'omikuji.fortune.9' },
  { rank: '吉', rankReading: 'きち', rankKey: 'kichi', jp: '散歩に行きませんか。', reading: 'さんぽに いきませんか。', key: 'omikuji.fortune.10' },
  { rank: '末吉', rankReading: 'すえきち', rankKey: 'suekichi', jp: '小さい一歩も一歩です。', reading: 'ちいさい いっぽも いっぽです。', key: 'omikuji.fortune.11' },
]

// Like real omikuji, a lucky item.
export const LUCKY_ITEMS = [
  { jp: 'お茶', reading: 'おちゃ', key: 'omikuji.item.0' },
  { jp: 'ラーメン', reading: 'ラーメン', key: 'omikuji.item.1' },
  { jp: '傘', reading: 'かさ', key: 'omikuji.item.2' },
  { jp: '本', reading: 'ほん', key: 'omikuji.item.3' },
  { jp: 'おにぎり', reading: 'おにぎり', key: 'omikuji.item.4' },
  { jp: '手紙', reading: 'てがみ', key: 'omikuji.item.5' },
  { jp: '電車', reading: 'でんしゃ', key: 'omikuji.item.6' },
  { jp: '花', reading: 'はな', key: 'omikuji.item.7' },
  { jp: '時計', reading: 'とけい', key: 'omikuji.item.8' },
  { jp: '鉛筆', reading: 'えんぴつ', key: 'omikuji.item.9' },
]

// FNV-1a: a small stable hash, so a given day always draws the same slip.
function hash(text) {
  let h = 0x811c9dc5
  for (const c of text) {
    h ^= c.codePointAt(0)
    h = Math.imul(h, 0x01000193) >>> 0
  }
  return h
}

// '2026-12-01' -> { fortune, item }, the same all day.
export function omikujiFor(dayKey) {
  const h = hash(`omikuji:${dayKey}`)
  return {
    fortune: FORTUNES[h % FORTUNES.length],
    item: LUCKY_ITEMS[Math.floor(h / FORTUNES.length) % LUCKY_ITEMS.length],
  }
}

// Local calendar day as 'YYYY-MM-DD'.
export function dayKey(date = new Date()) {
  const p = (n) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${p(date.getMonth() + 1)}-${p(date.getDate())}`
}

// ---- Companions --------------------------------------------------------------------------------

// Role and hint (how to meet them) in the dictionaries: companion.<id>.role, companion.<id>.hint.
export const COMPANIONS = [
  { id: 'kon', art: 'kon-a', jp: 'コン', name: 'Kon', themes: [] },
  { id: 'ken', art: 'ken', jp: 'ケン', name: 'Ken', themes: ['quotidien', 'voyage'] },
  { id: 'yuki', art: 'yuki', jp: 'ユキ', name: 'Yuki', themes: ['thé'] },
  { id: 'obaachan', art: 'obaachan', jp: 'おばあちゃん', name: 'Obaachan', themes: ['cuisine'] },
  { id: 'gensan', art: 'gensan', jp: '源さん', name: 'Gen-san', themes: ['histoire', 'culture'] },
]

// The companion who tells stories of this theme (Ken by default).
export function companionForTheme(theme) {
  return COMPANIONS.find((c) => c.themes.includes(theme)) ?? COMPANIONS[1]
}

// Companions with `met`: Kon from the start, the others once one of their stories is read.
export function companionsMet(stories = []) {
  const readThemes = new Set(stories.filter((s) => s.read).map((s) => s.theme))
  return COMPANIONS.map((c) => ({ ...c, met: c.id === 'kon' || c.themes.some((t) => readThemes.has(t)) }))
}

// Backdrops drawn for story themes so far. More come with the Edo workshop and the tea room.
const STORY_SCENES = { cuisine: 'scene-cuisine' }

export function storyScene(theme) {
  return STORY_SCENES[theme] ?? null
}

// A story theme as shown ("cuisine" -> "cooking"); the server sends the French theme as a key.
export function themeLabel(theme) {
  return has(`theme.${theme}`) ? t(`theme.${theme}`) : (theme ?? '')
}
