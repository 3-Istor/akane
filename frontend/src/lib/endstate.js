// What an end screen showed, kept in this tab for the Paris day, so coming back to it (the browser's back, a
// link back from the writing screen) shows it again instead of starting over: the end of a story (the words chosen,
// how many were added, the quiz's answers) and the end of the day's session (the week saved).
// sessionStorage: it never leaves the device and goes with the tab. Private mode or a full storage: nothing kept.
import { parisDay } from './vigil.js'

const STORY_PREFIX = 'akane.story.end.'
const SESSION_PREFIX = 'akane.session.done.'

function store(storage) {
  try {
    return storage === undefined ? globalThis.sessionStorage : storage
  } catch {
    return null
  }
}

function write(storage, prefix, key, value) {
  const s = store(storage)
  if (!s) return
  try {
    // Yesterday's ends are of no use: dropped when today's is written.
    for (let i = s.length - 1; i >= 0; i -= 1) {
      const name = s.key(i)
      if (name?.startsWith(prefix) && !name.startsWith(key.slice(0, prefix.length + 10))) s.removeItem(name)
    }
    s.setItem(key, JSON.stringify(value))
  } catch {
    // Full or refused: the end screen simply is not kept.
  }
}

function read(storage, key) {
  const s = store(storage)
  if (!s) return null
  try {
    const value = JSON.parse(s.getItem(key) ?? 'null')
    return value && typeof value === 'object' ? value : null
  } catch {
    return null
  }
}

export const storyEndKey = (slug, day = parisDay()) => `${STORY_PREFIX}${day}.${slug}`
export const sessionDoneKey = (day = parisDay()) => `${SESSION_PREFIX}${day}`

const PHASES = ['quiz', 'finished']

// state: {phase: 'quiz' | 'finished', added, addedKanji, picks: [{slug, jp, reading, gloss, kind}], looked: [segment
// index looked up], quizChoices}
export function saveStoryEnd(slug, state, { storage, day } = {}) {
  if (!slug || !PHASES.includes(state?.phase)) return
  write(storage, STORY_PREFIX, storyEndKey(slug, day), {
    phase: state.phase,
    added: Number(state.added) || 0,
    addedKanji: Number(state.addedKanji) || 0,
    picks: Array.isArray(state.picks) ? state.picks : [],
    looked: Array.isArray(state.looked) ? state.looked.filter(Number.isInteger) : [],
    quizChoices: Array.isArray(state.quizChoices) ? state.quizChoices : null,
  })
}

// The end of `slug` kept today in this tab, or null.
export function readStoryEnd(slug, { storage, day } = {}) {
  if (!slug) return null
  const value = read(storage, storyEndKey(slug, day))
  if (!value || !PHASES.includes(value.phase)) return null
  return {
    phase: value.phase,
    added: Number(value.added) || 0,
    addedKanji: Number(value.addedKanji) || 0,
    picks: Array.isArray(value.picks) ? value.picks.filter((p) => p && typeof p.slug === 'string') : [],
    looked: Array.isArray(value.looked) ? value.looked.filter(Number.isInteger) : [],
    quizChoices: Array.isArray(value.quizChoices) ? value.quizChoices : null,
  }
}

// week: the answer of POST /api/session/complete ({days, done, goal, ...}).
export function saveSessionDone(week, { storage, day } = {}) {
  if (!week || !Array.isArray(week.days)) return
  write(storage, SESSION_PREFIX, sessionDoneKey(day), week)
}

export function readSessionDone({ storage, day } = {}) {
  const value = read(storage, sessionDoneKey(day))
  return value && Array.isArray(value.days) ? value : null
}
