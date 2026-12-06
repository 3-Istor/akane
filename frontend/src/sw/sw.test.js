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
      chunk('assets/scene-jour-k.js', ['/home/x/frontend/src/art/scene-jour.svg?raw']),
      chunk('assets/scene-ete-jour-l.js', ['/home/x/frontend/src/art/scene-ete-jour.svg?raw']),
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

  it('precaches the app shell, never the world, the patterns or the SVG of the flattened shrine scenes', () => {
    expect(lists.precache).toEqual(
      [
        '/assets/index-a.js',
        '/assets/Me-b.js',
        '/assets/quartiers-bg-l.js', // offline before the atlas was kept: the SVG rather than an empty frame
        '/assets/quartiers-bg-m.js',
        '/assets/scene-cuisine-g.js',
        '/assets/scene-jour-k.js', // OFFLINE_SCENE: the shrine offline when no atlas was ever kept
        '/assets/scene-village-k.js', // as the quarters map's backdrop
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

// The worker itself, run on fakes: versions.json comes from the network first (lib/audio.js reads it once a visit).
describe('versions.json in the worker', () => {
  const ORIGIN = 'https://akane.test'
  const reply = (body, type = 'application/json') => ({
    status: 200,
    ok: true,
    type: 'basic',
    redirected: false,
    headers: { get: (k) => (k === 'content-type' ? type : null) },
    body,
    clone() {
      return this
    },
  })
  function start(network) {
    const listeners = {}
    const store = new Map()
    const key = (r) => new URL(typeof r === 'string' ? r : r.url, ORIGIN).pathname
    const cache = { match: async (r) => store.get(key(r)), put: async (r, res) => void store.set(key(r), res), keys: async () => [] }
    const caches = { open: async () => cache, match: async (r) => store.get(key(r)), keys: async () => [] }
    const self = { addEventListener: (type, fn) => (listeners[type] = fn), location: { origin: ORIGIN }, registration: {}, clients: {} }
    const rules = readFileSync(new URL('./rules.js', import.meta.url), 'utf8').replace('FRESH_WAIT_MS = 4000', 'FRESH_WAIT_MS = 20')
    const worker = readFileSync(new URL('./worker.js', import.meta.url), 'utf8')
    const source = workerSource({ build: 'b', entry: '/assets/i.js', precache: [], all: [] }, rules, worker)
    new Function('self', 'caches', 'fetch', source)(self, caches, network) // eslint-disable-line no-new-func
    const get = async (path) => {
      let answer
      const waits = []
      listeners.fetch({ request: { url: ORIGIN + path, method: 'GET', mode: 'cors' }, respondWith: (p) => (answer = p), waitUntil: (p) => waits.push(p) })
      const res = await answer
      await Promise.all(waits)
      return res
    }
    return { get, store }
  }

  it('serves the network copy and keeps it, so a regenerated file is heard in this visit', async () => {
    const calls = []
    const { get, store } = start(async (req, init) => {
      calls.push(init)
      return reply('new')
    })
    store.set('/audio/versions.json', reply('old'))
    expect((await get('/audio/versions.json')).body).toBe('new')
    expect(calls[0]).toEqual({ cache: 'no-cache' })
    expect(store.get('/audio/versions.json').body).toBe('new')
  })

  it('gives the kept copy offline, when the network is too slow, or when a login page answers', async () => {
    const offline = start(async () => {
      throw new TypeError('offline')
    })
    offline.store.set('/audio/versions.json', reply('old'))
    expect((await offline.get('/audio/versions.json')).body).toBe('old')

    const slow = start(() => new Promise((resolve) => setTimeout(() => resolve(reply('new')), 200)))
    slow.store.set('/audio/versions.json', reply('old'))
    expect((await slow.get('/audio/versions.json')).body).toBe('old')
    expect(slow.store.get('/audio/versions.json').body).toBe('new') // kept for next time

    const login = start(async () => reply('<form>', 'text/html'))
    login.store.set('/audio/versions.json', reply('old'))
    expect((await login.get('/audio/versions.json')).body).toBe('old')
    expect(login.store.get('/audio/versions.json').body).toBe('old')
  })

  it('keeps the other audio indexes stale while revalidated', async () => {
    const { get, store } = start(async () => reply('new'))
    store.set('/audio/words.json', reply('old'))
    expect((await get('/audio/words.json')).body).toBe('old')
  })
})
