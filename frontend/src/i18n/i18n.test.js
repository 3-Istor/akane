import { readdirSync, readFileSync } from 'node:fs'
import { dirname, join, relative } from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import en from './en.js'
import atelier from './atelier.js'
import calendrier from './calendrier.js'
import carnet from './carnet.js'
import debut from './debut.js'
import kana from './kana.js'
import ecrire from './ecrire.js'
import episodes from './episodes.js'
import fr from './fr.js'
import labo from './labo.js'
import mistakes from './mistakes.js'
import news from './news.js'
import mesures from './mesures.js'
import kanjinav from './kanjinav.js'
import origins from './origins.js'
import placement from './placement.js'
import quartiers from './quartiers.js'
import story from './story.js'
import survival from './survival.js'
import { addTexts, deviceLanguage, effectiveLanguage, getLanguage, has, pluralForm, setLanguage, t } from './index.js'

// A key and its plural forms are one entry: {placeholders} are compared over all its forms
// (English "once" and "{n} times" against French "{n} fois").
function entries(dict) {
  const out = {}
  for (const [key, value] of Object.entries(dict)) {
    const base = key.replace(/_(one|other)$/, '')
    out[base] ??= new Set()
    for (const m of value.matchAll(/\{(\w+)\}/g)) out[base].add(m[1])
  }
  return out
}

// The lazy parts: the module that registers each (addTexts, at the top of its module), and the only files that may read
// its keys (that module and what it imports, all outside the main chunk).
const PARTS = [
  { texts: survival, by: 'lib/survival.js', readers: /^(lib\/survival\.js|screens\/Survival\.jsx)$/ },
  { texts: carnet, by: 'lib/carnet.js', readers: /^(lib\/carnet\.js|screens\/(Carnet|KonExtra)\.jsx)$/ },
  { texts: calendrier, by: 'components/calendar/CalendarSheet.jsx', readers: /^components\/calendar\/CalendarSheet\.jsx$/ },
  { texts: atelier, by: 'components/atelier/AtelierLesson.jsx', readers: /^(components\/atelier\/\w+\.jsx|screens\/Atelier\.jsx|lib\/atelier\.js)$/ },
  {
    texts: ecrire,
    by: 'components/writing/PathItem.jsx',
    readers: /^(components\/writing\/(PathItem|WritingSlot)\.jsx|screens\/(Writing|Settings|Kanji)\.jsx)$/,
  },
  { texts: episodes, by: 'screens/Episodes.jsx', readers: /^(screens\/Episodes?\.jsx|lib\/episode\.js)$/ },
  { texts: labo, by: 'screens/Labo.jsx', readers: /^(screens\/Labo\.jsx|components\/labo\/\w+Demo\.jsx|components\/labo\/DemoCard\.jsx|lib\/twins\.js)$/ },
  // Pratiquer reads only mistakes.title, which stays in the main dictionaries.
  { texts: mistakes, by: 'screens/Mistakes.jsx', readers: /^screens\/(Mistakes|Practice)\.jsx$/ },
  { texts: news, by: 'screens/News.jsx', readers: /^(screens\/News\.jsx|lib\/news\.js)$/ },
  { texts: mesures, by: 'screens/Admin.jsx', readers: /^components\/labo\/Admin(Features|Perf)\.jsx$/ },
  { texts: debut, by: 'components/debut/texts.js', readers: /^(components\/debut\/\w+\.jsx|screens\/Placement\.jsx)$/ },
  { texts: kana, by: 'screens/KanaPath.jsx', readers: /^(screens\/KanaPath\.jsx|components\/kana\/\w+\.jsx)$/ },
  { texts: kanjinav, by: 'components/kanji/KanjiNav.jsx', readers: /^components\/kanji\/KanjiNav\.jsx$/ },
  { texts: origins, by: 'components/origins/Origin.jsx', readers: /^components\/origins\/Origin\.jsx$/ },
  { texts: placement, by: 'screens/Placement.jsx', readers: /^screens\/Placement\.jsx$/ },
  { texts: quartiers, by: 'components/quartiers/QuartersMap.jsx', readers: /^(components\/quartiers\/\w+\.jsx|lib\/quartiers\.js|screens\/Quartiers\.jsx)$/ },
  { texts: story, by: 'screens/Story.jsx', readers: /^screens\/Story\.jsx$/ },
]

const SRC = join(dirname(fileURLToPath(import.meta.url)), '..')
function sources(dir = SRC) {
  return readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
    const path = join(dir, e.name)
    if (e.isDirectory()) return e.name === 'i18n' || e.name === 'vendor' ? [] : sources(path)
    return /\.jsx?$/.test(e.name) && !/\.test\.jsx?$/.test(e.name) ? [path] : []
  })
}

describe('dictionaries', () => {
  it('read the keys of a lazy part only where that part is registered', () => {
    const files = sources().map((path) => [relative(SRC, path).replaceAll('\\', '/'), readFileSync(path, 'utf8')])
    for (const { texts, by, readers } of PARTS) {
      expect(files.find(([name]) => name === by)?.[1], by).toMatch(/^addTexts\(\w+\)$/m)
      const prefixes = [...new Set(Object.keys(texts.fr).map((key) => key.split('.')[0]))]
      const reading = files.filter(([, text]) => prefixes.some((p) => new RegExp(`['"\`]${p}\\.[\\w$]`).test(text)))
      for (const [name] of reading) expect([name, readers.test(name)]).toEqual([name, true])
    }
  })

  it('have the same keys', () => {
    expect(Object.keys(en).sort()).toEqual(Object.keys(fr).sort())
  })

  it('have the same placeholders for every key', () => {
    const a = entries(fr)
    const b = entries(en)
    for (const key of Object.keys(a)) expect([key, [...b[key]].sort()]).toEqual([key, [...a[key]].sort()])
  })

  it('give both plural forms together', () => {
    for (const dict of [fr, en]) {
      for (const key of Object.keys(dict)) {
        const m = /^(.*)_(one|other)$/.exec(key)
        if (m) expect(dict).toHaveProperty(`${m[1]}_${m[2] === 'one' ? 'other' : 'one'}`)
      }
    }
  })

  it('the lazy parts have the same keys and placeholders, never a key of the main dictionaries', () => {
    for (const part of PARTS.map((p) => p.texts)) {
      expect(Object.keys(part.en).sort()).toEqual(Object.keys(part.fr).sort())
      const a = entries(part.fr)
      const b = entries(part.en)
      for (const key of Object.keys(a)) expect([key, [...b[key]].sort()]).toEqual([key, [...a[key]].sort()])
      for (const key of Object.keys(part.fr)) expect([key, key in fr]).toEqual([key, false])
    }
  })

  it('never use an em dash and are never empty', () => {
    for (const dict of [fr, en, ...PARTS.flatMap((p) => [p.texts.fr, p.texts.en])]) {
      for (const [key, value] of Object.entries(dict)) {
        expect([key, value.includes('—')]).toEqual([key, false])
        expect(value.trim(), key).not.toBe('')
      }
    }
  })
})

describe('t', () => {
  it('reads the current language and fills placeholders', () => {
    setLanguage('en')
    expect(t('home.hello', { name: 'Brian' })).toBe('Hello Brian')
    setLanguage('fr')
    expect(t('home.hello', { name: 'Brian' })).toBe('Bonjour Brian')
  })

  it('picks the plural form: 0 is singular in French, plural in English', () => {
    expect(t('count.reviews', { n: 0 })).toBe('0 révision')
    expect(t('count.reviews', { n: 2 })).toBe('2 révisions')
    setLanguage('en')
    expect(t('count.reviews', { n: 0 })).toBe('0 reviews')
    expect(t('count.reviews', { n: 1 })).toBe('1 review')
    expect(t('common.times', { n: 1 })).toBe('once')
    expect(pluralForm('fr', 1)).toBe('one')
  })

  it('reads the texts a lazy screen adds, in its language', () => {
    expect(has('episodes.title')).toBe(false)
    addTexts(episodes)
    expect(t('episodes.episodeN', { n: 2 })).toBe('Épisode 2')
    setLanguage('en')
    expect(t('episodes.episodeN', { n: 2 })).toBe(episodes.en['episodes.episodeN'].replace('{n}', '2'))
    setLanguage('fr')
  })

  it('falls back to the key when it is unknown', () => {
    expect(t('nope.nothing')).toBe('nope.nothing')
  })
})

describe('language', () => {
  it('follows the device when there is no choice: French for fr-*, English otherwise', () => {
    expect(deviceLanguage({ language: 'fr-FR' })).toBe('fr')
    expect(deviceLanguage({ language: 'FR' })).toBe('fr')
    expect(deviceLanguage({ language: 'en-GB' })).toBe('en')
    expect(deviceLanguage({ language: 'ja-JP' })).toBe('en')
    expect(deviceLanguage({})).toBe('en')
    expect(effectiveLanguage(null, { language: 'fr-CA' })).toBe('fr')
    expect(effectiveLanguage('en', { language: 'fr-CA' })).toBe('en')
    expect(effectiveLanguage('fr', { language: 'en-US' })).toBe('fr')
  })

  it('updates <html lang> when it changes', () => {
    setLanguage('en')
    expect(getLanguage()).toBe('en')
    if (typeof document !== 'undefined') expect(document.documentElement.lang).toBe('en')
  })
})
