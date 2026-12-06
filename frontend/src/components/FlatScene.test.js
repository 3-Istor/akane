import { createHash } from 'node:crypto'
import { existsSync, readdirSync, readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { cachedScene, endless, FLAT_FRAMES, nearbyScenes, OFFLINE_SCENE, pickDensity } from './FlatScene.jsx'

const ART = join(dirname(fileURLToPath(import.meta.url)), '../art')
const FLAT = join(ART, 'flat')
const SHRINE = readFileSync(join(dirname(fileURLToPath(import.meta.url)), 'Shrine.jsx'), 'utf8')
const CROP = /const CROP = '([^']+)'/.exec(SHRINE)[1].split(' ').map(Number)
const scenes = readdirSync(ART)
  .filter((f) => /^scene-.*\.svg$/.test(f) && !['scene-cuisine.svg', 'scene-village.svg'].includes(f))
  .map((f) => f.replace(/\.svg$/, ''))

function pieces(layers, out = []) {
  for (const l of layers) {
    if (l.still) out.push(l.still)
    else pieces(l.move.layers, out)
  }
  return out
}

// Pixel size of a WebP (VP8, VP8L or VP8X header).
function webpSize(buf) {
  const kind = buf.toString('ascii', 12, 16)
  if (kind === 'VP8X') return [1 + buf.readUIntLE(24, 3), 1 + buf.readUIntLE(27, 3)]
  if (kind === 'VP8L') {
    const b = buf.readUInt32LE(21)
    return [1 + (b & 0x3fff), 1 + ((b >> 14) & 0x3fff)]
  }
  return [buf.readUInt16LE(26) & 0x3fff, buf.readUInt16LE(28) & 0x3fff]
}

describe('the flat shrine scenes (tools/art/flatten.py)', () => {
  it('has one per shrine scene, made from the SVG as it is now', () => {
    expect(scenes).toHaveLength(16)
    for (const name of scenes) {
      const file = join(FLAT, `${name}.json`)
      expect(existsSync(file), `${name}: run cd tools/art && python3 flatten.py ${name}`).toBe(true)
      const model = JSON.parse(readFileSync(file, 'utf8'))
      const svg = readFileSync(join(ART, `${name}.svg`))
      expect(model.source, `${name}.svg changed: run cd tools/art && python3 flatten.py ${name}`).toBe(
        createHash('sha256').update(svg).digest('hex'),
      )
      expect([model.frame.x, model.frame.y, model.frame.width, model.frame.height]).toEqual(CROP)
    }
  })

  it('places every piece inside its atlas, at both densities', () => {
    for (const name of scenes) {
      const model = JSON.parse(readFileSync(join(FLAT, `${name}.json`), 'utf8'))
      for (const density of ['2x', '3x']) {
        const size = webpSize(readFileSync(join(FLAT, `${name}@${density}.webp`)))
        expect(size).toEqual(model.atlases[density])
        for (const p of pieces(model.layers)) {
          const [x, y, w, h] = p.at[density]
          expect(x + w).toBeLessThanOrEqual(size[0])
          expect(y + h).toBeLessThanOrEqual(size[1])
          expect(w).toBeGreaterThan(0)
        }
      }
      // The first layer is the flat background: the whole frame.
      expect(model.layers[0].still.box).toEqual(model.frame)
    }
  })
})

describe('the other flat pictures: the village square and the quarters map', () => {
  const sha = (name) => createHash('sha256').update(readFileSync(join(ART, `${name}.svg`))).digest('hex')

  it('are made from the SVG as it is now, with the frame and densities the page expects', () => {
    for (const [name, frame] of Object.entries(FLAT_FRAMES)) {
      const model = JSON.parse(readFileSync(join(FLAT, `${name}.json`), 'utf8'))
      expect(model.source, `${name}.svg changed: run cd tools/art && python3 flatten.py ${name}`).toBe(sha(name))
      expect(model.frame.width).toBe(frame.width)
      expect(model.scales).toEqual(frame.scales)
      const viewBox = /viewBox="([^"]+)"/.exec(readFileSync(join(ART, `${name}.svg`), 'utf8'))[1].split(' ').map(Number)
      expect([model.frame.x, model.frame.y, model.frame.width, model.frame.height]).toEqual(viewBox)
      for (const density of ['2x', '3x']) {
        const size = webpSize(readFileSync(join(FLAT, `${name}@${density}.webp`)))
        expect(size).toEqual(model.atlases[density])
        if (model.still) expect(size).toEqual([Math.round(frame.width * frame.scales[density]), Math.round(model.frame.height * frame.scales[density])])
      }
    }
  })

  it('splits the square into a flat background and its moving parts; the map backdrop is one still picture', () => {
    const village = JSON.parse(readFileSync(join(FLAT, 'scene-village.json'), 'utf8'))
    expect(village.layers[0].still.box).toEqual(village.frame)
    expect(village.layers.some((l) => l.move)).toBe(true)
    for (const density of ['2x', '3x']) {
      const size = village.atlases[density]
      for (const p of pieces(village.layers)) {
        const [x, y, w, h] = p.at[density]
        expect(x + w).toBeLessThanOrEqual(size[0])
        expect(y + h).toBeLessThanOrEqual(size[1])
      }
    }
    const map = JSON.parse(readFileSync(join(FLAT, 'quartiers-bg.json'), 'utf8'))
    expect(map.still).toBe(true)
    expect(map.layers).toBeUndefined()
  })
})

describe('endless and pickDensity', () => {
  it('reads back the endless moves JSON cannot hold', () => {
    const layers = [{ move: { web: { options: { iterations: 'Infinity' } }, layers: [{ move: { web: { options: { iterations: 1 } }, layers: [] } }] } }]
    endless(layers)
    expect(layers[0].move.web.options.iterations).toBe(Infinity)
    expect(layers[0].move.layers[0].move.web.options.iterations).toBe(1)
  })

  it('takes the 3x atlas above 0.8 device pixels per unit', () => {
    expect(pickDensity(340, 3, 960)).toBe('3x')
    expect(pickDensity(340, 2, 960)).toBe('2x')
    expect(pickDensity(430, 2, 960)).toBe('3x')
  })

  it('takes the 3x atlas of another picture above 1.1 times its 2x density', () => {
    const { width, scales } = FLAT_FRAMES['scene-village']
    expect(pickDensity(340, 2, width, scales)).toBe('2x')
    expect(pickDensity(340, 3, width, scales)).toBe('3x')
    expect(pickDensity(340, 2.75, width, scales)).toBe('3x')
  })
})

// Offline, the hour's atlas may never have been kept: the nearest kept scene is drawn, else OFFLINE_SCENE's SVG.
describe('the shrine offline', () => {
  const urls = Object.fromEntries(
    scenes.flatMap((name) => ['2x', '3x'].map((d) => [`../art/flat/${name}@${d}.webp`, `/assets/${name}@${d}-h.webp`])),
  )

  it('orders the other scenes by time of day first, then by season', () => {
    const near = nearbyScenes('scene-hiver-nuit')
    expect(near).toHaveLength(15)
    expect(near).not.toContain('scene-hiver-nuit')
    expect(near.slice(0, 3)).toEqual(['scene-nuit', 'scene-printemps-nuit', 'scene-ete-nuit'])
    expect(near.slice(3, 6)).toEqual(['scene-hiver-soir', 'scene-soir', 'scene-printemps-soir'])
    expect(near.at(-1)).toBe('scene-ete-jour')
    expect(nearbyScenes('scene-jour')[0]).toBe('scene-ete-jour')
    expect(nearbyScenes('scene-cuisine')).toEqual([])
    for (const name of near) expect(scenes).toContain(name)
  })

  it('draws the nearest scene whose atlas the service worker kept, at either density', async () => {
    const kept = new Set(['/assets/scene-hiver-jour@2x-h.webp', '/assets/scene-nuit@3x-h.webp'])
    const has = async (url) => kept.has(url)
    expect(await cachedScene('scene-hiver-nuit', urls, '2x', has)).toEqual({ name: 'scene-nuit', density: '3x' })
    expect(await cachedScene('scene-hiver-soir', urls, '2x', has)).toEqual({ name: 'scene-hiver-jour', density: '2x' })
    expect(await cachedScene('scene-hiver-matin', urls, '2x', async () => false)).toBeNull()
    // This very scene kept at the other density (the screen turned since): drawn before any other scene.
    expect(await cachedScene('scene-nuit', urls, '2x', has)).toEqual({ name: 'scene-nuit', density: '3x' })
  })

  it('falls back to a shrine scene the service worker precaches', async () => {
    expect(scenes).toContain(OFFLINE_SCENE)
    const { OFFLINE_SCENE: precached } = await import('../../vite.sw.js')
    expect(precached).toBe(OFFLINE_SCENE)
  })
})
