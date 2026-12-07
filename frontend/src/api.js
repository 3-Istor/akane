import { adoptServerLanguage, getLanguage } from './i18n/index.js'
import { adoptServerSound } from './lib/sfx.js'

export class ApiError extends Error {
  constructor(status, detail) {
    super(typeof detail === 'string' ? detail : `Error ${status}`)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}

// One fetch and its raw answer -> {res, text}; a network failure is ApiError(0, 'offline').
// The field measures (lib/rum.js) hear each API call's duration, once they are started; the usage measures excepted.
let timing = null
export const setTiming = (fn) => {
  timing = fn
}

async function send(path, init) {
  let res
  const t0 = performance.now()
  try {
    res = await fetch(`/api${path}`, init)
  } catch {
    throw new ApiError(0, 'offline')
  }
  if (res.type === 'opaqueredirect') throw new ApiError(401, 'session')
  const text = await res.text()
  if (timing && res.ok && path !== '/events' && path !== '/time') timing(path, performance.now() - t0)
  return { res, text }
}

// GETs of the same path (and language) made while one is on its way share it: App and Home, two cards of one screen,
// React's StrictMode remount in development. Each caller parses its own copy, so none can change another's data. A
// write (any other method) ends the sharing: a GET asked after it gets its own request.
const getsInFlight = new Map()

// The data of the tabs (Lire, Pratiquer, Moi), kept a short while (docs/superpowers/specs/2026-12-05-fluidite-design.md,
// « deuxième passe »): Home fetches it when idle, so a tab is drawn with its data inside the move (no data arriving
// mid-slide), then refreshed on show; an answer that did not change draws nothing again. In memory only (never on the
// device), per language; any write but the usage measures drops it all (a review changes the numbers).
export const KEPT_PATHS = new Set(['/me', '/stats', '/stories', '/map'])
const KEPT_MS = 10 * 60 * 1000
const QUIET_WRITES = new Set(['/events', '/time'])
const kept = new Map() // `${lang} ${path}` -> {at, text, v}
let keptVersion = 0
let writes = 0 // a GET sent before a write ended is never kept

function keep(path, text, now = Date.now()) {
  if (!KEPT_PATHS.has(path)) return
  const key = `${getLanguage()} ${path}`
  const old = kept.get(key)
  kept.set(key, { at: now, text, v: old && old.text === text ? old.v : ++keptVersion })
}

// -> {data (a copy), v} of a kept answer younger than `maxAge`, else null.
export function peekKept(path, maxAge = KEPT_MS, now = Date.now()) {
  const entry = kept.get(`${getLanguage()} ${path}`)
  if (!entry || now - entry.at > maxAge) return null
  return { data: JSON.parse(entry.text), v: entry.v }
}

// Fetches a kept path unless an answer younger than `maxAge` is there. Never rejects.
export function prefetchKept(path, maxAge = 60 * 1000) {
  if (peekKept(path, maxAge)) return Promise.resolve()
  return request('GET', path).then(
    () => {},
    () => {},
  )
}

// GET of a kept path -> {data, v}: `v` changes only when the answer does.
export async function getKept(path) {
  const data = await request('GET', path)
  return { data, v: kept.get(`${getLanguage()} ${path}`)?.v ?? 0 }
}

// The count of writes so far: an answer asked before a write ended is never kept (seedKept's `since`).
export const writeCount = () => writes

// An answer that came inside another one (GET /api/home brings /me), kept as if asked; `since` (writeCount() when it
// was asked): not kept when a write ended meanwhile (a setting saved while Home was on its way).
export function seedKept(path, data, since = writes) {
  if (since !== writes) return
  if (data !== undefined && data !== null) keep(path, JSON.stringify(data))
}

export function dropKept() {
  kept.clear()
}

export async function request(method, path, body, { keepalive = false } = {}) {
  // redirect: 'manual' so an expired SSO session (redirect to the login page)
  // surfaces as an opaque redirect instead of a CORS failure that looks offline.
  const init = {
    method,
    credentials: 'same-origin',
    redirect: 'manual',
    // The language the app shows: the server answers in it unless the profile says otherwise.
    headers: { Accept: 'application/json', 'Accept-Language': getLanguage() },
  }
  // keepalive: the request outlives the page (usage events sent as the tab is hidden).
  if (keepalive) init.keepalive = true
  if (body !== undefined) {
    init.headers['Content-Type'] = 'application/json'
    init.body = JSON.stringify(body)
  }
  let sent
  if (method === 'GET' && body === undefined) {
    const key = `${getLanguage()} ${path}`
    sent = getsInFlight.get(key)
    if (!sent) {
      const mine = send(path, init).finally(() => {
        if (getsInFlight.get(key) === mine) getsInFlight.delete(key)
      })
      sent = mine
      getsInFlight.set(key, sent)
    }
  } else {
    // A write may change what a GET on its way answers: a GET asked from now on, or once the write is answered,
    // never joins one sent before it.
    getsInFlight.clear()
    const quiet = QUIET_WRITES.has(path)
    if (!quiet) {
      kept.clear()
      writes++
    }
    sent = send(path, init).finally(() => {
      getsInFlight.clear()
      if (!quiet) {
        kept.clear()
        writes++
      }
    })
  }
  const epoch = writes
  const { res, text } = await sent
  let data = null
  if (text) {
    try {
      data = JSON.parse(text)
    } catch {
      data = text
    }
  }
  if (!res.ok) {
    const detail = data && typeof data === 'object' && 'detail' in data ? data.detail : data
    throw new ApiError(res.status, detail ?? res.statusText)
  }
  if (method === 'GET' && epoch === writes && data && typeof data === 'object') keep(path, JSON.stringify(data))
  return data
}

// -> {display_name, new_per_day, reading_per_day, placement_done, language: 'fr'|'en'|null,
//     is_admin: bool, flags: {golden: bool, hint: bool}, sound_effects: bool} (is_admin, flags and
//     sound_effects missing on an older backend)
// The profile's language and sound setting are applied at once (null language: the device's).
// Calls made while one is on its way share it (App and Home both ask at start): one request, not two (see request).
export const getMe = () => request('GET', '/me').then(adoptServerLanguage).then(adoptServerSound)

// {new_per_day?: 0..30, reading_per_day?: 0..20, flags?: {golden?: bool, hint?: bool}, sound_effects?: bool} (a bare number is
// new_per_day; flags are merged with the stored ones) -> same shape as getMe
export const updateSettings = (settings) =>
  request('PATCH', '/me/settings', typeof settings === 'number' ? { new_per_day: settings } : settings).then(adoptServerSound)

// -> {due: Card[], new: Card[], story: {slug, title_jp, title_fr, theme, mystery: string | null} | null, completed_today}
// Card: {card_id, kind: 'meaning'|'reading', is_new, item: {slug, jp, reading, meaning_fr, pos, example_jp, example_fr}, intervals: {"1".."4": seconds}}
export const startSession = () => request('POST', '/session/start')

// The day's session asked for early: Home's session button calls it at `pointerdown`, so the answer is on its way
// while the finger lifts and the screen slides in. POST /api/session/start is idempotent within a Paris day (it
// resumes the day's session), so an early answer is the one the Session screen would get. The learner's kept /me is
// read first, since the write drops what is kept, and handed over with it. Taken once, and only while fresh.
const EARLY_MS = 10 * 1000
let early = null // {at, sent, me, tap}

export function startSessionEarly(now = Date.now()) {
  if (early?.sent && now - early.at < EARLY_MS) return
  const me = peekKept('/me')?.data ?? null
  const sent = startSession()
  sent.catch(() => {})
  early = { at: now, sent, me, tap: performance.now() }
}

const fresh = (now) => (early && now - early.at < EARLY_MS ? early : null)

// The learner's /me as kept now, else as it was kept just before an early start dropped it (null when none). Never
// consumes anything: the Session screen and what it draws (debut/Lazy.jsx) read it as they mount.
export function keptMe(now = Date.now()) {
  return peekKept('/me', undefined, now)?.data ?? fresh(now)?.me ?? null
}

// When Home's button was pressed for the session being drawn (performance.now()), else null: the field measure of
// the first card (lib/rum.js) starts there.
export const sessionTapAt = (now = Date.now()) => fresh(now)?.tap ?? null

// The early start's answer when there is a fresh one (taken once: a later visit asks again), else a new start.
export function claimSessionStart(now = Date.now()) {
  const sent = fresh(now)?.sent ?? null
  if (early) early.sent = null // the /me stays, for what the screen draws as it mounts
  return sent ?? startSession()
}

// rating 1..4, typed: the reading typed on a reading card (omitted otherwise)
// extras: {confident?: bool, first_typed?: string} on a typed reading (golden error, hint), from reviewExtras
// -> {card_id, due, became_solid, solid_count, verdict?: 'correct'|'close'|'wrong', golden: bool}
export const review = (cardId, rating, durationMs, typed, extras) =>
  request('POST', '/reviews', {
    card_id: cardId,
    rating,
    duration_ms: durationMs ?? null,
    ...(typed != null && typed !== '' ? { typed: typed.slice(0, 40), ...(extras ?? {}) } : {}),
  })

// Judges a typed reading without saving anything (the hint before the answer).
// -> {verdict: 'correct'|'close'|'wrong', hint: string|null}; 404 for another learner's card, 422 for a meaning card
export const checkReview = (cardId, typed) =>
  request('POST', '/reviews/check', { card_id: cardId, typed: String(typed ?? '').slice(0, 40) })

// -> {days: bool[7], done, goal, unlocked: AchievementBrief[]}
// AchievementBrief: {key, kanji, title_fr, unlocks: [{kind, id, label_fr}]}; review, finishStory and postPlacement carry `unlocked` too.
export const completeSession = () => request('POST', '/session/complete')

// -> {items: [{slug, jp, reading}]}
export const getPlacement = () => request('GET', '/placement')

// -> {known_count, recognized_count}
export const postPlacement = (known, unknown, recognized = []) =>
  request('POST', '/placement', { known, unknown, recognized })

// -> [{slug, title_jp, title_fr, theme, level, read}]
export const listStories = () => request('GET', '/stories')

// -> {slug, title_jp, title_fr, theme, level, segments: [{t, r?, g?, s?}], translation_fr, word_slugs, words,
//     fade: {slug: 'pale'|'gone'}, pretest: [{word, jp, reading, choices, answer}],
//     quiz: [{kind, q, choices, answer, seg}] | null, mystery: {q, a, seg} | null}
export const getStory = (slug) => request('GET', `/stories/${encodeURIComponent(slug)}`)

// wordSlugs: only these words are added (those without a card yet); omitted -> every word of the story.
// kanjiSlugs: words known by ear whose kanji are new: only their reading card. -> {added, added_kanji}
export const finishStory = (slug, addWords, wordSlugs, kanjiSlugs) =>
  request('POST', `/stories/${encodeURIComponent(slug)}/finish`, {
    add_words: addWords,
    ...(wordSlugs ? { word_slugs: wordSlugs } : {}),
    ...(kanjiSlugs?.length ? { kanji_slugs: kanjiSlugs } : {}),
  })

// phase 'pre' (answers [{ref: word slug, choice}]) or 'post' (ref: question number) -> {results, right, total}
export const postStoryAnswers = (slug, phase, answers) =>
  request('POST', `/stories/${encodeURIComponent(slug)}/answers`, { phase, answers })

// -> {solid, solid_meaning, solid_reading, learning, meaning_learning, reading_learning, total_reviews, retention_30d, week: {days, done, goal}, per_day: [{day, reviews}],
//     lookups_30d: {reading, meaning}, top_lookups: [{slug, jp, reading, meaning_fr, count}]}
export const getStats = () => request('GET', '/stats')

// Item: {slug, jp, reading, meaning_fr, example_jp, example_fr}
// -> {repeated: [{item, typed, count, last_at}], confusions: [{item, confused_with, count, last_at}]}
export const getPitfalls = () => request('GET', '/pitfalls')

// Makes the reading cards of these words due now -> {updated}
// meaning: the meaning cards come back too (Mes erreurs, for the words that resist).
export const reviewPitfallsNow = (itemSlugs, { meaning = false } = {}) =>
  request('POST', '/pitfalls/review-now', meaning ? { item_slugs: itemSlugs, meaning: true } : { item_slugs: itemSlugs })

// body {kind: 'reading'|'meaning', item_slug?, story_slug?, segment_index?} -> 204
export const postLookup = (body) => request('POST', '/lookups', body)

// Fire-and-forget lookup log: never blocks the screen, failures are ignored except an expired session,
// which is handed to onExpired (the screen's usual "session expired" path).
export function logLookup(body, onExpired) {
  postLookup(body).catch((error) => {
    if (error?.status === 401) onExpired?.()
  })
}

// Fields named *_fr (meaning_fr, title_fr, label_fr...) carry the text in the language of the request.

// -> {nickname, display_name, character, bandana, accessory, background, language,
//     catalog: {characters, bandanas, accessories, backgrounds}: [{id, label_fr, unlocked, unlock_title_fr, hex?}]}
export const getProfile = () => request('GET', '/profile').then(adoptServerLanguage)

// body {nickname: string|null, character, bandana, accessory: string|null, background, language?: 'fr'|'en'|null}
// (language absent: unchanged) -> same as getProfile; 422 if locked
export const saveProfile = (body) => request('PUT', '/profile', body).then(adoptServerLanguage)

// -> {unlocked: AchievementBrief[] (fallen during this request),
//     achievements: [{key, kanji, title_fr, description_fr, group, unlocked_at|null, unlocks}]}
export const getAchievements = () => request('GET', '/achievements')

// Usage events, 1 to 20 per call: [{name, feature?, props?}] -> 204. Sent by lib/track.js only.
// Temps passé: [{day: 'YYYY-MM-DD' (Paris), activity, seconds}] -> {kept, today: {day, total, activities}}
export const postTime = (entries, { keepalive = false } = {}) => request('POST', '/time', { entries }, { keepalive })
// -> {day, total, activities: {session: seconds, ...}}
export const getTimeToday = () => request('GET', '/time/today')

export const postEvents = (events, { keepalive = false } = {}) => request('POST', '/events', { events }, { keepalive })

// Admins only (403 otherwise). days 1..180 ->
// {days, users: [{id, name, active_days, reviews, retention: number|null, retained_words, events: {"name[:feature]": n}}],
//  votes: {feature: {like, bof}}}
export const getAdminUsage = (days = 30) => request('GET', `/admin/usage?days=${encodeURIComponent(days)}`)
// -> {window, users: [{id, name, features: [{id, days, last, ever}]}]} and {window, metrics: [{metric, path, n, p50, p75, p95}], days}
export const getAdminFeatures = (days = 30) => request('GET', `/admin/features?days=${encodeURIComponent(days)}`)
export const getAdminPerf = (days = 7) => request('GET', `/admin/perf?days=${encodeURIComponent(days)}`)

// Ear dojo. -> {contrasts: string[], words: [{slug, jp, reading, meaning, accent: number|null, audio_slug: string|null}],
// pairs: [{id, contrast, words: string[]}]} (meaning in the language of the request)
export const getDojo = () => request('GET', '/dojo')

// -> {week_start, contrasts: [{contrast, week: {trials, correct}, last_week, total}], weeks: [{week_start, trials, correct}]}
export const getDojoProgress = () => request('GET', '/dojo/progress')

// trials: [{pair_id, kind: 'pick'|'odd', voice: string|null, target, answer}]; the server judges them.
// -> same shape as getDojoProgress; 403 when the ear_dojo switch is off
export const postDojoRound = (trials) =>
  request('POST', '/dojo/rounds', {
    trials: trials.map(({ pair_id, kind, voice, target, answer }) => ({ pair_id, kind, voice, target, answer })),
  })

// Le cap JLPT. Item: {id, level, section, type, stem, target, passage, question, options: string[4]} (never the answer).
// Estimate: {theta, se, n, reached, low, high, beyond, levels: {N5|N4|N3: {p, status: 'solid'|'in_progress'|'not_yet'}}}
// -> {last: {id, finished_at, overall: Estimate}|null, last_result: {overall, sections: {vocab|grammar|reading|listening: Estimate|null}}|null,
//     history: [{id, finished_at, overall}], in_progress: {id, answered}|null, next_test_at, weakest, bank: {N5, N4, N3}}
export const getJlpt = () => request('GET', '/jlpt')

// Starts a test, or resumes the one in progress.
// -> {id, started_at, finished_at, answered, min_items, max_items, item: Item|null, result?, answers?}
export const startJlptTest = () => request('POST', '/jlpt/tests')
export const getJlptTest = (id) => request('GET', `/jlpt/tests/${encodeURIComponent(id)}`)
// choice 0..3, or null for "I don't know" -> same shape as startJlptTest (item null and result set at the end)
export const answerJlptTest = (id, itemId, choice) =>
  request('POST', `/jlpt/tests/${encodeURIComponent(id)}/answer`, { item_id: itemId, choice })

// section 'vocab'|'grammar'|'reading', or omitted for the weakest -> {section, items: Item[8]}
// audio: for listening, the ids whose audio the app found (lib/jlpt.js loadListeningIndex).
export const getJlptDrill = (section, audio = null) => {
  const query = new URLSearchParams()
  if (section) query.set('section', section)
  if (audio !== null) query.set('audio', audio)
  const qs = query.toString()
  return request('GET', `/jlpt/drill${qs ? `?${qs}` : ''}`)
}
// -> {correct, answer, explanation_fr, word: {slug, jp, reading, meaning_fr}|null, can_add}
export const answerJlptDrill = (itemId, choice) => request('POST', '/jlpt/drill/answer', { item_id: itemId, choice })
// The word the item tests joins the reviews (from tomorrow) -> {added}
export const addJlptWord = (itemId) => request('POST', '/jlpt/drill/add-word', { item_id: itemId })

// ---- The village, la place and the idea box ----
// Person: {id, name: string|null (null: show a neutral name), avatar: {character, bandana, accessory, background}}
// Activity: {id: 'achievement:1'|'story:1'|'session:1', kind, user_id, at, achievement?: {key, kanji, title_fr},
//            story?: {slug, title_jp, title_fr}, reactions: [{reaction, count, mine}]}

// -> {me, learners: [Person & {me, since, seals, recent_seals: [{key, kanji, title_fr}], last_active}], activity: Activity[]}
export const getVillage = () => request('GET', '/village')

// -> Person & {me, since, sessions, stories_read, words_retained, achievements: [{key, kanji, title_fr, unlocked_at}],
//    companions: ['kon', ...], activity: Activity[]}; 404 for an unknown learner
export const getVillager = (id) => request('GET', `/village/${encodeURIComponent(id)}`)

// Adds the reaction, or takes it back -> {target, reactions}; 422 on one's own activity
export const react = (target, reaction) => request('POST', '/village/reactions', { target, reaction })

// after: the last message id held (0: the latest 50); since: the previous answer's cursor.
// -> {messages: [{id, author: Person, body, sticker, created_at, mine, can_delete}], deleted: [id], cursor}
export const getPlace = (after = 0, since) => {
  const q = new URLSearchParams({ after: String(after) })
  if (since) q.set('since', since)
  return request('GET', `/place?${q}`)
}

// {body?: string (500 at most), sticker?: id} -> the message (201); 429 when sending too fast
export const postMessage = (message) => request('POST', '/place', message)

// Own message, or any for an admin -> 204; 403 otherwise
export const deleteMessage = (id) => request('DELETE', `/place/${encodeURIComponent(id)}`)

// -> {is_admin, ideas: [{id, author: Person, body, category, mood, screen, status, votes, voted, mine, can_delete, created_at}]}
export const getIdeas = () => request('GET', '/ideas')

// {body, category?: 'idee'|'souci'|'contenu'|'autre', mood?: 'joie'|'bof'|'gene'|'coeur', screen?} -> the idea (201)
export const postIdea = (idea) => request('POST', '/ideas', idea)

// +1 or take it back -> the idea; 422 on one's own idea
export const voteIdea = (id, on) => request(on ? 'PUT' : 'DELETE', `/ideas/${encodeURIComponent(id)}/vote`)

// Admins only: status 'nouvelle'|'prevue'|'faite'|'pas_pour_nous' -> the idea; 403 otherwise
export const setIdeaStatus = (id, status) => request('PATCH', `/ideas/${encodeURIComponent(id)}`, { status })

// Own idea, or any for an admin -> 204
export const deleteIdea = (id) => request('DELETE', `/ideas/${encodeURIComponent(id)}`)

// ---------------------------------------------------------------- Kon apprend, la veillée, l'expédition (Labo)

// -> {mistake: null | {answer_id, kind: 'golden'|'confusion'|'typo', word: {slug, jp, meaning_fr}, kon_reading,
//     choices: string[], confused_with: {jp, meaning_fr} | null}}: one of the learner's own recent mistakes, once a day
export const getKonMistake = () => request('GET', '/kon/mistake')

// via: 'choice' | 'typed' -> {verdict: 'correct'|'close'|'wrong', reading, kon_reading}; no card changes
export const postKonLesson = (answerId, typed, via) =>
  request('POST', '/kon/lessons', { answer_id: answerId, typed: String(typed ?? '').slice(0, 40), via })

// -> {available, reason: null|'off'|'too_early'|'not_done'|'nothing'|'done', words: VigilWord[], morning: VigilWord[]}
// VigilWord: {slug, jp, reading, meaning_fr, example_jp, example_fr, why: 'new'|'missed'}
export const getVigil = () => request('GET', '/vigil')
export const postVigil = () => request('POST', '/vigil')
export const postVigilMorning = () => request('POST', '/vigil/morning')

// -> {slug, title, groups: [{id, name, jp, words: [{slug, jp, reading, meaning_fr, example_jp, example_fr,
//     in_game, first_night, in_reviews}]}], total, added}
export const getSurvival = () => request('GET', '/survival')
// -> {added}: three a day from tomorrow
export const addSurvivalWords = (slugs) => request('POST', '/survival/words', { slugs })
// -> {entries: [{id, words: [{text, match: {slug, jp, reading, meaning_fr} | null}], note, created_at}]}
export const getExpeditionLog = () => request('GET', '/survival/log')
export const postExpeditionLog = (words, note) => request('POST', '/survival/log', { words, note })
export const deleteExpeditionLog = (id) => request('DELETE', `/survival/log/${encodeURIComponent(id)}`)

// La boucle de nuit.
// -> {selected: bool, opted_out: bool, plan: {day, message, blocks: [{id, kind, arg, href, title_jp?}],
//     focus: [{id, jp, reading}]} | null}
export const getNightPlan = () => request('GET', '/night-plan')

// Le carnet de Kon (switch kon_notebook, 403 off). -> {selected, opted_out, today: {day, message, blocks, focus:
//     [{id, slug, jp, reading, state}], findings: [{index, code, family, claim, items, family_evidence, disagreed}]}
//     | null, yesterday, unknowns, history, recurring, extra: {answered_today} | null}
export const getCarnet = () => request('GET', '/carnet')
// "Ça ne me parle pas" on one finding. -> {day, index, disagreed}
export const disagreeFinding = (day, index) => request('POST', '/carnet/disagree', { day, index: Number(index) })
// Le petit plus de Kon (switch kon_extra, 403 off). -> {available, reason, items: [{key, form, item_id, prompt,
//     choices: [{value, label}]}], words: [{id, slug, jp, reading, meaning, due}], answered_today}
export const getKonExtra = () => request('GET', '/kon-extra')
// -> {key, ok, verdict, right, right_label, reading}; never a review, never a card moved.
export const answerKonExtra = (key, answer) => request('POST', '/kon-extra/answers', { key, answer: String(answer ?? '') })

// Admins only (403 otherwise). -> {users: [{id, name, ai_plan, opted_out, plans, followed, avg_tokens,
//     last_day, last_rationale}], total_tokens_per_night}
export const getAdminNight = () => request('GET', '/admin/night')

// -> the user's row, as in getAdminNight
export const setAdminNight = (userId, aiPlan) => request('PUT', `/admin/night/${Number(userId)}`, { ai_plan: Boolean(aiPlan) })

// Admins only. The outcome of past plans by version of the agent's instructions.
// -> {since, outcome_days, versions: [{prompt_version, plans, complete, followed, followed_rate, focus_n, focus_ok,
//     focus_rate, others_n, others_ok, others_rate, story_planned, story_read, wrong_before, wrong_after}],
//     plans: [{plan_id, user_id, name, day, prompt_version, model, est_tokens, blocks, focus_count, complete,
//     followed, seen, session_done, focus: {n, ok, rate}, others: {n, ok, rate}, wrong_before, wrong_after,
//     story: {slug, read} | null}]}
export const getAdminNightEval = () => request('GET', '/admin/night/eval')

// The traces export (digest, plan, version, outcome), opened in the admin's browser as JSON.
export const adminNightTracesUrl = (since) =>
  `/api/admin/night/traces${since ? `?since=${encodeURIComponent(since)}` : ''}`
// ---- Les kanji (switch `kanji`) ----
// -> {kanji: [{char, meaning, strokes: n, met, solid}]}, in order of the most frequent word that uses each
export const getKanjiList = () => request('GET', '/kanji')

// -> {char, meaning, on: string[], kun: string[], strokes: string[] (SVG paths, 109 x 109 box, KanjiVG), met,
//     components: [{char, meaning, original, phonetic, page: string|null}],
//     words: [{slug, jp, reading, meaning, status: 'solid'|'learning'|null}],
//     families: [{phonetic, phonetic_meaning, role: 'member'|'head', reading, same, near, near_readings, total,
//                 members: [{char, on, meaning, match: 'same'|'near'|'other', in_akane, met}]}],
//     guess: {family, known: string[], choices: string[]} | null}; 404 for a kanji outside Akane's words
// Kept a few minutes per kanji and language: going back and forth between a kanji and its components or its
// family (the sheet's "back" trail) asks the server once. A failure is not kept.
export const KANJI_CACHE_MS = 5 * 60 * 1000
const kanjiCache = new Map()
export function getKanji(char, now = Date.now()) {
  const key = `${getLanguage()}:${char}`
  const hit = kanjiCache.get(key)
  if (hit && now - hit.at < KANJI_CACHE_MS) return hit.promise
  const promise = request('GET', `/kanji/${encodeURIComponent(char)}`)
  kanjiCache.set(key, { at: now, promise })
  promise.catch(() => {
    if (kanjiCache.get(key)?.promise === promise) kanjiCache.delete(key)
  })
  return promise
}
export const clearKanjiCache = () => kanjiCache.clear()

// Pourquoi ce mot ? -> {words: [slug]}: the words with an explanation of their origin (Wiktionary). Asked once per
// visit (the list only changes with a release); a failure is not kept.
let originIndex = null
export function getWordOriginIndex() {
  originIndex ??= request('GET', '/origins/words').catch((e) => {
    originIndex = null
    throw e
  })
  return originIndex
}
// -> {slug, literal: string|null, text, src}; 404 when the word has no explanation
export const getWordOrigin = (slug) => request('GET', `/origins/words/${encodeURIComponent(slug)}`)

// Écrire pour de vrai (switch `writing`; 403 when off).
// -> {sentences: [{id, story_slug, story_title, text, tokens: [{t, r, accept_kana}], fr}]}: short sentences of read stories.
export const getWritingSentences = (story) =>
  request('GET', `/writing/sentences${story ? `?story=${encodeURIComponent(story)}` : ''}`)
// -> {words: [{slug, jp, reading, meaning, accept_kana}]}: the learner's words, or those with one of `kanji`.
export const getWritingWords = (kanji = []) =>
  request('GET', `/writing/words${kanji.length ? `?kanji=${encodeURIComponent(kanji.join(','))}` : ''}`)
// chars: [{char, ok}] as judged on the device -> the misses, as GET /writing/misses.
export const postWritingAttempt = (exercise, chars) => request('POST', '/writing/attempts', { exercise, chars })
// Écrire, pas à pas: the learner's own rating (1..4) of a written item after its last step; `shadow`: the shadow was
// shown from memory (the server caps the rating). -> {key, stage, rating, due}
export const postWritingReview = (key, rating, shadow) => request('POST', '/writing/reviews', { key, rating, shadow })
// -> {kanji: [{char, misses, attempts, meaning}], kana: [{char, misses, attempts}]}: missed often, private.
export const getWritingMisses = () => request('GET', '/writing/misses')
// Écrire, le parcours: the day's slot (the cards due, then new kanji, an expression, a sentence) and its parts.
export const getWritingToday = () => request('GET', '/writing/today')
// The session's slot is over for this Paris day, on every device (action: skip | elsewhere | stop | done | budget).
export const closeWritingSlot = (action) => request('POST', '/writing/today/close', { action })
export const getWritingKanji = (char) => request('GET', `/writing/kanji${char ? `?char=${encodeURIComponent(char)}` : ''}`)
export const getWritingExpressions = () => request('GET', '/writing/expressions')
// Les jumeaux (Labo switch `twins`). -> {round: {key, origin, yours, hook, words, questions} | null}
export const getTwinsToday = () => request('GET', '/twins/today')
// -> {groups: [{key, origin, yours, words: [{slug, jp, reading, meaning}], step, due, due_now}], waiting} (403: off)
export const getTwins = () => request('GET', '/twins')
// A practice round on a ready group (404 unknown, 409 not ready yet, 403 off)
export const getTwinGroup = (key) => request('GET', `/twins/${encodeURIComponent(key)}`)
// {key, source: 'session'|'practice', answers: [{kind, target, chosen}]} -> {correct, total, step, interval_days, due}
export const postTwinRound = (key, source, answers) => request('POST', '/twins/rounds', { key, source, answers })
// L'atelier des composants (Labo switch `atelier`): the session's lesson or round, or null.
export const getAtelierToday = () => request('GET', '/atelier/today')
export const getAtelier = () => request('GET', '/atelier')
export const getAtelierRound = (c, kind) => request('GET', `/atelier/${encodeURIComponent(c)}${kind ? `?kind=${kind}` : ''}`)
export const postAtelierCheck = (body) => request('POST', '/atelier/check', body)
export const postAtelierRound = (body) => request('POST', '/atelier/rounds', body)
export const postAtelierLater = (component) => request('POST', '/atelier/later', { component })
// The learner's own story for a kanji (empty: back to Akane's) -> {kanji, own_story}
export const putAtelierStory = (kanji, text) => request('PUT', `/atelier/stories/${encodeURIComponent(kanji)}`, { text })
// Parler pour de vrai (flag speaking).
// -> {on, scenes: [{slug, icon, jp, title, place, tasks, done, stuck, stories: [{slug, title}]}],
//     suggestion: {scene, title, story_slug, story_title} | null}
export const getScenes = () => request('GET', '/scenes')
// Les épisodes (docs/superpowers/specs/2026-12-06-episodes-design.md).
// -> {arcs: [{id, season, title_jp, title_fr, line_fr, episodes: [{id, n, status, wait?, title_jp?, ...}]}], session_done}
export const getEpisodes = () => request('GET', '/episodes')
// -> {id, n, arc, title_jp, title_fr, summary_fr, status, cast, scenes: [{id, caption, decor, cast, beats}], fade, next}
export const getEpisode = (id) => request('GET', `/episodes/${encodeURIComponent(id)}`)
export const startEpisode = (id) => request('POST', `/episodes/${encodeURIComponent(id)}/start`)
// -> {ok, reply: [line], answer?}: the right option's id after two misses
export const chooseInEpisode = (id, beat, answer, attempt) =>
  request('POST', `/episodes/${encodeURIComponent(id)}/choices/${encodeURIComponent(beat)}`, { answer, attempt })
export const finishEpisode = (id) => request('POST', `/episodes/${encodeURIComponent(id)}/finish`)
// -> the scene with role, tip and items: [{id, prompt, cue, answers, distractors, words, note, last, tries}]
export const getScene = (slug) => request('GET', `/scenes/${encodeURIComponent(slug)}`)
// rating: 'easy' | 'hesitated' | 'stuck'; mode: 'tiles' | 'typing'. No FSRS change.
export const rateSceneTask = (slug, task, rating, correct, mode) =>
  request('POST', `/scenes/${encodeURIComponent(slug)}/ratings`, { task, rating, correct, mode })
// -> {prompt, web_url, app_url, level, words}: the text to open in the learner's own Claude.
// Et maintenant ?: suggestions once the day's session is done; `dojoAudio`: the ear dojo's voices are there.
export const getSuggestions = (dojoAudio = false) => request('GET', `/suggestions${dojoAudio ? '?dojo_audio=true' : ''}`)
export const dismissSuggestion = (id) => request('POST', `/suggestions/${encodeURIComponent(id)}/dismiss`)

export const getScenePrompt = (slug) => request('GET', `/scenes/${encodeURIComponent(slug)}/claude`)

// Mon bilan (the learner's own data only): the analysis, the words, one word with its history, the review journal
// (newest first, by pages: next page with before = next_before) and the compact export for an AI (a string).
export const getBilan = () => request('GET', '/bilan')
export const getBilanWords = () => request('GET', '/bilan/words')
// One page of the words, most trouble first: {filter: 'all' | a tag, offset, limit} ->
// {rows: WordRow[], total (rows of the filter), counts: {all, leech, ...}, next_offset: number | null}
export const getBilanWordPage = ({ filter = 'all', offset = 0, limit = 30 } = {}) =>
  request('GET', `/bilan/wordlist?${new URLSearchParams({ filter, offset: String(offset), limit: String(limit) })}`)
export const getBilanWord = (slug) => request('GET', `/bilan/words/${encodeURIComponent(slug)}`)
export const getBilanJournal = ({ before, limit = 50, item } = {}) => {
  const q = new URLSearchParams({ limit: String(limit) })
  if (before) q.set('before', String(before))
  if (item) q.set('item', item)
  return request('GET', `/bilan/journal?${q}`)
}
export const getBilanExport = () => request('GET', '/bilan/export')
export const BILAN_EXPORT_URL = '/api/bilan/export?download=1'

// Les quartiers du sanctuaire: the map of the learner's words, a district's sheet, and its one action.
export const getMap = () => request('GET', '/map')
export const getMapDistrict = (id) => request('GET', `/map/${encodeURIComponent(id)}`)
// kind 'discover' (new words from there first, 7 days) or 'revive' (its due cards first today)
export const putMapFocus = (district, kind, tier) => request('PUT', '/map/focus', tier ? { district, kind, tier } : { district, kind })
export const deleteMapFocus = (kind) => request('DELETE', `/map/focus${kind ? `?kind=${encodeURIComponent(kind)}` : ''}`)

// Les nouveautés: -> {entries: [{id, date, version, kind, title_fr, text_fr, link, labo, action, new}], unseen}
export const getNews = () => request('GET', '/news')
// Every entry seen, on every device -> {unseen: 0}
export const markNewsSeen = () => request('POST', '/news/seen')
