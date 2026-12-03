// Parler pour de vrai: judging a built answer against the accepted ones, the word tiles, and the little helpers
// of the scenes screen. Everything is judged here, in the browser: nothing is sent but the learner's own rating.
// Content: backend/content/scenes/scenes.json (tokens {t, r?, alt?}; the first answer is the model).
import { collapseLong, normalizeKana } from './reading.js'

export const FEATURE = 'speaking'
export const RATINGS = ['easy', 'hesitated', 'stuck']
export const MODES = ['tiles', 'typing']
const PUNCT = new Set('。、？！?!.,…「」・ 　'.split(''))
// A particle typed as it sounds: close, with a note (は is read わ, へ is read え, を is read お).
const PARTICLE_SOUND = { は: 'わ', へ: 'え', を: 'お' }

export const isPunct = (text) => Boolean(text) && [...text].every((c) => PUNCT.has(c))

export function stripPunct(text) {
  return [...String(text ?? '')].filter((c) => !PUNCT.has(c)).join('')
}

const norm = (text) => normalizeKana(stripPunct(text))

// The written forms of a token, normalised: its writing, its reading and its alternatives.
function forms(token) {
  return [...new Set([token.t, token.r, ...(token.alt ?? [])].filter(Boolean).map(norm).filter(Boolean))]
}

// Can `input` be cut into the tokens in order, each in one of its forms? (forms: [[string]])
function matches(input, options) {
  const memo = new Map()
  const go = (pos, i) => {
    if (i === options.length) return pos === input.length
    const key = `${pos}:${i}`
    if (memo.has(key)) return memo.get(key)
    let ok = false
    for (const form of options[i]) {
      if (input.startsWith(form, pos) && go(pos + form.length, i + 1)) {
        ok = true
        break
      }
    }
    memo.set(key, ok)
    return ok
  }
  return go(0, 0)
}

// The words of an answer (punctuation is never typed nor a tile).
const words = (answer) => answer.filter((token) => !isPunct(token.t))

// typed text (or the tiles put together) and the accepted answers ->
// {verdict: 'correct' | 'close' | 'wrong', index (the answer it matched, or -1), slip: 'particle' | 'long' | null}
export function judge(text, answers = []) {
  const input = norm(text)
  const none = { verdict: 'wrong', index: -1, slip: null }
  if (!input) return none
  const exact = answers.map((a) => words(a).map(forms))
  const found = exact.findIndex((options) => matches(input, options))
  if (found !== -1) return { verdict: 'correct', index: found, slip: null }
  const sounded = answers.map((a) =>
    words(a).map((token) => {
      const out = forms(token)
      return PARTICLE_SOUND[token.t] ? [...out, PARTICLE_SOUND[token.t]] : out
    }),
  )
  const particle = sounded.findIndex((options) => matches(input, options))
  if (particle !== -1) return { verdict: 'close', index: particle, slip: 'particle' }
  const collapsed = collapseLong(input)
  const long = sounded.findIndex((options) => matches(collapsed, options.map((f) => [...new Set(f.map(collapseLong))])))
  if (long !== -1) return { verdict: 'close', index: long, slip: 'long' }
  return none
}

export const answerText = (tokens = []) => tokens.map((token) => token.t).join('')
export const answerReading = (tokens = []) => tokens.map((token) => token.r ?? token.t).join('')

// Shuffled tiles: the words of the model answer and the two distractors, never in the model's own order.
// Each tile: {key, t, r}. `random` is injectable for tests.
export function tilesFor(task, random = Math.random) {
  const tiles = [...words(task.answers?.[0] ?? []), ...(task.distractors ?? [])].map((token, i) => ({
    key: `${i}`,
    t: token.t,
    r: token.r ?? null,
  }))
  const shuffled = [...tiles]
  for (let i = shuffled.length - 1; i > 0; i -= 1) {
    const j = Math.floor(random() * (i + 1))
    ;[shuffled[i], shuffled[j]] = [shuffled[j], shuffled[i]]
  }
  const model = words(task.answers?.[0] ?? []).length
  const sameStart = shuffled.slice(0, model).every((tile, i) => tile.key === `${i}`)
  if (sameStart && shuffled.length > 1) shuffled.push(shuffled.shift())
  return shuffled
}

export const tilesText = (tiles) => tiles.map((tile) => tile.t).join('')

// The scene a story leads to (the first one that lists it), or null.
export function sceneForStory(scenes = [], storySlug) {
  return scenes.find((scene) => scene.stories?.some((story) => story.slug === storySlug)) ?? null
}

// Where a whole sentence's audio would be, once tools/voice makes it.
export const sentenceUrl = (scene, task) =>
  `/audio/scenes/${encodeURIComponent(scene)}/${encodeURIComponent(task)}.m4a`

// Copies text, true when it worked. Clipboard refused (permission, insecure page, old browser): false.
export async function copyText(text, clipboard = globalThis.navigator?.clipboard) {
  try {
    if (!clipboard?.writeText) return false
    await clipboard.writeText(text)
    return true
  } catch {
    return false
  }
}

// Counts for the list of scenes: tasks done and tasks to see again.
export function progressLabel(scene, t) {
  if (!scene.done) return t('scenes.notYet', { n: scene.tasks })
  if (scene.stuck) return t('scenes.toRedo', { done: scene.done, total: scene.tasks, n: scene.stuck })
  return t('scenes.done', { done: scene.done, total: scene.tasks })
}
