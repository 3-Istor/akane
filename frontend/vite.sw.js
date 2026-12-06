import { createHash } from 'node:crypto'
import { readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { gzipSync } from 'node:zlib'

// Writes dist/sw.js, Akane's service worker (docs/qualite-de-service.md, « Service worker »): the rules of
// src/sw/rules.js and the worker of src/sw/worker.js, with this build's lists.
//   PRECACHE  the app shell, fetched when the worker installs: the first load (JS, CSS, preloaded font), every
//             screen and what it imports, the art chunks; not the game world (PixiJS and src/monde/, the `monde`
//             group of budget.json), the handwriting patterns, the English dictionary nor the SVG of the shrine
//             scenes (their atlases are drawn) but OFFLINE_SCENE's: those are kept the first time they are used.
//             The SVG of the village square and the quarters map's backdrop (6 and 5 KB gzip) stay precached:
//             offline, before their atlas was ever kept, they are drawn instead of an empty frame.
//   ALL       every file of the build: what the cache may keep (anything else is dropped once the build is active).
// The precache's gzip size is checked against budget.json `serviceWorker.precacheGzip` (a build over it fails).

// Decor and CalendarSheet: le calendrier d'Akane's decor and "?" sheet, kept by the cache at their first use (decoration,
// never needed offline: Home draws the plain button without them).
const NOT_PRECACHED_CHUNKS = new Set(['patterns', 'en', 'Decor', 'CalendarSheet'])
// The drawings of the living session button, one small chunk each: fetched for the design of the day only.
const CALENDAR_ART = /\/src\/art\/calendrier\//
// The SVG of the flattened shrine scenes (tools/art/flatten.py): the page draws their atlases; the SVG is only a
// fallback, and OFFLINE_SCENE's stands for all of them offline.
const FLAT_SVG = /\/src\/art\/scene-(?!cuisine|village)[\w-]+\.svg/
// The one shrine SVG precached (12 KB gzip): offline, Home draws it when no atlas of a shrine scene was ever kept
// (FlatScene.jsx, OFFLINE_SCENE). Never an empty shrine.
export const OFFLINE_SCENE = 'scene-jour'
const OFFLINE_SVG = `/src/art/${OFFLINE_SCENE}.svg`

const gz = (data) => gzipSync(typeof data === 'string' ? Buffer.from(data) : data, { level: 9 }).length

// Pure: the lists from the bundle (Rolldown output) and the built index.html. Exported for its test.
export function swLists(bundle, html, worldPatterns = []) {
  const files = Object.values(bundle)
  const idsOf = (c) => (c.moduleIds ?? Object.keys(c.modules ?? {})).map((id) => id.replaceAll('\\', '/'))
  const preloaded = new Set([...html.matchAll(/<link rel="preload" href="\/([^"]+)"/g)].map((m) => m[1]))
  const entry = files.find((c) => c.type === 'chunk' && c.isEntry)
  const skipped = (c) => {
    const ids = idsOf(c)
    return (
      NOT_PRECACHED_CHUNKS.has(c.name) ||
      (ids.length > 0 && ids.every((id) => CALENDAR_ART.test(id))) ||
      ids.some((id) => worldPatterns.some((p) => id.includes(p))) ||
      (ids.length > 0 && ids.every((id) => FLAT_SVG.test(id) && !id.includes(OFFLINE_SVG)))
    )
  }
  const chunks = files.filter((f) => f.type === 'chunk' && f.fileName.startsWith('assets/'))
  const kept = chunks.filter((c) => !skipped(c))
  // CSS comes with the chunks that import it: a stylesheet only the world imports stays out.
  const css = new Set(kept.flatMap((c) => [...(c.viteMetadata?.importedCss ?? [])]))
  const precache = [
    ...kept.map((c) => c.fileName),
    ...[...css].filter((n) => n.startsWith('assets/')),
    ...[...preloaded].filter((n) => files.some((f) => f.fileName === n)),
  ]
  const all = files.map((f) => f.fileName).filter((n) => n.startsWith('assets/'))
  const sizeOf = (name) => {
    const f = bundle[name] ?? files.find((x) => x.fileName === name)
    const data = f.type === 'chunk' ? f.code : f.source
    return name.endsWith('.woff2') ? data.length : gz(data)
  }
  return {
    entry: `/${entry.fileName}`,
    precache: precache.sort().map((n) => `/${n}`),
    all: all.sort().map((n) => `/${n}`),
    precacheGzip: precache.reduce((n, f) => n + sizeOf(f), 0),
  }
}

// The worker's source: the rules (their `export`s dropped) and the worker, after this build's constants.
export function workerSource({ build, entry, precache, all }, rules, worker) {
  return [
    `// Akane's service worker, written by frontend/vite.sw.js at build ${build}. Do not edit: see src/sw/.`,
    `const BUILD = ${JSON.stringify(build)}`,
    `const ENTRY = ${JSON.stringify(entry)}`,
    `const PRECACHE = ${JSON.stringify(precache)}`,
    `const ALL = ${JSON.stringify(all)}`,
    rules.replace(/^export /gm, ''),
    worker,
  ].join('\n')
}

export default function serviceWorker({ budgetFile = new URL('./budget.json', import.meta.url), src = new URL('./src/sw/', import.meta.url) } = {}) {
  let outDir = 'dist'
  return {
    name: 'akane-service-worker',
    apply: 'build',
    enforce: 'post',
    configResolved(config) {
      outDir = config.build.outDir
    },
    writeBundle(options, bundle) {
      const dir = options.dir ?? outDir
      const budget = JSON.parse(readFileSync(budgetFile, 'utf8'))
      const html = readFileSync(join(dir, 'index.html'), 'utf8')
      const lists = swLists(bundle, html, budget.groups?.monde?.modules ?? [])
      const rules = readFileSync(new URL('rules.js', src), 'utf8')
      const worker = readFileSync(new URL('worker.js', src), 'utf8')
      const build = createHash('sha256')
        .update(JSON.stringify([lists.precache, lists.all, html, rules, worker]))
        .digest('hex')
        .slice(0, 12)
      writeFileSync(join(dir, 'sw.js'), workerSource({ ...lists, build }, rules, worker))
      const limit = budget.serviceWorker?.precacheGzip
      if (process.env.BUDGET_REPORT) {
        console.log(`  service worker precache ${`${(lists.precacheGzip / 1024).toFixed(1)} KB`.padStart(14)}  ${limit ? `${(limit / 1024).toFixed(1)} KB` : ''}, ${lists.precache.length} files`)
      }
      if (limit && lists.precacheGzip > limit) {
        throw new Error(
          `Size budget exceeded: service worker precache ${(lists.precacheGzip / 1024).toFixed(1)} KB > budget ` +
            `${(limit / 1024).toFixed(1)} KB (${lists.precache.length} files). A big lazy chunk joined the app shell? ` +
            'See NOT_PRECACHED_CHUNKS in frontend/vite.sw.js and docs/qualite-de-service.md.',
        )
      }
      console.log(`service worker: build ${build}, precache ${(lists.precacheGzip / 1024).toFixed(1)} KB in ${lists.precache.length} files`)
    },
  }
}
