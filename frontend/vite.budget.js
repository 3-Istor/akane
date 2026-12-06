import { readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { gzipSync } from 'node:zlib'

// Size budgets of the production build (docs/qualite-de-service.md, budgets in budget.json): `vite build` fails
// when the first load, a screen's chunks, another lazy chunk or the fonts grow past their budget, or when a module
// that must stay lazy (the game world) slips into the first load. Sizes are gzip -9, as the Dockerfile serves them;
// fonts are woff2 and counted as they are.
//   BUDGET_REPORT=1 npx vite build   prints every measure next to its budget
//   BUDGET_JSON=/tmp/b.json          also writes the measures as JSON (make qos-browser: the world's files, which
//                                    Home must never ask for)

const gz = (data) => gzipSync(typeof data === 'string' ? Buffer.from(data) : data, { level: 9 }).length

// Pure: measures from the bundle (Rollup/Rolldown output) and the built index.html. Exported for its test.
export function measureBundle(bundle, html, groups = {}) {
  const chunks = Object.values(bundle).filter((c) => c.type === 'chunk')
  const byFile = new Map(Object.values(bundle).map((c) => [c.fileName, c]))
  const size = new Map()
  const sizeOf = (file) => {
    if (!size.has(file)) {
      const c = byFile.get(file)
      size.set(file, c.type === 'chunk' ? gz(c.code) : file.endsWith('.woff2') ? c.source.length : gz(c.source))
    }
    return size.get(file)
  }
  // A chunk with its static imports and their CSS: what is fetched before it runs.
  const closure = (file, seen = new Set()) => {
    if (seen.has(file)) return seen
    seen.add(file)
    const c = byFile.get(file)
    for (const css of c.viteMetadata?.importedCss ?? []) seen.add(css)
    for (const dep of c.imports ?? []) closure(dep, seen)
    return seen
  }
  const sum = (files) => [...files].reduce((n, f) => n + sizeOf(f), 0)

  const entry = chunks.find((c) => c.isEntry)
  const initial = closure(entry.fileName)
  const preloaded = [...html.matchAll(/<link rel="preload" href="\/([^"]+)"/g)].map((m) => m[1]).filter((f) => byFile.has(f))
  const initialJs = [...initial].filter((f) => f.endsWith('.js'))
  const initialCss = [...initial].filter((f) => f.endsWith('.css'))
  const modules = new Set(initialJs.flatMap((f) => byFile.get(f).moduleIds ?? Object.keys(byFile.get(f).modules ?? {})))

  const screens = {}
  const lazy = {}
  for (const c of chunks) {
    if (initial.has(c.fileName)) continue
    lazy[c.fileName] = { name: c.name, gzip: sizeOf(c.fileName) }
    const screen = c.isDynamicEntry && c.facadeModuleId?.replaceAll('\\', '/').match(/\/src\/screens\/(\w+)\.jsx$/)
    if (screen) {
      const own = [...closure(c.fileName)].filter((f) => !initial.has(f))
      screens[screen[1]] = { gzip: sum(own), files: own.length }
    }
  }
  // A group: every lazy chunk holding one of its modules (e.g. the game world and its engine, loaded bit by bit).
  const idsOf = (c) => (c.moduleIds ?? Object.keys(c.modules ?? {})).map((id) => id.replaceAll('\\', '/'))
  const groupSizes = {}
  for (const [name, patterns] of Object.entries(groups)) {
    const files = chunks.filter((c) => !initial.has(c.fileName) && idsOf(c).some((id) => patterns.some((p) => id.includes(p))))
    groupSizes[name] = { gzip: sum(files.map((c) => c.fileName)), files: files.length, fileNames: files.map((c) => c.fileName) }
  }
  const fonts = Object.values(bundle).filter((a) => a.type === 'asset' && a.fileName.endsWith('.woff2'))
  // The pre-rendered pictures (tools/art/flatten.py, src/art/flat/): one atlas per picture and density, fetched by the
  // screen that draws it.
  const atlases = Object.values(bundle).filter((a) => a.type === 'asset' && /@[23]x-[\w-]+\.webp$/.test(a.fileName))
  return {
    initial: {
      entryJsGzip: sizeOf(entry.fileName),
      jsGzip: sum(initialJs),
      cssGzip: sum(initialCss),
      htmlGzip: gz(html),
      preloadedFontBytes: sum(preloaded),
      totalBytes: sum(initial) + gz(html) + sum(preloaded),
      files: initial.size + 1 + preloaded.length,
    },
    initialModules: [...modules],
    screens,
    groups: groupSizes,
    lazy,
    flatAtlases: {
      totalBytes: atlases.reduce((n, a) => n + a.source.length, 0),
      largestFileBytes: Math.max(0, ...atlases.map((a) => a.source.length)),
      files: atlases.length,
    },
    fonts: {
      totalBytes: fonts.reduce((n, a) => n + a.source.length, 0),
      largestFileBytes: Math.max(0, ...fonts.map((a) => a.source.length)),
      files: fonts.length,
    },
  }
}

// Pure: the list of budget failures, empty when everything fits.
export function checkBudget(m, budget) {
  const fails = []
  const over = (what, value, limit) => {
    if (limit != null && value > limit) fails.push(`${what}: ${kb(value)} > budget ${kb(limit)}`)
  }
  for (const [key, limit] of Object.entries(budget.initial)) over(`first load ${key}`, m.initial[key], limit)
  for (const [name, s] of Object.entries(m.screens)) over(`screen ${name}`, s.gzip, budget.screens[name] ?? budget.screens.default)
  for (const [name, g] of Object.entries(m.groups ?? {})) over(`group ${name}`, g.gzip, budget.groups?.[name]?.gzip)
  for (const c of Object.values(m.lazy)) over(`lazy chunk ${c.name}`, c.gzip, budget.lazyChunks[c.name] ?? budget.lazyChunks.default)
  for (const [key, limit] of Object.entries(budget.fonts)) over(`fonts ${key}`, m.fonts[key], limit)
  for (const [key, limit] of Object.entries(budget.flatAtlases ?? {})) if (!key.startsWith('_')) over(`flat atlases ${key}`, m.flatAtlases?.[key], limit)
  for (const pattern of budget.neverInFirstLoad ?? []) {
    const hit = m.initialModules.find((id) => id.replaceAll('\\', '/').includes(pattern))
    if (hit) fails.push(`${pattern} must stay lazy, but ${hit} is in the first load`)
  }
  return fails
}

const kb = (n) => `${(n / 1024).toFixed(1)} KB`

export default function sizeBudget(budgetFile = new URL('./budget.json', import.meta.url)) {
  let outDir = 'dist'
  return {
    name: 'akane-size-budget',
    apply: 'build',
    enforce: 'post',
    configResolved(config) {
      outDir = config.build.outDir
    },
    writeBundle(options, bundle) {
      const budget = JSON.parse(readFileSync(budgetFile, 'utf8'))
      const html = readFileSync(join(options.dir ?? outDir, 'index.html'), 'utf8')
      const groups = Object.fromEntries(Object.entries(budget.groups ?? {}).map(([k, g]) => [k, g.modules]))
      const m = measureBundle(bundle, html, groups)
      if (process.env.BUDGET_JSON) writeFileSync(process.env.BUDGET_JSON, JSON.stringify({ ...m, initialModules: undefined }, null, 1))
      if (process.env.BUDGET_REPORT) {
        const rows = [
          ...Object.entries(m.initial).map(([k, v]) => [`first load ${k}`, v, budget.initial[k]]),
          ...Object.entries(m.fonts).map(([k, v]) => [`fonts ${k}`, v, budget.fonts[k]]),
          ...Object.entries(m.flatAtlases).map(([k, v]) => [`flat atlases ${k}`, v, budget.flatAtlases?.[k]]),
          ...Object.entries(m.groups).map(([k, v]) => [`group ${k}`, v.gzip, budget.groups[k].gzip]),
          ...Object.entries(m.screens).sort().map(([k, v]) => [`screen ${k}`, v.gzip, budget.screens[k] ?? budget.screens.default]),
          ...Object.values(m.lazy)
            .sort((a, b) => b.gzip - a.gzip)
            .slice(0, 12)
            .map((c) => [`lazy chunk ${c.name}`, c.gzip, budget.lazyChunks[c.name] ?? budget.lazyChunks.default]),
        ]
        for (const [what, v, limit] of rows) {
          const shown = what.endsWith('files') ? `${v}` : kb(v)
          const lim = limit == null ? '' : what.endsWith('files') ? `${limit}` : kb(limit)
          console.log(`  ${what.padEnd(34)} ${shown.padStart(10)}  ${lim.padStart(10)}`)
        }
      }
      const fails = checkBudget(m, budget)
      if (fails.length) {
        throw new Error(
          `Size budget exceeded:\n  ${fails.join('\n  ')}\n` +
            'Find the cause first (BUDGET_REPORT=1 npx vite build lists every measure next to its budget). ' +
            'Raise a budget only on purpose: edit frontend/budget.json and the measure in docs/qualite-de-service.md ' +
            '("Quand un budget échoue") in the same pull request, saying why.',
        )
      }
      console.log(
        `size budget ok: first load ${kb(m.initial.totalBytes)} (main chunk ${kb(m.initial.entryJsGzip)} gzip), ` +
          `${Object.keys(m.screens).length} screens, fonts ${kb(m.fonts.totalBytes)}`,
      )
    },
  }
}
