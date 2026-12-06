import { readFileSync } from 'node:fs'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import { setLanguage } from '../i18n/index.js'
import { FinishedToday, LineActions, LineControl, LookedUpWords, PickedWords, Player } from './Story.jsx'

const noop = () => {}
const render = (component, props) => renderToStaticMarkup(createElement(component, props))

describe('Player', () => {
  const props = { total: 14, current: 2, onStart: noop, onPause: noop, onResume: noop, onStop: noop, onRestart: noop }

  it('puts play, stop and start again side by side with the speed, stop off until the story is heard', () => {
    const html = render(Player, { ...props, listening: false, paused: false })
    expect(html).toContain('aria-label="Écouter l&#x27;histoire"')
    expect(html).toMatch(/aria-label="Arrêter l&#x27;écoute"[^>]*disabled=""/)
    expect(html).toContain('aria-label="Reprendre au début"')
    expect(html).toContain('aria-label="Vitesse de la voix"')
    for (const r of ['0,75', '1', '1,25', '1,5']) expect(html).toContain(`aria-label="Vitesse ×${r}"`)
    expect(html).not.toContain('story__player--on')
  })

  it('becomes pause and stays at the top while the story is heard, in English too', () => {
    setLanguage('en')
    const html = render(Player, { ...props, listening: true, paused: false })
    expect(html).toContain('story__player--on')
    expect(html).toContain('aria-label="Pause playback"')
    expect(html).toContain('aria-label="Stop playback"')
    expect(html).not.toMatch(/aria-label="Stop playback"[^>]*disabled/)
    expect(html).toContain('Sentence 3 / 14')
    expect(html).toContain('<span class="speed__x">×</span>0.75')
  })
})

describe('a sentence’s actions', () => {
  it('opens from a small control that says what it holds', () => {
    const html = render(LineControl, { n: 2, on: false, open: true, onToggle: noop })
    expect(html).toContain('aria-label="Phrase 3 : écouter, lire d&#x27;ici, traduire"')
    expect(html).toContain('aria-expanded="true"')
    expect(html).toContain('aria-controls="story-line-2"')
  })

  it('offers listen only, read from here and translate, each labelled', () => {
    const html = render(LineActions, { n: 0, audio: true, tr: 'Il pleut.', translated: false, onListen: noop, onFromHere: noop, onTranslate: noop })
    expect(html).toContain('aria-label="Écouter seulement la phrase 1"')
    expect(html).toContain('aria-label="Lire l&#x27;histoire à partir de la phrase 1"')
    expect(html).toContain('aria-label="Traduire la phrase 1"')
    expect(html).toContain('aria-pressed="false"')
    expect(html).toContain('>Traduire<')
  })

  it('offers only what exists: no audio, no listen; no translation, no translate', () => {
    const noAudio = render(LineActions, { n: 0, audio: false, tr: 'Il pleut.', translated: true, onListen: noop, onFromHere: noop, onTranslate: noop })
    expect(noAudio).not.toContain('Écouter seulement')
    expect(noAudio).toContain('>Masquer<')
    const noTr = render(LineActions, { n: 0, audio: true, tr: null, translated: false, onListen: noop, onFromHere: noop, onTranslate: noop })
    expect(noTr).not.toContain('Traduire')
  })
})

describe('the looked-up words', () => {
  const words = [
    { slug: 'ueno', jp: '上野公園', reading: 'うえのこうえん', gloss: 'parc d’Ueno' },
    { slug: 'sushi', jp: 'すし', reading: 'すし', gloss: 'sushi' },
  ]

  it('give each word two choices, none taken by default; a word without kanji only "new word"', () => {
    const html = render(LookedUpWords, { words, choices: new Map(), onChoose: noop })
    expect(html.match(/Mot nouveau/g)).toHaveLength(2)
    expect(html.match(/Je connais le mot, pas le kanji/g)).toHaveLength(1)
    expect(html).not.toContain('aria-pressed="true"')
  })

  it('show the choice taken', () => {
    setLanguage('en')
    const html = render(LookedUpWords, { words, choices: new Map([['ueno', 'kanji']]), onChoose: noop })
    expect(html).toMatch(/aria-pressed="true"[^>]*>.*Known word, new kanji/)
    expect(html).toContain('New word')
  })

  it('are listed at the end with their kind', () => {
    const html = render(PickedWords, {
      picks: [
        { slug: 'ueno', jp: '上野公園', reading: 'うえのこうえん', kind: 'kanji' },
        { slug: 'ame', jp: '雨', reading: 'あめ', kind: 'new' },
      ],
    })
    expect(html).toContain('Tes choix')
    expect(html).toContain('kanji à lire')
    expect(html).toContain('mot nouveau')
    expect(render(PickedWords, { picks: [] })).toBe('')
  })
})

describe('a story finished today, opened again', () => {
  it('says so on top of its text, with the way to its end', () => {
    const html = render(FinishedToday, { onSeeEnd: noop })
    expect(html).toContain("Histoire finie aujourd&#x27;hui")
    expect(html).toMatch(/<button type="button" class="link-action">Voir la fin<\/button>/)
    setLanguage('en')
    expect(render(FinishedToday, { onSeeEnd: noop })).toContain('See the end')
    setLanguage('fr')
  })

  // From the list: the text, to reread. Where the learner left the end (back from writing a sentence, a reload):
  // the end, as before (lib/endstate.js keeps the address in step).
  it('opens on the text unless the address asks for the end, which follows the face shown', () => {
    const source = readFileSync(new URL('./Story.jsx', import.meta.url), 'utf8')
    expect(source).toContain("setPhase(wantsStoryEnd(window.location.hash) ? saved.phase : 'reading')")
    expect(source).toMatch(/phase === 'quiz' \|\| phase === 'finished'\) markStoryEnd\(slug, true\)/)
    expect(source).toMatch(/endKept && phase === 'reading' && <FinishedToday onSeeEnd=\{seeEnd\} \/>/)
    const writing = readFileSync(new URL('./Writing.jsx', import.meta.url), 'utf8')
    expect(writing).toContain('storyHash(story, { end: true })')
  })
})
