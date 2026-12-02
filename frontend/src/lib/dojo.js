// The ear dojo: minimal pairs (おばさん or おばあさん, 橋 or 箸) heard in several voices.
// The pairs come from GET /api/dojo; the voices from /audio/dojo/index.json, written by
// tools/voice/dojo_voices.py: {version, voices: [{id, name, credit, terms}], words: {slug: [voice ids]}}.
// Until that file exists, the dojo says the voices are coming, and the demo plays the
// single-voice word audio (/audio/words/<slug>.m4a) of the pairs that have it.
import { wordUrl } from './audio.js'

export const ROUND_SIZE = 12
export const ODD_EVERY = 4 // every fourth trial: which of three sounds is the odd one?
export const DEMO_VOICE = 'demo'
const SMALL = new Set('ゃゅょぁぃぅぇぉャュョァィゥェォ')

export const dojoUrl = (voice, slug) => `/audio/dojo/${encodeURIComponent(voice)}/${encodeURIComponent(slug)}.m4a`

// The demo voice is the app's single voice, found under the word's audio_slug.
export const sourceFor = (word, voice) => (voice === DEMO_VOICE ? wordUrl(word.audio_slug) : dojoUrl(voice, word.slug))

// ---------------------------------------------------------------- kana

export function morae(kana) {
  const out = []
  for (const c of kana ?? '') {
    if (SMALL.has(c) && out.length) out[out.length - 1] += c
    else out.push(c)
  }
  return out
}

// Tokyo pitch drawn with arrows: は↘し (high then low), は↗し↘ (rises, falls on what follows),
// あ↗め (rises and stays). accent: dictionary number (0 flat, n: falls after mora n); null: no marks.
export function pitchMarks(reading, accent) {
  if (accent === null || accent === undefined) return null
  const m = morae(reading)
  if (accent === 1) return `${m[0]}↘${m.slice(1).join('')}`
  const high = accent === 0 ? m.length : accent
  return `${m[0]}↗${m.slice(1, high).join('')}${accent > 0 ? '↘' : ''}${m.slice(high).join('')}`
}

// ---------------------------------------------------------------- index

// The voices index, or null when it is missing (404, or the SPA page answering), unreadable or empty.
export async function loadIndex(fetcher = globalThis.fetch) {
  try {
    const response = await fetcher('/audio/dojo/index.json', { cache: 'no-cache' })
    if (!response?.ok) return null
    if ((response.headers?.get?.('content-type') ?? '').includes('text/html')) return null
    const data = await response.json()
    const ok = data && Array.isArray(data.voices) && data.voices.length > 0 && data.words && typeof data.words === 'object'
    return ok ? data : null
  } catch {
    return null
  }
}

// Voices that say every word of the pair: a trial and its replay stay in one voice.
export function commonVoices(pair, index) {
  if (!index) return []
  const lists = pair.words.map((slug) => index.words?.[slug] ?? [])
  return (lists[0] ?? []).filter((voice) => lists.every((list) => list.includes(voice)))
}

export const readyPairs = (pairs, index) => (index ? pairs.filter((p) => commonVoices(p, index).length > 0) : [])

// The demo: pairs whose words all have the single-voice audio, without the pitch pairs
// (that audio was made from kana alone, so its accent is the engine's guess).
export function demoCatalogue(catalogue) {
  const words = new Map((catalogue?.words ?? []).map((w) => [w.slug, w]))
  const pairs = (catalogue?.pairs ?? []).filter(
    (p) => p.contrast !== 'pitch' && p.words.every((slug) => words.get(slug)?.audio_slug),
  )
  const index = {
    version: 1,
    voices: [{ id: DEMO_VOICE, name: '四国めたん', credit: 'VOICEVOX:四国めたん' }],
    words: Object.fromEntries(pairs.flatMap((p) => p.words).map((slug) => [slug, [DEMO_VOICE]])),
  }
  return { pairs, index }
}

// ---------------------------------------------------------------- rounds

const pickOne = (list, rng) => list[Math.floor(rng() * list.length) % list.length]

function shuffle(list, rng) {
  const out = [...list]
  for (let i = out.length - 1; i > 0; i -= 1) {
    const j = Math.floor(rng() * (i + 1))
    ;[out[i], out[j]] = [out[j], out[i]]
  }
  return out
}

// Weighted draw of a pair, never `avoid`, and not one already used in this round while others remain.
// Each contrast weighs the same whatever its number of pairs (16 long vowels, 6 contracted sounds),
// times its weight from the learner's results.
function drawPair(pairs, weights, used, avoid, rng) {
  let pool = pairs.filter((p) => p !== avoid && !used.has(p.id))
  if (pool.length === 0) pool = pairs.filter((p) => p !== avoid)
  if (pool.length === 0) pool = pairs
  const per = new Map()
  pool.forEach((p) => per.set(p.contrast, (per.get(p.contrast) ?? 0) + 1))
  const w = pool.map((p) => Math.max(0.1, weights?.[p.contrast] ?? 1) / per.get(p.contrast))
  let r = rng() * w.reduce((a, b) => a + b, 0)
  for (let i = 0; i < pool.length; i += 1) {
    r -= w[i]
    if (r < 0) return pool[i]
  }
  return pool[pool.length - 1]
}

// More trials on the contrasts heard least well this week (or overall): weight 1 + error rate.
export function weightsFrom(progress) {
  const out = {}
  for (const c of progress?.contrasts ?? []) {
    const s = c.week?.trials ? c.week : c.total
    out[c.contrast] = s?.trials ? 1 + (1 - s.correct / s.trials) : 1.5
  }
  return out
}

// Trials: {pair, kind: 'pick'|'odd', target, voice, slots?}. A pick says `target` in `voice`;
// an odd-one-out says three slots [{slug, voice}], `target` being the slug heard once.
export function buildRound({ pairs, index, size = ROUND_SIZE, weights = {}, rng = Math.random }) {
  if (!pairs?.length) return []
  const trials = []
  const used = new Set()
  let previous = null
  for (let i = 0; i < size; i += 1) {
    const pair = drawPair(pairs, weights, used, previous?.pair, rng)
    used.add(pair.id)
    const voices = commonVoices(pair, index)
    if (i % ODD_EVERY === ODD_EVERY - 1) {
      const [same, odd] = shuffle(pair.words, rng)
      const three = shuffle(voices, rng)
      const voiceAt = (n) => three[n % three.length]
      const slugs = shuffle([same, same, odd], rng)
      const slots = slugs.map((slug, n) => ({ slug, voice: voiceAt(n) }))
      previous = { pair, kind: 'odd', target: odd, voice: slots.find((s) => s.slug === odd).voice, slots }
    } else {
      const others = voices.filter((v) => v !== previous?.voice)
      previous = { pair, kind: 'pick', target: pickOne(pair.words, rng), voice: pickOne(others.length ? others : voices, rng) }
    }
    trials.push(previous)
  }
  return trials
}

// What the server stores for one answer: a slug for a pick, a slot number for an odd-one-out.
export function toResult(trial, choice) {
  const answer = trial.kind === 'odd' ? trial.slots[choice]?.slug : choice
  return {
    pair_id: trial.pair.id,
    kind: trial.kind,
    voice: trial.voice === DEMO_VOICE ? null : trial.voice,
    target: trial.target,
    answer,
    correct: answer === trial.target,
  }
}

// One round's results per contrast, in the order of `contrasts`.
export function roundSummary(results, pairs, contrasts) {
  const of = new Map(pairs.map((p) => [p.id, p.contrast]))
  const sums = new Map()
  for (const r of results) {
    const c = of.get(r.pair_id)
    if (!c) continue
    const s = sums.get(c) ?? { contrast: c, trials: 0, correct: 0 }
    s.trials += 1
    s.correct += r.correct ? 1 : 0
    sums.set(c, s)
  }
  return contrasts.filter((c) => sums.has(c)).map((c) => sums.get(c))
}

// The gentle progress view: per contrast, this week's share heard right, else last week's, else nothing yet.
export function contrastLines(progress) {
  return (progress?.contrasts ?? []).map(({ contrast, week, last_week: last }) => {
    if (week?.trials) return { contrast, when: 'week', ratio: week.correct / week.trials, trials: week.trials }
    if (last?.trials) return { contrast, when: 'lastWeek', ratio: last.correct / last.trials, trials: last.trials }
    return { contrast, when: null, ratio: null, trials: 0 }
  })
}
