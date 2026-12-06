import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { swLists, workerSource } from '../../vite.sw.js'
import { quietRoute } from '../lib/sw.js'

const chunk = (fileName, ids, extra = {}) => ({ type: 'chunk', fileName, name: fileName.replace(/^assets\/|-.*$/g, ''), moduleIds: ids, code: 'x'.repeat(100), ...extra })
const asset = (fileName) => ({ type: 'asset', fileName, source: 'y'.repeat(50) })

describe('swLists (vite.sw.js)', () => {
  const bundle = Object.fromEntries(
    [
      chunk('assets/index-a.js', ['/src/main.jsx'], { isEntry: true, viteMetadata: { importedCss: new Set(['assets/index-a.css']) } }),
      chunk('assets/Me-b.js', ['/src/screens/Me.jsx'], { viteMetadata: { importedCss: new Set(['assets/Me-b.css']) } }),
      chunk('assets/Monde-c.js', ['/src/screens/Monde.jsx'], { viteMetadata: { importedCss: new Set(['assets/Monde-c.css']) } }),
      chunk('assets/engine-d.js', ['/node_modules/pixi.js/lib/x.js']),
      chunk('assets/patterns-e.js', ['/src/vendor/kanjicanvas/patterns.json']),
      chunk('assets/scene-nuit-f.js', ['/home/x/frontend/src/art/scene-nuit.svg?raw']),
      chunk('assets/scene-cuisine-g.js', ['/home/x/frontend/src/art/scene-cuisine.svg?raw']),
      chunk('assets/scene-village-k.js', ['/home/x/frontend/src/art/scene-village.svg?raw']),
      chunk('assets/quartiers-bg-l.js', ['/home/x/frontend/src/art/quartiers-bg.svg?raw']),
      chunk('assets/quartiers-bg-m.js', ['/home/x/frontend/src/art/flat/quartiers-bg.json']),
      asset('assets/index-a.css'),
      asset('assets/Me-b.css'),
      asset('assets/Monde-c.css'),
      asset('assets/zen-kana-h.woff2'),
      asset('assets/shippori-latin-i.woff2'),
      asset('assets/scene-nuit@3x-j.webp'),
      asset('index.html'),
    ].map((f) => [f.fileName, f]),
  )
  const html = '<link rel="preload" href="/assets/shippori-latin-i.woff2" as="font">'
  const lists = swLists(bundle, html, ['/src/monde/', '/src/screens/Monde.jsx', '/node_modules/pixi.js/'])

  it('precaches the app shell, never the world, the patterns or the SVG of the flattened pictures', () => {
    expect(lists.precache).toEqual(
      [
        '/assets/index-a.js',
        '/assets/Me-b.js',
        '/assets/quartiers-bg-m.js',
        '/assets/scene-cuisine-g.js',
        '/assets/index-a.css',
        '/assets/Me-b.css',
        '/assets/shippori-latin-i.woff2',
      ].sort(),
    )
    expect(lists.entry).toBe('/assets/index-a.js')
  })

  it('lets the cache keep every file of the build', () => {
    expect(lists.all).toContain('/assets/zen-kana-h.woff2')
    expect(lists.all).toContain('/assets/Monde-c.js')
    expect(lists.all).not.toContain('/index.html')
  })

  it('writes a worker the browser can parse, with the rules inlined', () => {
    const rules = readFileSync(new URL('./rules.js', import.meta.url), 'utf8')
    const worker = readFileSync(new URL('./worker.js', import.meta.url), 'utf8')
    const source = workerSource({ ...lists, build: 'abc' }, rules, worker)
    expect(source).not.toMatch(/^export /m)
    expect(source).toContain('const BUILD = "abc"')
    expect(() => new Function(source)).not.toThrow() // eslint-disable-line no-new-func
  })
})

describe('quietRoute (lib/sw.js)', () => {
  it('reloads into a new version only on a tab’s own screen', () => {
    expect(quietRoute('home')).toBe(true)
    expect(quietRoute('me')).toBe(true)
    expect(quietRoute('session')).toBe(false)
    expect(quietRoute('story')).toBe(false)
    expect(quietRoute('writingDictation')).toBe(false)
    expect(quietRoute('bilan')).toBe(false)
  })
})
