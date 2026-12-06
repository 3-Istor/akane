import { describe, expect, it } from 'vitest'
import {
  markStoryEnd,
  readSessionDone,
  readSessionSteps,
  readStoryEnd,
  saveSessionDone,
  saveSessionStep,
  sessionStepsKey,
  saveStoryEnd,
  sessionDoneKey,
  storyEndKey,
  storyHash,
  wantsStoryEnd,
} from './endstate.js'

function memoryStorage() {
  const data = new Map()
  return {
    get length() {
      return data.size
    },
    key: (i) => [...data.keys()][i] ?? null,
    getItem: (k) => (data.has(k) ? data.get(k) : null),
    setItem: (k, v) => data.set(k, String(v)),
    removeItem: (k) => data.delete(k),
    data,
  }
}

const END = {
  phase: 'finished',
  added: 3,
  addedKanji: 1,
  picks: [
    { slug: 'ame', jp: '雨', reading: 'あめ', gloss: 'pluie', kind: 'new' },
    { slug: 'ueno', jp: '上野公園', reading: 'うえのこうえん', gloss: 'parc', kind: 'kanji' },
  ],
  looked: [2, 7],
  quizChoices: [1, 0, 2],
}

describe('story end', () => {
  it('comes back as it was, the same day, in the same tab', () => {
    const storage = memoryStorage()
    saveStoryEnd('ramen', END, { storage, day: '2026-12-05' })
    expect(readStoryEnd('ramen', { storage, day: '2026-12-05' })).toEqual(END)
    expect(readStoryEnd('other', { storage, day: '2026-12-05' })).toBeNull()
  })

  it('is forgotten the next day, and yesterday’s are dropped when today’s is written', () => {
    const storage = memoryStorage()
    saveStoryEnd('ramen', END, { storage, day: '2026-12-04' })
    expect(readStoryEnd('ramen', { storage, day: '2026-12-05' })).toBeNull()
    saveStoryEnd('kyoto', END, { storage, day: '2026-12-05' })
    expect([...storage.data.keys()]).toEqual([storyEndKey('kyoto', '2026-12-05')])
  })

  it('keeps the quiz phase, and nothing for a story still being read', () => {
    const storage = memoryStorage()
    saveStoryEnd('ramen', { ...END, phase: 'quiz', quizChoices: null }, { storage, day: '2026-12-05' })
    expect(readStoryEnd('ramen', { storage, day: '2026-12-05' }).phase).toBe('quiz')
    saveStoryEnd('kyoto', { ...END, phase: 'reading' }, { storage, day: '2026-12-05' })
    expect(readStoryEnd('kyoto', { storage, day: '2026-12-05' })).toBeNull()
  })

  it('survives a broken or missing storage', () => {
    const storage = memoryStorage()
    storage.setItem(storyEndKey('ramen', '2026-12-05'), '{not json')
    expect(readStoryEnd('ramen', { storage, day: '2026-12-05' })).toBeNull()
    expect(readStoryEnd('ramen', { storage: null, day: '2026-12-05' })).toBeNull()
    const full = { ...memoryStorage(), setItem: () => { throw new Error('QuotaExceededError') } }
    expect(() => saveStoryEnd('ramen', END, { storage: full, day: '2026-12-05' })).not.toThrow()
  })
})

describe('session done', () => {
  it('keeps the week of the day’s session for the day', () => {
    const storage = memoryStorage()
    const week = { days: [true, false, true], done: 2, goal: 5 }
    saveSessionDone(week, { storage, day: '2026-12-05' })
    expect(readSessionDone({ storage, day: '2026-12-05' })).toEqual(week)
    expect(readSessionDone({ storage, day: '2026-12-06' })).toBeNull()
    expect([...storage.data.keys()]).toEqual([sessionDoneKey('2026-12-05')])
    saveSessionDone({ nope: 1 }, { storage, day: '2026-12-05' })
    expect(readSessionDone({ storage, day: '2026-12-05' })).toEqual(week)
  })
})

describe('which face of a story finished today', () => {
  function fakeWindow(hash) {
    const location = { hash }
    const calls = []
    const history = {
      state: { idx: 3 },
      replaceState(state, title, url) {
        calls.push([state, url])
        location.hash = url
      },
    }
    return { location, history, calls }
  }

  it('opens on the text from a plain link, on the end where it was left', () => {
    expect(wantsStoryEnd('#/story/ramen')).toBe(false)
    expect(wantsStoryEnd('#/story/ramen?fin=1')).toBe(true)
    expect(wantsStoryEnd('#/story/ramen?x=2&fin=1')).toBe(true)
    expect(wantsStoryEnd('#/story/ramen?fin=10')).toBe(false)
    expect(wantsStoryEnd(undefined)).toBe(false)
  })

  it('builds the story address, with the end when asked (the writing screen links back to it)', () => {
    expect(storyHash('ramen sous')).toBe('#/story/ramen%20sous')
    expect(storyHash('ramen', { end: true })).toBe('#/story/ramen?fin=1')
  })

  // The earlier bug: back from the writing screen opened at the end showed the story from the start.
  it('marks the entry of the end screen in place, so the back button and a reload land on it', () => {
    const w = fakeWindow('#/story/ramen')
    markStoryEnd('ramen', true, w)
    expect(w.calls).toEqual([[{ idx: 3 }, '#/story/ramen?fin=1']])
    markStoryEnd('ramen', true, w)
    expect(w.calls).toHaveLength(1) // already marked: nothing to do
    markStoryEnd('ramen', false, w) // "Relire l'histoire"
    expect(w.location.hash).toBe('#/story/ramen')
    expect(() => markStoryEnd('ramen', true, { history: undefined, location: undefined })).not.toThrow()
  })
})

describe('session steps put off today', () => {
  it('keeps Kon’s notebook and the twins passed today, so coming back does not ask them again', () => {
    const storage = memoryStorage()
    expect(readSessionSteps({ storage, day: '2026-12-06' })).toEqual([])
    saveSessionStep('kon', { storage, day: '2026-12-06' })
    saveSessionStep('kon', { storage, day: '2026-12-06' })
    saveSessionStep('twins', { storage, day: '2026-12-06' })
    saveSessionStep('atelier', { storage, day: '2026-12-06' })
    saveSessionStep('story', { storage, day: '2026-12-06' })
    expect(readSessionSteps({ storage, day: '2026-12-06' })).toEqual(['kon', 'twins', 'atelier'])
  })

  it('forgets them the next day', () => {
    const storage = memoryStorage()
    saveSessionStep('kon', { storage, day: '2026-12-06' })
    expect(readSessionSteps({ storage, day: '2026-12-07' })).toEqual([])
    saveSessionStep('twins', { storage, day: '2026-12-07' })
    expect(storage.data.has(sessionStepsKey('2026-12-06'))).toBe(false)
    expect(readSessionSteps({ storage, day: '2026-12-07' })).toEqual(['twins'])
  })

  it('reads nothing from a broken or missing storage', () => {
    const storage = memoryStorage()
    storage.setItem(sessionStepsKey('2026-12-06'), '{oops')
    expect(readSessionSteps({ storage, day: '2026-12-06' })).toEqual([])
    expect(readSessionSteps({ storage: null, day: '2026-12-06' })).toEqual([])
    saveSessionStep('kon', { storage: null, day: '2026-12-06' })
  })
})
