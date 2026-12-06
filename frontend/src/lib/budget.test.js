import { describe, expect, it } from 'vitest'
import { checkBudget, measureBundle } from '../../vite.budget.js'
import budgetFile from '../../budget.json'

// A tiny build: the entry imports a shared chunk; Home's screen Bilan and the world (with its engine) are lazy.
const chunk = (fileName, name, code, extra = {}) => ({ type: 'chunk', fileName, name, code, imports: [], dynamicImports: [], moduleIds: [], ...extra })
const bundle = {
  'assets/index.js': chunk('assets/index.js', 'index', 'x'.repeat(5000), {
    isEntry: true,
    imports: ['assets/shared.js'],
    moduleIds: ['/app/src/main.jsx'],
    viteMetadata: { importedCss: new Set(['assets/index.css']) },
  }),
  'assets/shared.js': chunk('assets/shared.js', 'shared', 'shared', { moduleIds: ['/app/src/lib/a.js'] }),
  'assets/Bilan.js': chunk('assets/Bilan.js', 'Bilan', 'bilan code', {
    isDynamicEntry: true,
    facadeModuleId: '/app/src/screens/Bilan.jsx',
    imports: ['assets/shared.js', 'assets/chart.js'],
  }),
  'assets/chart.js': chunk('assets/chart.js', 'chart', 'chart code'),
  'assets/Monde.js': chunk('assets/Monde.js', 'Monde', 'world', {
    isDynamicEntry: true,
    facadeModuleId: '/app/src/screens/Monde.jsx',
    moduleIds: ['/app/src/screens/Monde.jsx'],
  }),
  'assets/engine.js': chunk('assets/engine.js', 'engine', 'y'.repeat(3000), { moduleIds: ['/app/node_modules/pixi.js/lib/index.mjs'] }),
  'assets/index.css': { type: 'asset', fileName: 'assets/index.css', source: 'body{}' },
  'assets/font-latin.woff2': { type: 'asset', fileName: 'assets/font-latin.woff2', source: new Uint8Array(1200) },
  'assets/font-kana.woff2': { type: 'asset', fileName: 'assets/font-kana.woff2', source: new Uint8Array(800) },
  'assets/scene-nuit@3x-a1.webp': { type: 'asset', fileName: 'assets/scene-nuit@3x-a1.webp', source: new Uint8Array(900) },
  'assets/quartiers-bg@2x-b2.webp': { type: 'asset', fileName: 'assets/quartiers-bg@2x-b2.webp', source: new Uint8Array(300) },
}
const html = '<link rel="preload" href="/assets/font-latin.woff2" as="font"><script src="/assets/index.js"></script>'
const groups = { monde: ['/src/screens/Monde.jsx', '/node_modules/pixi.js/'] }

describe('size budget', () => {
  const m = measureBundle(bundle, html, groups)

  it('counts the first load: the entry, its static imports, their CSS, the page and the preloaded fonts', () => {
    expect(m.initial.files).toBe(5)
    expect(m.initial.preloadedFontBytes).toBe(1200)
    expect(m.initial.totalBytes).toBe(m.initial.jsGzip + m.initial.cssGzip + m.initial.htmlGzip + 1200)
    expect(m.initial.entryJsGzip).toBeLessThan(5000) // gzip
  })

  it('counts a screen with the chunks it needs that the first load does not bring', () => {
    expect(Object.keys(m.screens).sort()).toEqual(['Bilan', 'Monde'])
    expect(m.screens.Bilan.files).toBe(2) // Bilan and chart, not shared
  })

  it('sums a group over every lazy chunk holding one of its modules', () => {
    expect(m.groups.monde.files).toBe(2)
    expect(m.groups.monde.fileNames.sort()).toEqual(['assets/Monde.js', 'assets/engine.js'])
    expect(m.fonts).toEqual({ totalBytes: 2000, largestFileBytes: 1200, files: 2 })
  })

  it('counts the atlases of the flat pictures and checks the largest', () => {
    expect(m.flatAtlases).toEqual({ totalBytes: 1200, largestFileBytes: 900, files: 2 })
    const budget = { initial: {}, screens: { default: 1e6 }, lazyChunks: { default: 1e6 }, fonts: {}, flatAtlases: { largestFileBytes: 800 } }
    expect(checkBudget(m, budget)).toEqual(['flat atlases largestFileBytes: 0.9 KB > budget 0.8 KB'])
  })

  it('names what is over budget and what slipped into the first load', () => {
    const budget = {
      initial: { totalBytes: 10 },
      screens: { default: 1, Monde: 100000 },
      lazyChunks: { default: 100000, engine: 5 },
      fonts: { totalBytes: 100000 },
      groups: { monde: { gzip: 100000 } },
      neverInFirstLoad: ['/src/main.jsx'],
    }
    const fails = checkBudget(m, budget)
    expect(fails).toHaveLength(4)
    expect(fails[0]).toMatch(/^first load totalBytes/)
    expect(fails.some((f) => f.startsWith('screen Bilan'))).toBe(true)
    expect(fails.some((f) => f.startsWith('lazy chunk engine'))).toBe(true)
    expect(fails.some((f) => f.includes('must stay lazy'))).toBe(true)
  })

  it('has a budget for every kind of measure and keeps the world out of the first load', () => {
    expect(budgetFile.initial.totalBytes).toBeGreaterThan(0)
    expect(budgetFile.screens.default).toBeGreaterThan(0)
    expect(budgetFile.lazyChunks.default).toBeGreaterThan(0)
    expect(budgetFile.flatAtlases.largestFileBytes).toBeGreaterThan(0)
    expect(budgetFile.neverInFirstLoad).toContain('/src/screens/Monde.jsx')
  })
})
