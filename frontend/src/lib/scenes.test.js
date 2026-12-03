import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { toHiragana } from 'wanakana'
import {
  answerReading,
  answerText,
  copyText,
  isPunct,
  judge,
  sceneForStory,
  sentenceUrl,
  tilesFor,
  tilesText,
} from './scenes.js'

const CONTENT = JSON.parse(
  readFileSync(new URL('../../../backend/content/scenes/scenes.json', import.meta.url), 'utf-8'),
)

const tok = (t, r) => (r ? { t, r } : { t })
const FUTARI = [
  [tok('二人', 'ふたり'), tok('です'), tok('。')],
  [tok('二人', 'ふたり'), tok('で'), tok('お願いします', 'おねがいします'), tok('。')],
]
const MENU = [[tok('メニュー'), tok('を'), { t: 'ください', alt: ['下さい'] }, tok('。')], [tok('メニュー'), tok('、'), tok('お願いします', 'おねがいします')]]

describe('judge', () => {
  it('accepts kanji or kana for each token, katakana as hiragana, without punctuation or spaces', () => {
    expect(judge('二人です。', FUTARI)).toEqual({ verdict: 'correct', index: 0, slip: null })
    expect(judge('ふたりです', FUTARI).verdict).toBe('correct')
    expect(judge('二人でおねがいします', FUTARI)).toMatchObject({ verdict: 'correct', index: 1 })
    expect(judge(' ふたり で お願いします ！', FUTARI).verdict).toBe('correct')
    expect(judge('めにゅーをください', MENU).verdict).toBe('correct')
    expect(judge('メニューを下さい', MENU).verdict).toBe('correct')
  })

  it('says close for a particle typed as it sounds or a long vowel off, with the slip', () => {
    const wa = [[tok('トイレ'), tok('は'), tok('どこ'), tok('です'), tok('か')]]
    expect(judge('といれわどこですか', wa)).toEqual({ verdict: 'close', index: 0, slip: 'particle' })
    expect(judge('めにゅうおください', MENU)).toEqual({ verdict: 'close', index: 0, slip: 'particle' })
    expect(judge('めにゅをください', MENU)).toEqual({ verdict: 'close', index: 0, slip: 'long' })
  })

  it('accepts digits for counters and the usual IME writings listed as alternatives', () => {
    const beer = CONTENT.scenes.find((x) => x.slug === 'restaurant-commander').tasks.find((x) => x.id === 'bieres')
    expect(judge('ビールを2つください', beer.answers).verdict).toBe('correct')
    expect(judge('ビール２つお願いします', beer.answers).verdict).toBe('correct')
    const tip = CONTENT.scenes.find((x) => x.slug === 'restaurant-commander').tasks.find((x) => x.id === 'conseil')
    expect(judge('お勧めは何ですか', tip.answers).verdict).toBe('correct')
    const bag = CONTENT.scenes.find((x) => x.slug === 'konbini').tasks.find((x) => x.id === 'sac')
    expect(judge('ふくろはいりません', bag.answers).verdict).toBe('correct')
  })

  it('refuses an extra word, a swapped word and a missing question mark word', () => {
    expect(judge('二人ですます', FUTARI).verdict).toBe('wrong')
    expect(judge('三人でお願いします', FUTARI).verdict).toBe('wrong')
    const toilet = [[tok('トイレ'), tok('は'), tok('どこ'), tok('です'), tok('か')]]
    expect(judge('トイレはどこです', toilet).verdict).toBe('wrong')
    expect(judge('トイレをどこですか', toilet).verdict).toBe('wrong')
  })

  it('refuses another sentence, a missing word and an empty answer', () => {
    expect(judge('三人です', FUTARI).verdict).toBe('wrong')
    expect(judge('二人', FUTARI).verdict).toBe('wrong')
    expect(judge('', FUTARI)).toEqual({ verdict: 'wrong', index: -1, slip: null })
    expect(judge('。', FUTARI).verdict).toBe('wrong')
  })
})

describe('tiles', () => {
  const task = { answers: FUTARI, distractors: [tok('三人', 'さんにん'), tok('ます')] }

  it('are the words of the model and the two distractors, never in the model order', () => {
    for (const r of [0, 0.3, 0.99]) {
      const tiles = tilesFor(task, () => r)
      expect(tiles.map((x) => x.t).sort()).toEqual(['三人', '二人', 'です', 'ます'].sort())
      expect(tilesText(tiles.slice(0, 2))).not.toBe('二人です')
    }
  })

  it('put together in order are judged right', () => {
    const tiles = tilesFor(task, () => 0.5)
    const pick = ['二人', 'です'].map((t) => tiles.find((x) => x.t === t))
    expect(judge(tilesText(pick), task.answers).verdict).toBe('correct')
  })
})

describe('the repository scenes', () => {
  const tasks = CONTENT.scenes.flatMap((s) => s.tasks.map((task) => ({ scene: s.slug, task })))

  it('judge every accepted answer right, written or typed in kana', () => {
    for (const { scene, task } of tasks) {
      task.answers.forEach((answer, i) => {
        expect([scene, task.id, i, judge(answerText(answer), task.answers).verdict]).toEqual([scene, task.id, i, 'correct'])
        const kana = toHiragana(answerReading(answer))
        expect([scene, task.id, i, judge(kana, task.answers).verdict]).toEqual([scene, task.id, i, 'correct'])
      })
    }
  })

  it('make tiles that can build the model, and never accept the distractors alone', () => {
    for (const { scene, task } of tasks) {
      const tiles = tilesFor(task, () => 0.42)
      const model = task.answers[0].filter((x) => !isPunct(x.t))
      expect([scene, task.id, tiles.length]).toEqual([scene, task.id, model.length + 2])
      expect(judge(task.distractors.map((d) => d.t).join(''), task.answers).verdict).toBe('wrong')
    }
  })
})

describe('helpers', () => {
  it('find the scene of a story', () => {
    const list = [
      { slug: 'a', stories: [{ slug: 'x' }] },
      { slug: 'b', stories: [{ slug: 'y' }, { slug: 'x' }] },
    ]
    expect(sceneForStory(list, 'x').slug).toBe('a')
    expect(sceneForStory(list, 'y').slug).toBe('b')
    expect(sceneForStory(list, 'z')).toBeNull()
  })

  it('give the sentence audio url', () => {
    expect(sentenceUrl('gare', 'billet')).toBe('/audio/scenes/gare/billet.m4a')
  })

  it('copy text, and say false when the clipboard refuses', async () => {
    let copied = null
    expect(await copyText('abc', { writeText: async (x) => (copied = x) })).toBe(true)
    expect(copied).toBe('abc')
    expect(await copyText('abc', { writeText: async () => Promise.reject(new Error('denied')) })).toBe(false)
    expect(await copyText('abc', undefined)).toBe(false)
  })
})
