import { readFileSync, readdirSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { animationTiming, clusters, fitFrame, mapBox, originOf, overlaps, pad, parseArtStyle, parseKeyframes, stillCss, unionBox, webAnimation } from './artLayers.js'

const KON = readFileSync(new URL('../art/kon-a.svg', import.meta.url), 'utf8')
const styleOf = (svg) => /<style>([\s\S]*?)<\/style>/.exec(svg)?.[1] ?? ''

describe('the picture’s own CSS', () => {
  it('finds every loop of Kon with its keyframes', () => {
    const { keyframes, rules } = parseArtStyle(styleOf(KON))
    expect([...rules.keys()].sort()).toEqual(['akane-kon-blink', 'akane-kon-breathe', 'akane-kon-ear', 'akane-kon-tail'])
    expect(rules.get('akane-kon-blink')['transform-box']).toBe('fill-box')
    expect(keyframes.map((k) => parseKeyframes(k).name).sort()).toEqual([...rules.keys()].sort())
  })

  it('every animated rule of every drawing names keyframes it carries, so each loop can be played', () => {
    const dir = new URL('../art/', import.meta.url)
    for (const file of readdirSync(dir).filter((f) => f.endsWith('.svg'))) {
      const { keyframes, rules } = parseArtStyle(styleOf(readFileSync(new URL(file, dir), 'utf8')))
      const names = new Map(keyframes.map(parseKeyframes).map((k) => [k.name, k]))
      for (const [cls, decls] of rules) {
        expect(webAnimation(decls, names), `${file} .${cls}`).not.toBeNull()
      }
    }
  })

  it('a still picture keeps its rules but no animation', () => {
    const css = stillCss(styleOf(KON))
    expect(css).not.toMatch(/animation:akane/)
    expect(css).toMatch(/transform-box:fill-box/)
  })
})

describe('CSS animation to Web Animation', () => {
  it('reads keyframes with shared offsets, sorted', () => {
    const k = parseKeyframes('@keyframes b{0%,93%,100%{transform:scaleY(1)}96%{transform:scaleY(.08)}}')
    expect(k.name).toBe('b')
    expect(k.frames.map((f) => f.offset)).toEqual([0, 0.93, 0.96, 1])
    expect(k.frames[2].transform).toBe('scaleY(.08)')
  })

  it('reads the shorthand and the longhands that override it', () => {
    expect(animationTiming({ animation: 'akane-kon-breathe 3.8s ease-in-out infinite' })).toMatchObject({
      name: 'akane-kon-breathe',
      duration: 3800,
      easing: 'ease-in-out',
      iterations: Infinity,
    })
    expect(
      animationTiming({ animation: 'x 2s linear 300ms infinite alternate', 'animation-delay': '-1.5s', 'animation-iteration-count': '1' }),
    ).toMatchObject({ duration: 2000, delay: -1500, iterations: 1, direction: 'alternate', easing: 'linear' })
  })

  it('puts the timing function between each pair of keyframes, as CSS does', () => {
    const names = new Map([['g', parseKeyframes('@keyframes g{0%,100%{opacity:.82}50%{opacity:1}}')]])
    const web = webAnimation({ animation: 'g 3s ease-in-out infinite' }, names)
    expect(web.options).toMatchObject({ duration: 3000, iterations: Infinity, easing: 'linear' })
    expect(web.frames.every((f) => f.easing === 'ease-in-out')).toBe(true)
    expect(webAnimation({ animation: 'missing 3s infinite' }, names)).toBeNull()
  })
})

describe('geometry', () => {
  it('turns around the part’s own box (fill-box) or the picture’s origin (view-box)', () => {
    const box = { x: 10, y: 20, width: 100, height: 50 }
    expect(originOf('50% 100%', box, null)).toEqual([60, 70])
    expect(originOf('8% 92%', box, null)).toEqual([18, 66])
    expect(originOf(undefined, null, { width: 200, height: 100 })).toEqual([0, 0])
    expect(originOf('center', box, null)).toEqual([60, 45])
  })

  it('fits a frame in a box as an SVG does', () => {
    expect(fitFrame(400, 300, 200, 100)).toEqual({ s: 2, x: 0, y: 50 })
    expect(fitFrame(0, 300, 200, 100)).toBeNull()
  })

  it('maps, joins and pads boxes', () => {
    const m = { a: 1, b: 0, c: 0, d: 1, e: 5, f: -5 }
    expect(mapBox(m, { x: 0, y: 0, width: 10, height: 10 })).toEqual({ x: 5, y: -5, width: 10, height: 10 })
    const rot = { a: 0, b: 1, c: -1, d: 0, e: 0, f: 0 } // 90°
    expect(mapBox(rot, { x: 0, y: 0, width: 10, height: 4 })).toEqual({ x: -4, y: 0, width: 4, height: 10 })
    expect(unionBox([{ x: 0, y: 0, width: 1, height: 1 }, { x: 4, y: -2, width: 1, height: 1 }])).toEqual({ x: 0, y: -2, width: 5, height: 3 })
    const frame = { x: 0, y: 0, width: 100, height: 100 }
    expect(pad({ x: 0, y: 0, width: 100, height: 100 }, frame)).toEqual(frame)
    expect(pad({ x: 40, y: 40, width: 10, height: 10 }).x).toBeLessThan(40)
  })
})

describe('clusters and overlaps (the flat scenes)', () => {
  const box = (x, y, width = 10, height = 10) => ({ box: { x, y, width, height } })
  it('groups boxes that touch, directly or through another, in their order', () => {
    const a = box(0, 0)
    const b = box(5, 5)
    const c = box(14, 14)
    const d = box(100, 100)
    expect(clusters([a, d, b, c])).toEqual([[a, b, c], [d]])
  })
  it('puts an item without a box with everything', () => {
    const a = box(0, 0)
    const d = box(100, 100)
    const none = { box: null }
    expect(clusters([a, d, none])).toEqual([[a, d, none]])
  })
  it('sees no overlap between boxes that only share an edge', () => {
    expect(overlaps({ x: 0, y: 0, width: 10, height: 10 }, { x: 10, y: 0, width: 5, height: 5 })).toBe(false)
    expect(overlaps({ x: 0, y: 0, width: 10, height: 10 }, { x: 9, y: 9, width: 5, height: 5 })).toBe(true)
  })
})
