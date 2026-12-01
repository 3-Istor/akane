// The world around the lessons: time of day at the shrine, Kon's anecdotes, the daily omikuji,
// and the companions met through the stories. Pure functions, tested in universe.test.js.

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

// What Kon's shrine says when you arrive. `jp` is read aloud in kana, `fr` is its meaning.
export const GREETINGS = {
  matin: { jp: 'おはよう', fr: 'Bonjour (le matin)' },
  jour: { jp: 'こんにちは', fr: 'Bonjour' },
  soir: { jp: 'こんばんは', fr: 'Bonsoir' },
  nuit: { jp: 'こんばんは', fr: 'Bonsoir, il se fait tard' },
}

// ---- Kon's anecdotes ---------------------------------------------------------------------------

export const FACTS = [
  "Les renards ne sont pas Inari : ce sont ses messagers. Inari veille sur le riz, les récoltes et le commerce.",
  "コン (kon), c'est le cri du renard en japonais. D'où le nom de Kon.",
  "Les inari-zushi, ces poches de tofu frit farcies de riz, portent le nom d'Inari : on dit que les renards adorent le tofu frit.",
  "Le sanctuaire Fushimi Inari, à Kyoto, aligne des milliers de torii vermillon, offerts par des familles et des entreprises.",
  "Aux sanctuaires d'Inari, les plaques à vœux ema ont souvent la forme d'une tête de renard. On y dessine son visage.",
  "Selon les légendes, plus un renard vieillit, plus il gagne de queues, jusqu'à neuf.",
  "Un omikuji qui annonce une mauvaise fortune se noue sur place : on laisse la malchance au sanctuaire.",
  "茜 (akane) est la garance, une plante dont la racine donne une teinture rouge. 茜色, c'est le rouge du ciel au couchant.",
  "Le matcha est du thé vert en poudre, battu à l'eau chaude avec un petit fouet en bambou, le chasen.",
  "On dit いただきます avant de manger et ごちそうさま après, pour remercier de ce qu'on reçoit.",
  "Edo est l'ancien nom de Tokyo. En 1868, la ville est rebaptisée 東京, « la capitale de l'Est ».",
  "振り仮名 (furigana), ce sont les petits kana posés au-dessus des kanji pour en donner la lecture.",
  "Les lanternes de pierre tōrō sont arrivées au Japon avec le bouddhisme, depuis la Chine, avant d'orner aussi les sanctuaires.",
  "Le shiba inu est le plus petit des six chiens de race originaires du Japon.",
]

// The next anecdote after `index`, wrapping round.
export function nextFact(index) {
  return (index + 1) % FACTS.length
}

// ---- Omikuji -----------------------------------------------------------------------------------

export const FORTUNES = [
  { rank: '大吉', rankReading: 'だいきち', rankFr: 'Grande chance', jp: '今日は何でもできます。', reading: 'きょうは なんでも できます。', fr: "Aujourd'hui, tu peux tout faire." },
  { rank: '大吉', rankReading: 'だいきち', rankFr: 'Grande chance', jp: '新しい言葉が友だちになります。', reading: 'あたらしい ことばが ともだちに なります。', fr: 'Les mots nouveaux deviennent des amis.' },
  { rank: '大吉', rankReading: 'だいきち', rankFr: 'Grande chance', jp: '茜色の空がきれいです。', reading: 'あかねいろの そらが きれいです。', fr: 'Le ciel couleur garance est beau.' },
  { rank: '中吉', rankReading: 'ちゅうきち', rankFr: 'Belle chance', jp: 'ゆっくり行きましょう。', reading: 'ゆっくり いきましょう。', fr: 'Allons-y doucement.' },
  { rank: '中吉', rankReading: 'ちゅうきち', rankFr: 'Belle chance', jp: 'お茶を飲んで、休みましょう。', reading: 'おちゃを のんで、やすみましょう。', fr: 'Bois un thé et repose-toi.' },
  { rank: '中吉', rankReading: 'ちゅうきち', rankFr: 'Belle chance', jp: '読めば読むほど、楽しくなります。', reading: 'よめば よむほど、たのしく なります。', fr: 'Plus tu lis, plus ça devient amusant.' },
  { rank: '小吉', rankReading: 'しょうきち', rankFr: 'Petite chance', jp: '一つずつ覚えましょう。', reading: 'ひとつずつ おぼえましょう。', fr: 'Retenons les mots un par un.' },
  { rank: '小吉', rankReading: 'しょうきち', rankFr: 'Petite chance', jp: '間違いは先生です。', reading: 'まちがいは せんせいです。', fr: 'Les erreurs sont des professeurs.' },
  { rank: '吉', rankReading: 'きち', rankFr: 'Chance', jp: '明日もここで待っています。', reading: 'あしたも ここで まっています。', fr: "Je t'attends ici demain aussi." },
  { rank: '吉', rankReading: 'きち', rankFr: 'Chance', jp: 'おいしい物を食べてください。', reading: 'おいしい ものを たべてください。', fr: 'Mange quelque chose de bon.' },
  { rank: '吉', rankReading: 'きち', rankFr: 'Chance', jp: '散歩に行きませんか。', reading: 'さんぽに いきませんか。', fr: 'Et si on allait se promener ?' },
  { rank: '末吉', rankReading: 'すえきち', rankFr: 'Chance à venir', jp: '小さい一歩も一歩です。', reading: 'ちいさい いっぽも いっぽです。', fr: 'Un petit pas reste un pas.' },
]

// Like real omikuji, a lucky item.
export const LUCKY_ITEMS = [
  { jp: 'お茶', reading: 'おちゃ', fr: 'le thé' },
  { jp: 'ラーメン', reading: 'ラーメン', fr: 'les ramen' },
  { jp: '傘', reading: 'かさ', fr: 'un parapluie' },
  { jp: '本', reading: 'ほん', fr: 'un livre' },
  { jp: 'おにぎり', reading: 'おにぎり', fr: 'un onigiri' },
  { jp: '手紙', reading: 'てがみ', fr: 'une lettre' },
  { jp: '電車', reading: 'でんしゃ', fr: 'le train' },
  { jp: '花', reading: 'はな', fr: 'une fleur' },
  { jp: '時計', reading: 'とけい', fr: 'une montre' },
  { jp: '鉛筆', reading: 'えんぴつ', fr: 'un crayon' },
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

export const COMPANIONS = [
  { id: 'kon', art: 'kon-a', jp: 'コン', name: 'Kon', role: "Renard d'Inari, gardien du sanctuaire", themes: [], hint: '' },
  { id: 'ken', art: 'ken', jp: 'ケン', name: 'Ken', role: 'Shiba inu, étudiant à Tokyo', themes: ['quotidien', 'voyage'], hint: 'Lis une histoire du quotidien ou de voyage.' },
  { id: 'yuki', art: 'yuki', jp: 'ユキ', name: 'Yuki', role: 'Lapine blanche, amoureuse du thé', themes: ['thé'], hint: 'Lis une histoire sur le thé.' },
  { id: 'obaachan', art: 'obaachan', jp: 'おばあちゃん', name: 'Obaachan', role: 'Grand-mère tanuki, reine de la cuisine', themes: ['cuisine'], hint: 'Lis une histoire de cuisine.' },
  { id: 'gensan', art: 'gensan', jp: '源さん', name: 'Gen-san', role: "Hibou, lanternier d'Edo", themes: ['histoire', 'culture'], hint: "Lis une histoire d'Edo ou de culture." },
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
