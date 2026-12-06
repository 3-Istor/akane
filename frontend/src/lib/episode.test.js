import { describe, expect, it } from 'vitest'
import { actorBox, fadeOf, keepPunctuation, flakes, flatten, steps, voiceCredits, formatDay, lightsShow, lineAudio, plain, propBox, speakerOf, stageAt, waitWords } from './episode.js'

const scene = {
  cast: [{ who: 'tsuru', x: 70, facing: 'w' }],
  decor: { props: [{ id: 'l1', lit: false }, { id: 'l2' }] },
  beats: [
    { stage: [{ who: 'kon', enter: 'w', x: 30 }], line: { who: 'kon', seg: [{ t: 'コン' }] } },
    { line: { who: 'tsuru', seg: [{ t: 'はい' }] } },
    { stage: [{ who: 'kon', x: 50 }, { prop: 'l1', lit: true }], line: { who: 'kon', seg: [] } },
    { stage: [{ who: 'tsuru', exit: 'e' }], line: { who: 'kon', seg: [] } },
    { line: { who: 'kon', seg: [] } },
  ],
}

describe('stageAt', () => {
  it('starts from the cast and lets an inhabitant walk in from a side', () => {
    const s = stageAt(scene, 0)
    expect(s.actors).toEqual([
      { who: 'tsuru', x: 70, facing: 'w', on: true, motion: null },
      { who: 'kon', x: 30, facing: 'e', on: true, motion: 'enter-w' },
    ])
    expect(s.lit).toEqual({ l1: false, l2: true })
  })

  it('moves, turns toward where one walks, and lights a lantern', () => {
    const s = stageAt(scene, 2)
    expect(s.actors.find((a) => a.who === 'kon')).toEqual({ who: 'kon', x: 50, facing: 'e', on: true, motion: null })
    expect(s.lit.l1).toBe(true)
  })

  it('plays an exit on its beat, then the inhabitant is gone', () => {
    expect(stageAt(scene, 3).actors.find((a) => a.who === 'tsuru')).toMatchObject({ on: true, motion: 'exit-e', x: 118 })
    expect(stageAt(scene, 4).actors.map((a) => a.who)).toEqual(['kon'])
  })
})

describe('the rest', () => {
  it('flattens the beats in order', () => {
    expect(flatten({ scenes: [scene, { beats: [{ line: {} }] }] }).map((b) => [b.scene, b.at])).toEqual([
      [0, 0], [0, 1], [0, 2], [0, 3], [0, 4], [1, 0],
    ])
  })

  it('opens each scene on its caption', () => {
    const list = steps({ scenes: [{ beats: [{}, {}] }, { beats: [{}] }] })
    expect(list.map((x) => [x.kind, x.scene, x.at])).toEqual([
      ['caption', 0, -1], ['beat', 0, 0], ['beat', 0, 1], ['caption', 1, -1], ['beat', 1, 0],
    ])
    expect(stageAt(scene, -1).actors.map((a) => a.who)).toEqual(['tsuru'])
  })

  it('credits each voice once', () => {
    expect(voiceCredits({ kon: { voice: 'zundamon' }, rai: { voice: 'kotarou' }, tsuru: { voice: 'metan' }, o: { voice: 'metan' } }))
      .toEqual(['VOICEVOX:ずんだもん', 'VOICEVOX:白上虎太郎', 'VOICEVOX:四国めたん'])
  })

  it('places a prop on its depth, mirrored when flipped, with its halos', () => {
    const p = { x: 50, z: 1, scale: 1, w: 20, h: 58, anchor: [10, 56], lights: [[13.5, 21, 30]] }
    const box = propBox(p)
    expect(box.left).toBeCloseTo(((160 - 10) / 320) * 100)
    expect(box.top).toBeCloseTo(((196 - 56) / 240) * 100)
    expect(box.halos[0].x).toBeCloseTo(67.5)
    expect(propBox({ ...p, flip: true }).halos[0].x).toBeCloseTo(32.5)
    expect(lightsShow('nuit') && lightsShow('soir') && !lightsShow('jour')).toBe(true)
  })

  it('stands an inhabitant on its feet', () => {
    const box = actorBox({ w: 40, h: 48, anchor: [20, 46] })
    expect(box.top + box.height * (46 / 48)).toBeCloseTo((222 / 240) * 100)
  })

  it('fades the furigana of the words read well, and finds a line audio only when made', () => {
    expect([...fadeOf([{ t: '駅', s: 'eki' }, { t: 'の' }, { t: '雪', s: 'yuki' }], { eki: 'gone' })]).toEqual([[0, 'gone']])
    expect(lineAudio({ audio: 'kon/abc' }, new Set(['kon/abc']))).toBe('/audio/monde/kon/abc.m4a')
    expect(lineAudio({ audio: 'kon/abc' }, new Set())).toBe(null)
    expect(lineAudio({}, new Set(['x']))).toBe(null)
    expect(plain([{ t: '雪', r: 'ゆき' }, { t: '。' }])).toBe('雪。')
    expect(speakerOf({ choose: { prompt: { who: 'tsuru' } } })).toBe('tsuru')
  })

  it('says why an episode waits', () => {
    const day = (iso) => `[${iso}]`
    expect(waitWords({ reason: 'week', on: '2026-12-13' }, day)).toEqual({ key: 'episodes.wait.week', vars: { day: '[2026-12-13]' } })
    expect(waitWords({ reason: 'words', missing: ['提灯', '毎晩'] }, day).vars.words).toBe('提灯、毎晩')
    expect(waitWords({ reason: 'session' }, day).key).toBe('episodes.wait.session')
    expect(formatDay('2026-12-13', 'fr')).toBe('dimanche 13 décembre')
    expect(formatDay('2026-12-13', 'en')).toBe('Sunday 13 December')
  })

  it('keeps punctuation with the word before it, unless that word has furigana', () => {
    const segs = keepPunctuation([{ t: 'ついた', g: 'x' }, { t: '！' }, { t: ' ' }, { t: '駅', r: 'えき' }, { t: '。' }])
    expect(segs.map((s) => s.t)).toEqual(['ついた！', ' ', '駅', '。'])
    expect(segs[0].g).toBe('x')
  })

  it('draws the same flakes every time', () => {
    expect(flakes()).toEqual(flakes())
    expect(flakes().length).toBe(18)
  })
})
