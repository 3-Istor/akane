// Les jumeaux (Labo switch `twins`): groups of look-alike words contrasted once each is known.
// The server builds the rounds (GET /api/twins/today, /api/twins/{key}) and judges them (POST /api/twins/rounds);
// this holds the small pure helpers of the screens and the Labo demo.

export const INTERVALS = [1, 3, 7, 14, 30]
const DAY_MS = 86_400_000

export function isTwinRound(r) {
  return Boolean(
    r &&
      typeof r.key === 'string' &&
      Array.isArray(r.words) &&
      r.words.length >= 2 &&
      r.words.length <= 4 &&
      Array.isArray(r.questions) &&
      r.questions.length >= 3 &&
      r.questions.length <= 6,
  )
}

export const answerOf = (question, chosen) => ({ kind: question.kind, target: question.target, chosen })

// What the server answers for a group played for the first time (the demo never sends anything).
export function localResult(answers) {
  const correct = answers.filter((a) => a.chosen === a.target).length
  const step = correct === answers.length ? 1 : 0
  return { correct, total: answers.length, step, interval_days: INTERVALS[step] }
}

export const promptKey = (kind) => `twins.ask.${kind}`

export const groupTitle = (group) => (group?.words ?? []).map((w) => w.jp).join('・')

export const twinHref = (key) => `#/jumeaux/${encodeURIComponent(key)}`

export function dueLabel(group, now = new Date()) {
  if (group.due_now || !group.due) return { key: 'twins.dueNow' }
  const n = Math.max(1, Math.ceil((new Date(group.due).getTime() - now.getTime()) / DAY_MS))
  return { key: 'twins.dueIn', n }
}

export const wordsClass = (n) => `twins-words twins-words--${n}`

export function previewGroups(groups, max = 3) {
  return [...(groups ?? [])].sort((a, b) => Number(b.due_now) - Number(a.due_now)).slice(0, max)
}

// ---------------------------------------------------------------- the Labo demo

const MEALS = [
  { slug: 'asagohan', jp: '朝ご飯', reading: 'あさごはん', key: '朝', keyword: 'demo.twins.kw.asa', meaning: 'demo.twins.asa' },
  { slug: 'hirugohan', jp: '昼ご飯', reading: 'ひるごはん', key: '昼', keyword: 'demo.twins.kw.hiru', meaning: 'demo.twins.hiru' },
  { slug: 'bangohan', jp: '晩ご飯', reading: 'ばんごはん', key: '晩', keyword: 'demo.twins.kw.ban', meaning: 'demo.twins.ban' },
]

const SHARED_KANA = new Set(['ご', 'は', 'ん'])

// The three meals, as the server would serve them, with the texts of the current language.
export function demoRound(t) {
  const words = MEALS.map((m) => ({
    slug: m.slug,
    jp: m.jp,
    reading: m.reading,
    meaning: t(m.meaning),
    parts: [...m.jp].map((c) => ({ t: c, shared: c !== m.key })),
    reading_parts: [...m.reading].map((c, i) => ({ t: c, shared: i >= 2 && SHARED_KANA.has(c) })),
    keys: [{ char: m.key, meaning: t(m.keyword) }],
  }))
  const choices = (jp) => MEALS.map((m) => ({ slug: m.slug, label: jp ? m.jp : t(m.meaning), jp }))
  const [asa, hiru, ban] = words
  return {
    key: 'asagohan+bangohan+hirugohan',
    origin: 'curated',
    yours: false,
    hook: t('demo.twins.hook'),
    words,
    questions: [
      { kind: 'meaning', target: hiru.slug, prompt: hiru.meaning, choices: choices(true) },
      { kind: 'reading', target: ban.slug, prompt: ban.reading, audio: ban.slug, choices: choices(true) },
      { kind: 'word', target: asa.slug, prompt: asa.jp, choices: choices(false) },
      { kind: 'sentence', target: hiru.slug, prompt: '＿＿にうどんを食べます。', hint: t('demo.twins.sentence'), choices: choices(true) },
      { kind: 'meaning', target: ban.slug, prompt: ban.meaning, choices: choices(true) },
    ],
  }
}
