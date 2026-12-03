import { beforeEach, describe, expect, it, vi } from 'vitest'
import {
  exampleUrl,
  getWordIndex,
  hasWordAudio,
  loadWordIndex,
  playSequence,
  resetWordIndex,
  subscribeWordIndex,
  isMissing,
  looksLikeAudio,
  probe,
  resetStoryIndex,
  sentenceForSegment,
  sentenceSegments,
  sentenceUrl,
  storySentences,
  wordUrl,
} from './audio.js'

const SENTENCES = [
  [0, 4, '01'],
  [5, 9, '02'],
  [11, 16, '03'], // segment 10 is a line break between two sentences
  [16, 18, '04'], // shares segment 16 with the sentence before
]

describe('urls', () => {
  it('builds word, example and sentence urls', () => {
    expect(wordUrl('taberu')).toBe('/audio/words/taberu.m4a')
    expect(exampleUrl('ame')).toBe('/audio/examples/ame.m4a')
    expect(sentenceUrl('ramen-sous-la-pluie', '03')).toBe('/audio/stories/ramen-sous-la-pluie/03.m4a')
  })

  it('escapes odd slugs', () => {
    expect(wordUrl('a b/c')).toBe('/audio/words/a%20b%2Fc.m4a')
  })
})

describe('sentenceForSegment', () => {
  it('finds the sentence covering a segment', () => {
    expect(sentenceForSegment(SENTENCES, 0)).toBe(0)
    expect(sentenceForSegment(SENTENCES, 4)).toBe(0)
    expect(sentenceForSegment(SENTENCES, 5)).toBe(1)
    expect(sentenceForSegment(SENTENCES, 13)).toBe(2)
  })

  it('gives a segment between sentences to the next one', () => {
    expect(sentenceForSegment(SENTENCES, 10)).toBe(2)
  })

  it('gives a shared boundary segment to the first sentence', () => {
    expect(sentenceForSegment(SENTENCES, 16)).toBe(2)
  })

  it('answers -1 past the end or for a bad index', () => {
    expect(sentenceForSegment(SENTENCES, 19)).toBe(-1)
    expect(sentenceForSegment(SENTENCES, -1)).toBe(-1)
    expect(sentenceForSegment(null, 2)).toBe(-1)
    expect(sentenceForSegment(SENTENCES, 1.5)).toBe(-1)
  })
})

describe('sentenceSegments', () => {
  it('lists the inclusive range', () => {
    expect([...sentenceSegments([5, 9, '02'])]).toEqual([5, 6, 7, 8, 9])
    expect([...sentenceSegments([3, 3, '01'])]).toEqual([3])
    expect(sentenceSegments(undefined).size).toBe(0)
  })
})

describe('storySentences', () => {
  beforeEach(() => resetStoryIndex())

  it('fetches the index once and answers per story', async () => {
    const fetcher = vi.fn(async () => ({ ok: true, json: async () => ({ a: SENTENCES, empty: [] }) }))
    expect(await storySentences('a', fetcher)).toEqual(SENTENCES)
    expect(await storySentences('nope', fetcher)).toBeNull()
    expect(await storySentences('empty', fetcher)).toBeNull()
    expect(fetcher).toHaveBeenCalledTimes(1)
    expect(fetcher).toHaveBeenCalledWith('/audio/stories.json')
  })

  it('tries again after a failure', async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValueOnce({ ok: false, status: 503 })
      .mockResolvedValueOnce({ ok: true, json: async () => ({ a: SENTENCES }) })
    await expect(storySentences('a', fetcher)).rejects.toThrow('503')
    expect(await storySentences('a', fetcher)).toEqual(SENTENCES)
    expect(fetcher).toHaveBeenCalledTimes(2)
  })
})

const response = (ok, type) => ({ ok, headers: { get: () => type } })

describe('probe', () => {
  it('accepts audio and refuses 404 or the SPA page', () => {
    expect(looksLikeAudio(response(true, 'audio/mp4'))).toBe(true)
    expect(looksLikeAudio(response(false, 'text/html'))).toBe(false)
    expect(looksLikeAudio(response(true, 'text/html; charset=utf-8'))).toBe(false)
    expect(looksLikeAudio(undefined)).toBe(false)
  })

  it('asks once per url and remembers missing files', async () => {
    const fetcher = vi.fn(async () => response(false, 'text/html'))
    expect(await probe('/audio/examples/gone.m4a', fetcher)).toBe(false)
    expect(await probe('/audio/examples/gone.m4a', fetcher)).toBe(false)
    expect(fetcher).toHaveBeenCalledTimes(1)
    expect(fetcher).toHaveBeenCalledWith('/audio/examples/gone.m4a', { method: 'HEAD' })
    expect(isMissing('/audio/examples/gone.m4a')).toBe(true)
  })

  it('keeps the button when the network fails', async () => {
    const fetcher = vi.fn(async () => {
      throw new TypeError('offline')
    })
    expect(await probe('/audio/words/x.m4a', fetcher)).toBe(true)
    expect(isMissing('/audio/words/x.m4a')).toBe(false)
  })
})

describe('word audio index', () => {
  const json = (body, type = 'application/json') => ({ ok: true, headers: { get: () => type }, json: async () => body })

  beforeEach(() => resetWordIndex())

  it('knows which words have their audio, once loaded', async () => {
    const fetcher = vi.fn(async () => json(['hare', 'ame']))
    expect(hasWordAudio('hare')).toBe(false) // not loaded yet: no button
    await loadWordIndex(fetcher)
    expect(hasWordAudio('hare')).toBe(true)
    expect(hasWordAudio('kumo')).toBe(false)
    expect(hasWordAudio(undefined)).toBe(false)
    await loadWordIndex(fetcher)
    expect(fetcher).toHaveBeenCalledTimes(1)
    expect(fetcher).toHaveBeenCalledWith('/audio/words.json')
  })

  it('tells its listeners when it arrives', async () => {
    const listener = vi.fn()
    const stopListening = subscribeWordIndex(listener)
    await loadWordIndex(async () => json(['hare']))
    expect(listener).toHaveBeenCalledTimes(1)
    expect(getWordIndex().has('hare')).toBe(true)
    stopListening()
  })

  it('shows no button when the index is missing, and asks again next time', async () => {
    await loadWordIndex(async () => json('<html>', 'text/html'))
    expect(hasWordAudio('hare')).toBe(false)
    await loadWordIndex(async () => {
      throw new TypeError('offline')
    })
    expect(hasWordAudio('hare')).toBe(false)
    await loadWordIndex(async () => json(['hare']))
    expect(hasWordAudio('hare')).toBe(true)
  })

  it('ignores what is not a list of slugs', async () => {
    await loadWordIndex(async () => json({ hare: true }))
    expect(hasWordAudio('hare')).toBe(false)
  })
})

describe('playSequence', () => {
  it('plays each url after the other, skips a missing one, then says it is done', () => {
    const calls = []
    const player = (url, handlers) => calls.push({ url, ...handlers })
    const onDone = vi.fn()
    playSequence(['/a', null, '/b', '/c'], { player, onDone })
    expect(calls.map((c) => c.url)).toEqual(['/a'])
    calls[0].onEnd()
    calls[1].onError()
    expect(calls.map((c) => c.url)).toEqual(['/a', '/b', '/c'])
    expect(onDone).not.toHaveBeenCalled()
    calls[2].onEnd()
    expect(onDone).toHaveBeenCalledTimes(1)
  })

  it('stops when another sound replaces it (its onEnd is never called)', () => {
    const calls = []
    playSequence(['/a', '/b'], { player: (url, handlers) => calls.push({ url, ...handlers }) })
    expect(calls).toHaveLength(1)
  })
})
