import { describe, expect, it, vi } from 'vitest'
import * as audio from './audio.js'
import {
  activateWord,
  firstLookup,
  glossTab,
  hasKanji,
  IDLE,
  lineOfAudio,
  lookedUpWords,
  lookupBody,
  pickedWords,
  readerLines,
  sentencePlayButtons,
  tapOutside,
  toggleChoice,
  wordClick,
} from './reader.js'
import { glossSentence } from './reader.js'

vi.mock('./audio.js', async (original) => {
  const real = await original()
  return { ...real, play: vi.fn(), stop: vi.fn(), pause: vi.fn() }
})

const word = { t: '雨', r: 'あめ', g: 'pluie', s: 'ame' }
const other = { t: '店', r: 'みせ', g: 'boutique', s: 'mise' }
const kanaOnly = { t: 'ラーメン', g: 'ramen', s: 'ramen' }
const readingOnly = { t: '東', r: 'ひがし' }
const plain = { t: 'は' }

describe('activateWord', () => {
  it('opens the gloss at once, with the reading above the word', () => {
    expect(activateWord(IDLE, 3, word)).toEqual({ state: { reading: 3, gloss: 3 }, opened: 'meaning' })
  })

  it('closes it on a second tap on the same word', () => {
    expect(activateWord({ reading: 3, gloss: 3 }, 3, word)).toEqual({ state: IDLE, opened: null })
  })

  it('moves to another word in one tap', () => {
    expect(activateWord({ reading: 3, gloss: 3 }, 7, other)).toEqual({ state: { reading: 7, gloss: 7 }, opened: 'meaning' })
  })

  it('opens the gloss of a word without reading', () => {
    expect(activateWord(IDLE, 5, kanaOnly)).toEqual({ state: { reading: -1, gloss: 5 }, opened: 'meaning' })
  })

  it('only shows, then hides, the reading of a word without gloss', () => {
    const first = activateWord(IDLE, 2, readingOnly)
    expect(first).toEqual({ state: { reading: 2, gloss: -1 }, opened: 'reading' })
    expect(activateWord(first.state, 2, readingOnly)).toEqual({ state: IDLE, opened: null })
  })

  it('ignores plain text', () => {
    const state = { reading: 1, gloss: -1 }
    expect(activateWord(state, 4, plain)).toEqual({ state, opened: null })
  })

  it('hides everything on a tap outside', () => {
    expect(tapOutside()).toEqual({ reading: -1, gloss: -1 })
  })
})

describe('wordClick', () => {
  const event = (extra = {}) => ({ currentTarget: { id: 'word' }, stopPropagation: vi.fn(), detail: 1, ...extra })

  it('opens the gloss on a tap, a click or Enter, the same way every time', () => {
    for (const e of [event({ pointerType: 'touch' }), event(), event({ detail: 0 })]) {
      const apply = vi.fn()
      const click = wordClick({ current: () => IDLE, apply })
      click(word, e, 3)
      expect(apply).toHaveBeenCalledWith({ state: { reading: 3, gloss: 3 }, opened: 'meaning' }, { index: 3, segment: word, anchor: e.currentTarget })
    }
  })

  it('while the story is heard: opens the gloss, never touches the audio, and keeps the tap off the text', () => {
    audio.play.mockClear()
    audio.stop.mockClear()
    audio.pause.mockClear()
    const apply = vi.fn()
    const e = event({ pointerType: 'touch' })
    wordClick({ current: () => IDLE, apply })(word, e, 3)
    expect(apply.mock.calls[0][0].opened).toBe('meaning')
    expect(e.stopPropagation).toHaveBeenCalled()
    expect(audio.play).not.toHaveBeenCalled()
    expect(audio.stop).not.toHaveBeenCalled()
    expect(audio.pause).not.toHaveBeenCalled()
  })

  it('reads the open gloss at the moment of the tap', () => {
    let state = IDLE
    const click = wordClick({ current: () => state, apply: (r) => (state = r.state) })
    click(word, event(), 3)
    expect(state).toEqual({ reading: 3, gloss: 3 })
    click(word, event(), 3)
    expect(state).toEqual(IDLE)
  })
})

describe('sentencePlayButtons', () => {
  const segs = [{ t: '雨' }, { t: 'が' }, { t: '降る' }, { t: '。' }, { t: '\n' }, { t: '店' }, { t: '。' }]

  it('puts one button after the last segment of each sentence, skipping a line break', () => {
    expect(sentencePlayButtons([[0, 4, '01'], [5, 6, '02']], segs)).toEqual({ 3: 0, 6: 1 })
  })

  it('gives nothing without audio', () => {
    expect(sentencePlayButtons(null, segs)).toEqual({})
    expect(sentencePlayButtons([], segs)).toEqual({})
  })

  it('stays inside the text for a sentence past its end', () => {
    expect(sentencePlayButtons([[5, 40, '02']], segs)).toEqual({ 6: 0 })
  })
})

describe('firstLookup', () => {
  it('is true once per segment and kind', () => {
    const seen = new Set()
    expect(firstLookup(seen, 'reading', 3)).toBe(true)
    expect(firstLookup(seen, 'reading', 3)).toBe(false)
    expect(firstLookup(seen, 'meaning', 3)).toBe(true)
    expect(firstLookup(seen, 'reading', 4)).toBe(true)
    expect(firstLookup(seen, 'meaning', 3)).toBe(false)
  })
})

describe('lookedUpWords', () => {
  const segments = [word, plain, other, plain, { ...word, t: '雨' }, readingOnly, kanaOnly]

  it('keeps segments with a slug, once per slug, in text order', () => {
    expect(lookedUpWords(segments, [6, 4, 2, 0, 5])).toEqual([
      { slug: 'ame', jp: '雨', reading: 'あめ', gloss: 'pluie' },
      { slug: 'mise', jp: '店', reading: 'みせ', gloss: 'boutique' },
      { slug: 'ramen', jp: 'ラーメン', reading: '', gloss: 'ramen' },
    ])
  })

  it('ignores repeated and unknown indexes', () => {
    expect(lookedUpWords(segments, [2, 2, 99, 1])).toEqual([{ slug: 'mise', jp: '店', reading: 'みせ', gloss: 'boutique' }])
  })

  it('is empty without lookups or segments', () => {
    expect(lookedUpWords(segments, [])).toEqual([])
    expect(lookedUpWords(undefined, [0])).toEqual([])
  })
})

describe('lookupBody', () => {
  it('adds the item slug when the segment has one', () => {
    expect(lookupBody('reading', 'ramen', 3, word)).toEqual({
      kind: 'reading',
      story_slug: 'ramen',
      segment_index: 3,
      item_slug: 'ame',
    })
    expect(lookupBody('meaning', 'ramen', 5, readingOnly)).toEqual({ kind: 'meaning', story_slug: 'ramen', segment_index: 5 })
  })
})

describe('lookedUpWords with the story dictionary', () => {
  it('shows the dictionary form instead of the conjugated segment', () => {
    const segments = [{ t: '食べ', r: 'たべ', g: 'manger', s: 'taberu' }, { t: 'ます' }]
    const dictionary = { taberu: { jp: '食べる', reading: 'たべる', meaning_fr: 'manger' } }
    expect(lookedUpWords(segments, [0], dictionary)).toEqual([
      { slug: 'taberu', jp: '食べる', reading: 'たべる', gloss: 'manger' },
    ])
  })
})

describe('glossTab', () => {
  it('goes from the word into the gloss buttons and out to the next word', () => {
    expect(glossTab('anchor', 2, false)).toBe('first')
    expect(glossTab('anchor', 2, true)).toBe(null)
    expect(glossTab(0, 2, true)).toBe('anchor')
    expect(glossTab(0, 2, false)).toBe(null)
    expect(glossTab(1, 2, false)).toBe('after')
    expect(glossTab(0, 1, false)).toBe('after')
  })
  it('leaves Tab alone without buttons or outside the gloss', () => {
    expect(glossTab('anchor', 0, false)).toBe(null)
    expect(glossTab(null, 2, false)).toBe(null)
  })
})

describe('glossSentence', () => {
  const segments = [{ t: '私' }, { t: 'は' }, { t: '猫' }, { t: '。' }, { t: '犬' }, { t: 'も' }, { t: 'いる' }, { t: '！' }, { t: '\n' }, { t: '終' }]
  it('uses the audio sentences when the story has some', () => {
    expect(glossSentence(5, [[0, 3, '01'], [4, 8, '02']], segments)).toEqual([4, 8])
  })
  it('cuts at the punctuation without audio', () => {
    expect(glossSentence(2, null, segments)).toEqual([0, 3])
    expect(glossSentence(4, null, segments)).toEqual([4, 7])
    expect(glossSentence(9, null, segments)).toEqual([9, 9])
  })
  it('is null outside the text', () => {
    expect(glossSentence(-1, null, segments)).toBeNull()
    expect(glossSentence(10, null, segments)).toBeNull()
  })
})

describe('readerLines', () => {
  const story = [
    { start: 0, end: 4, tr: 'Il pleut.' },
    { start: 5, end: 9, tr: null },
    { start: 11, end: 16, tr: 'Ken rentre. Il dort.', whole: true },
  ]

  it('matches each sentence to its audio file by its range', () => {
    const audio = [[0, 4, '01'], [11, 16, '03']]
    expect(readerLines(story, audio)).toEqual([
      { start: 0, end: 4, tr: 'Il pleut.', whole: false, audio: 0 },
      { start: 5, end: 9, tr: null, whole: false, audio: -1 },
      { start: 11, end: 16, tr: 'Ken rentre. Il dort.', whole: true, audio: 1 },
    ])
  })

  it('falls back on the order when the lists have the same length, and works without audio', () => {
    expect(readerLines(story, [[0, 3, '01'], [5, 9, '02'], [10, 16, '03']]).map((l) => l.audio)).toEqual([0, 1, 2])
    expect(readerLines(story, null).map((l) => l.audio)).toEqual([-1, -1, -1])
  })

  it('takes the audio sentences, untranslated, when the story has no list', () => {
    expect(readerLines([], [[0, 4, '01']])).toEqual([{ start: 0, end: 4, tr: null, whole: false, audio: 0 }])
    expect(readerLines(undefined, undefined)).toEqual([])
  })

  it('finds the line of an audio file', () => {
    const lines = readerLines(story, [[0, 4, '01'], [11, 16, '03']])
    expect(lineOfAudio(lines, 1)).toBe(2)
    expect(lineOfAudio(lines, -1)).toBe(-1)
  })
})

describe('looked-up words: new word or known by ear', () => {
  const words = [
    { slug: 'ueno', jp: '上野公園', reading: 'うえのこうえん', gloss: 'parc' },
    { slug: 'sushi', jp: 'すし', reading: 'すし', gloss: 'sushi' },
    { slug: 'ame', jp: '雨', reading: 'あめ', gloss: 'pluie' },
  ]

  it('adds nothing by default', () => {
    expect(pickedWords(words, new Map())).toEqual({ wordSlugs: [], kanjiSlugs: [], picks: [] })
  })

  it('sends new words and words known by ear apart, in the list order', () => {
    const choices = new Map([['ame', 'new'], ['ueno', 'kanji']])
    const out = pickedWords(words, choices)
    expect(out.wordSlugs).toEqual(['ame'])
    expect(out.kanjiSlugs).toEqual(['ueno'])
    expect(out.picks.map((p) => [p.slug, p.kind])).toEqual([['ueno', 'kanji'], ['ame', 'new']])
  })

  it('makes a word without kanji a new word', () => {
    expect(hasKanji('すし')).toBe(false)
    expect(hasKanji('上野公園')).toBe(true)
    expect(pickedWords(words, new Map([['sushi', 'kanji']])).wordSlugs).toEqual(['sushi'])
  })

  it('switches between the two choices, and a second tap takes the choice back', () => {
    let choices = toggleChoice(new Map(), 'ueno', 'new')
    expect(choices.get('ueno')).toBe('new')
    choices = toggleChoice(choices, 'ueno', 'kanji')
    expect(choices.get('ueno')).toBe('kanji')
    choices = toggleChoice(choices, 'ueno', 'kanji')
    expect(choices.has('ueno')).toBe(false)
  })
})
