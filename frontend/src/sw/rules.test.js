import { describe, expect, it } from 'vitest'
import { ASSETS_CACHE, ROUTES, expectedType, isShell, keepable, routeOf, shellCache, staleAssets, staleCaches } from './rules.js'

const ORIGIN = 'https://akane-akane.3istor.com'
const req = (path, { method = 'GET', mode = 'cors' } = {}) => ({ url: path.startsWith('http') ? path : ORIGIN + path, method, mode })
const res = (status, type, { kind = 'basic', redirected = false } = {}) => ({
  status,
  type: kind,
  redirected,
  headers: { get: (k) => (k === 'content-type' ? type : null) },
})

describe('routeOf', () => {
  it('never touches the API, other sites or writes', () => {
    expect(routeOf(req('/api/home?x=1'), ORIGIN)).toBe('skip')
    expect(routeOf(req('/api/home', { mode: 'navigate' }), ORIGIN)).toBe('skip')
    expect(routeOf(req('https://sso.example.com/auth'), ORIGIN)).toBe('skip')
    expect(routeOf(req('/assets/index-a.js', { method: 'POST' }), ORIGIN)).toBe('skip')
  })
  it('sends openings to the network, hashed files to the cache, indexes stale while revalidated', () => {
    expect(routeOf(req('/', { mode: 'navigate' }), ORIGIN)).toBe('navigate')
    expect(routeOf(req('/assets/index-a1b2.js'), ORIGIN)).toBe('immutable')
    expect(routeOf(req('/assets/scene-nuit@3x-x.webp'), ORIGIN)).toBe('immutable')
    expect(routeOf(req('/audio/versions.json'), ORIGIN)).toBe('fresh')
    expect(routeOf(req('/audio/versions.json?x=1'), ORIGIN)).toBe('fresh')
    expect(routeOf(req('/audio/words.json?v=2'), ORIGIN)).toBe('index')
    expect(routeOf(req('/audio/words/ame.m4a?v=12'), ORIGIN)).toBe('skip')
    expect(routeOf(req('/icons/icon.svg'), ORIGIN)).toBe('skip')
  })
})

describe('keepable', () => {
  it('keeps a plain 200 of the right type only', () => {
    expect(keepable('/assets/a.js', res(200, 'application/javascript'))).toBe(true)
    expect(keepable('/assets/a.css', res(200, 'text/css; charset=utf-8'))).toBe(true)
    expect(keepable('/assets/a.woff2', res(200, 'font/woff2'))).toBe(true)
    expect(keepable('/audio/versions.json', res(200, 'application/json'))).toBe(true)
  })
  it('never keeps a login page, a redirect, an error or another site', () => {
    expect(keepable('/assets/a.js', res(200, 'text/html'))).toBe(false)
    expect(keepable('/assets/a.js', res(200, 'application/javascript', { redirected: true }))).toBe(false)
    expect(keepable('/assets/a.js', res(0, '', { kind: 'opaqueredirect' }))).toBe(false)
    expect(keepable('/assets/a.js', res(404, 'application/javascript'))).toBe(false)
    expect(keepable('/assets/a.js', res(200, 'application/javascript', { kind: 'opaque' }))).toBe(false)
    expect(keepable('/assets/a.bin', res(200, 'application/octet-stream'))).toBe(false)
    expect(keepable('/audio/words.json', res(200, 'text/html'))).toBe(false)
    expect(keepable('/assets/a.js', null)).toBe(false)
  })
  it('knows the type each name must come with', () => {
    expect(expectedType('/index.html').test('text/html')).toBe(true)
    expect(expectedType('/x.webp').test('image/webp')).toBe(true)
    expect(expectedType('/x.zip')).toBe(null)
  })
})

describe('isShell', () => {
  it('tells the app page from a login page', () => {
    expect(isShell('<html><body><div id="akane-splash"></div><div id="root"></div></body></html>')).toBe(true)
    expect(isShell('<html><body><h1>Sign in</h1><form></form></body></html>')).toBe(false)
    expect(isShell(null)).toBe(false)
  })
})

describe('the caches of a build', () => {
  it('drops the other builds’ shells and the files gone from the build', () => {
    expect(staleCaches([ASSETS_CACHE, shellCache('old'), shellCache('new'), 'other'], 'new')).toEqual([shellCache('old')])
    expect(staleAssets([`${ORIGIN}/assets/a.js`, `${ORIGIN}/assets/b.js`], ['/assets/a.js'])).toEqual([`${ORIGIN}/assets/b.js`])
  })
})

describe('ROUTES (static routing)', () => {
  it('sends the API to the network and only the app’s code to the cache', () => {
    expect(ROUTES[0]).toEqual({ condition: { urlPattern: { pathname: '/api/*' } }, source: 'network' })
    const cached = ROUTES.filter((r) => r.source === 'cache').map((r) => r.condition.urlPattern.pathname)
    expect(cached).toEqual(['/assets/*.js', '/assets/*.css'])
  })
})
