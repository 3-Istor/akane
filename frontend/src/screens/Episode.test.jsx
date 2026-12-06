import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import { setLanguage, t } from '../i18n/index.js'
import { Choice, Line, Stage } from './Episode.jsx'
import { EpisodeCard } from './Episodes.jsx'

const KON = { name_jp: 'コン', name_fr: 'Kon', art: 'kon', w: 40, h: 48, anchor: [20, 46], parts: { tail: 'kon-tail', blink: 'kon-blink', pivot: [23, 44.4] }, voice: 'zundamon' }
const SCENE = {
  id: 'gare',
  caption: 'Il neige.',
  decor: {
    time: 'nuit', season: 'hiver', weather: 'neige', ground: 'neige',
    props: [
      { id: 'gare', art: 'eki', x: 50, z: 0, scale: 1, flip: false, lit: true, w: 256, h: 176, anchor: [128, 170], seasonal: true, lights: [[82.5, 98.5, 34]], name: { seg: [{ t: '駅', r: 'えき', s: 'eki', g: 'gare' }], fr: 'la gare' } },
      { id: 'l1', art: 'lanterne', x: 10, z: 2, scale: 1, flip: true, lit: false, w: 20, h: 58, anchor: [10, 56], seasonal: true, lights: [[13.5, 21, 30]] },
    ],
  },
  cast: [],
  beats: [
    { stage: [{ who: 'kon', enter: 'w', x: 40 }], line: { who: 'kon', seg: [{ t: 'コン' }, { t: '！' }], fr: 'Kon !' } },
    { stage: [{ prop: 'l1', lit: true }], line: { who: 'kon', seg: [{ t: 'ついた', g: 'allumée' }, { t: '！' }], fr: 'Allumée !' } },
  ],
}

const render = (c, props) => renderToStaticMarkup(createElement(c, props))

describe('Stage', () => {
  it('draws the season’s drawings, the named ones as buttons, halos only where lit', () => {
    setLanguage('fr')
    const html = render(Stage, { scene: SCENE, upto: 0, cast: { kon: KON }, speaker: 'kon', pose: null, look: null, onLook: () => {}, still: false })
    expect(html).toContain('src="/monde/eki-hiver.svg"')
    expect(html).toContain('src="/monde/lanterne-hiver.svg"')
    expect(html).toContain('aria-label="駅, la gare"')
    expect(html.match(/class="ep-halo"/g)).toHaveLength(1) // the station is lit, the lantern not yet
    expect(html).toContain('src="/monde/kon-tail.svg"')
    expect(html).toContain('ep-actor--enter')
    expect(html).toContain('is-talking')
    expect(html.match(/class="ep-flake"/g)).toHaveLength(18)
    expect(html).toContain('aria-label="Il neige."')
  })

  it('lights the lantern on its beat, and keeps the snow away when motion is reduced', () => {
    const html = render(Stage, { scene: SCENE, upto: 1, cast: { kon: KON }, speaker: 'kon', look: 'gare', onLook: () => {}, still: true })
    expect(html.match(/class="ep-halo"/g)).toHaveLength(2)
    expect(html).not.toContain('ep-flake')
    expect(html).not.toContain('ep-actor--enter')
    expect(html).toContain('class="ep-look"') // the station named on a tag
  })
})

describe('Line and Choice', () => {
  it('keeps the punctuation with its word and shows the translation only when asked', () => {
    const line = SCENE.beats[1].line
    expect(render(Line, { line, fade: {}, furigana: false, showTr: false, audioSet: new Set(), t, id: 'x' })).not.toContain('Allumée')
    const html = render(Line, { line, fade: {}, furigana: false, showTr: true, audioSet: new Set(), t, id: 'x' })
    expect(html).toContain('Allumée !')
    expect(html).toContain('ついた！')
    expect(html).not.toContain('speaker') // no voice made: no button
  })

  it('marks a first miss without giving the answer, then the right one after two', () => {
    const beat = { id: 'merci', choose: { options: [{ id: 'a', seg: [{ t: 'ありがとう' }], fr: 'Merci' }, { id: 'b', seg: [{ t: 'ごめん' }], fr: 'Pardon' }] } }
    const first = render(Choice, { episodeId: 'e', beat, answer: { chosen: 'b', ok: false, wrong: ['b'], tries: 1 }, setAnswer: () => {}, furigana: false, showTr: false, t })
    expect(first).toContain('choice--ko')
    expect(first).not.toContain('choice--answer')
    expect(first).not.toContain('choice-verdict--ko')
    const second = render(Choice, { episodeId: 'e', beat, answer: { chosen: 'b', ok: false, answer: 'a', wrong: ['b'], tries: 2 }, setAnswer: () => {}, furigana: false, showTr: false, t })
    expect(second).toContain('choice--answer')
    expect(second).toContain('choice-verdict--ko')
    expect(second).toContain('ありがとう')
  })
})

describe('EpisodeCard', () => {
  const day = (iso) => `le ${iso}`
  it('keeps a later episode shut, says when the next one comes, links an open one', () => {
    expect(render(EpisodeCard, { ep: { id: 'hiver-2', n: 2, status: 'later' }, t, day })).not.toContain('href')
    const waiting = render(EpisodeCard, { ep: { id: 'hiver-2', n: 2, status: 'wait', wait: { reason: 'week', on: '2026-12-13' }, title_jp: '暗い提灯', title_reading: 'くらいちょうちん', title_fr: 'Les lanternes', summary_fr: 's' }, t, day })
    expect(waiting).toContain('Le prochain épisode arrive le 2026-12-13.')
    expect(waiting).not.toContain('href')
    const open = render(EpisodeCard, { ep: { id: 'hiver-1', n: 1, status: 'open', title_jp: '雪の駅', title_reading: 'ゆきのえき', title_fr: 'La gare', summary_fr: 's' }, t, day })
    expect(open).toContain('href="#/episodes/hiver-1"')
    expect(open).toContain('Nouvel épisode')
  })
})
