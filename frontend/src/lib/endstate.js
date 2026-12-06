// What an end screen showed, kept in this tab for the Paris day, so coming back to it (the browser's back, a
// link back from the writing screen) shows it again instead of starting over: the end of a story (the words chosen,
// how many were added, the quiz's answers) and the end of the day's session (the week saved).
// sessionStorage: it never leaves the device and goes with the tab. Private mode or a full storage: nothing kept.
import { parisDay } from './vigil.js'

const STORY_PREFIX = 'akane.story.end.'
const SESSION_PREFIX = 'akane.session.done.'
const STEPS_PREFIX = 'akane.session.steps.'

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

// The steps of the day's session after the cards that were put off or passed in this tab today ("Plus tard" in Kon's
// notebook, the twins' "Pas maintenant"): coming back to the session does not ask them again. The server already
// knows a lesson given or a round played; this only keeps what it cannot know.
const STEPS = ['kon', 'twins', 'atelier']

export const sessionStepsKey = (day = parisDay()) => `${STEPS_PREFIX}${day}`

export function readSessionSteps({ storage, day } = {}) {
  const s = store(storage)
  if (!s) return []
  try {
    const value = JSON.parse(s.getItem(sessionStepsKey(day)) ?? '[]')
    return Array.isArray(value) ? value.filter((step) => STEPS.includes(step)) : []
  } catch {
    return []
  }
}

export function saveSessionStep(step, { storage, day } = {}) {
  if (!STEPS.includes(step)) return
  const steps = readSessionSteps({ storage, day })
  if (steps.includes(step)) return
  const s = store(storage)
  if (!s) return
  try {
    for (let i = s.length - 1; i >= 0; i -= 1) {
      const name = s.key(i)
      if (name?.startsWith(STEPS_PREFIX) && name !== sessionStepsKey(day)) s.removeItem(name)
    }
    s.setItem(sessionStepsKey(day), JSON.stringify([...steps, step]))
  } catch {
    // Full or refused: the step is simply offered again.
  }
}

// Which face of a story finished today to show. From the story list (or any plain link) it opens on its text, to
// reread, with a way to its end; the end screen comes back only where the learner left it: while it is shown, the
// page's address carries `?fin=1` (replaced in place, no new history entry), so the browser's back from a screen
// opened at the end (writing a sentence, a scene, a kanji) and a reload land on it again, and the writing screen's
// link back to the story asks for it too.
const END_QUERY = 'fin=1'

export const storyHash = (slug, { end = false } = {}) => `#/story/${encodeURIComponent(slug)}${end ? `?${END_QUERY}` : ''}`

export function wantsStoryEnd(hash) {
  const q = (hash ?? '').indexOf('?')
  return q !== -1 && (hash ?? '').slice(q + 1).split('&').includes(END_QUERY)
}

// Marks (or unmarks) the current history entry as the story's end screen, without navigating.
export function markStoryEnd(slug, end, { history = globalThis.history, location = globalThis.location } = {}) {
  if (!slug || typeof history?.replaceState !== 'function' || !location) return
  if (wantsStoryEnd(location.hash) === Boolean(end)) return
  try {
    history.replaceState(history.state ?? null, '', storyHash(slug, { end }))
  } catch {
    // Refused (an odd embedding): the end is just not restored by the back button.
  }
}
