import { describe, expect, it } from 'vitest'
import {
  BOX,
  familyCount,
  kanjiIn,
  matchStroke,
  PALM_MS,
  pathLength,
  pointerDown,
  pathPoints,
  resample,
  toBox,
  traceReducer,
  TRACE_START,
  uniqueKun,
} from './kanji.js'

const line = (x1, y1, x2, y2, n = 10) =>
  Array.from({ length: n }, (_, i) => [x1 + ((x2 - x1) * i) / (n - 1), y1 + ((y2 - y1) * i) / (n - 1)])

describe('kanjiIn', () => {
  it('lists each kanji once, in order, without kana or 々', () => {
    expect(kanjiIn('時々、時間を待つ')).toEqual(['時', '間', '待'])
    expect(kanjiIn('ありがとう')).toEqual([])
    expect(kanjiIn(null)).toEqual([])
  })
})

describe('pathPoints', () => {
  it('follows lines and curves, relative or absolute', () => {
    expect(pathPoints('M10,10L10,50')).toEqual([
      [10, 10],
      [10, 50],
    ])
    const curve = pathPoints('M10,10c10,0,20,0,30,0')
    expect(curve[0]).toEqual([10, 10])
    expect(curve.at(-1)[0]).toBeCloseTo(40)
    expect(curve.at(-1)[1]).toBeCloseTo(10)
  })

  it('mirrors the control point for S and reads numbers glued by minus signs', () => {
    const pts = pathPoints('M0,0C0,10,10,10,10,0s10-10,10,0')
    expect(pts.at(-1)[0]).toBeCloseTo(20)
    expect(Math.min(...pts.map((p) => p[1]))).toBeLessThan(-1)
  })

  it('reads a real KanjiVG stroke', () => {
    const pts = pathPoints('M31.22,16.39c10.71-0.84,29.61-2.39,39.04-3.2c3.82-0.33,5.91,0.56,5.05,4.72')
    expect(pts[0]).toEqual([31.22, 16.39])
    expect(pts.at(-1)[0]).toBeCloseTo(75.31)
    expect(pts.at(-1)[1]).toBeCloseTo(17.91)
  })
})

describe('resample', () => {
  it('spaces n points evenly along the line', () => {
    const pts = resample(
      [
        [0, 0],
        [10, 0],
        [10, 10],
      ],
      5,
    )
    expect(pts).toHaveLength(5)
    expect(pts[0]).toEqual([0, 0])
    expect(pts[2][0]).toBeCloseTo(10)
    expect(pts[2][1]).toBeCloseTo(0)
    expect(pts[4]).toEqual([10, 10])
  })

  it('repeats a single point', () => {
    expect(resample([[3, 4]], 3)).toEqual([
      [3, 4],
      [3, 4],
      [3, 4],
    ])
  })
})

describe('matchStroke', () => {
  const expected = line(20, 50, 90, 50)

  it('accepts a wobbly stroke drawn the right way', () => {
    const drawn = line(24, 54, 86, 47).map(([x, y], i) => [x, y + (i % 2 ? 3 : -3)])
    expect(matchStroke(drawn, expected)).toEqual({ ok: true, reason: null })
  })

  it('names a stroke drawn backwards', () => {
    expect(matchStroke(line(90, 50, 20, 50), expected)).toEqual({ ok: false, reason: 'direction' })
  })

  it('names a stroke drawn in the wrong place', () => {
    expect(matchStroke(line(20, 95, 90, 95), expected).reason).toBe('place')
  })

  it('names a stroke of the wrong shape', () => {
    const hook = [...line(20, 50, 55, 15, 5), ...line(55, 15, 90, 50, 5)]
    expect(matchStroke(hook, expected).reason).toBe('shape')
  })

  it('names a tap or a tiny stroke for a long one', () => {
    expect(matchStroke([[20, 50]], expected).reason).toBe('short')
    expect(matchStroke(line(20, 50, 23, 50), expected).reason).toBe('short')
  })

  it('accepts a short dot for a dot stroke', () => {
    const dot = line(50, 20, 56, 26, 4)
    expect(matchStroke(line(51, 21, 57, 27, 4), dot).ok).toBe(true)
  })
})

describe('toBox', () => {
  it('turns a pointer position into the 109 box', () => {
    const rect = { left: 10, top: 20, width: 218, height: 218 }
    expect(toBox(10 + 109, 20 + 218, rect)).toEqual([BOX / 2, BOX])
  })
})

describe('traceReducer', () => {
  const start = { ...TRACE_START, total: 3 }

  it('moves on after a good stroke and ends after the last', () => {
    let s = traceReducer(start, { type: 'stroke', ok: true })
    expect(s).toMatchObject({ index: 1, misses: 0, feedback: 'good' })
    s = traceReducer({ ...s, index: 2 }, { type: 'stroke', ok: true })
    expect(s.done).toBe(true)
  })

  it('shows a hint after two misses, and counts the hints', () => {
    let s = traceReducer(start, { type: 'stroke', ok: false, reason: 'direction' })
    expect(s).toMatchObject({ index: 0, misses: 1, hint: false, feedback: 'direction' })
    s = traceReducer(s, { type: 'stroke', ok: false, reason: 'shape' })
    expect(s).toMatchObject({ misses: 2, hint: true, hints: 1 })
    s = traceReducer(s, { type: 'stroke', ok: true })
    expect(s).toMatchObject({ index: 1, misses: 0, hint: false, hints: 1 })
  })

  it('starts again from scratch', () => {
    const s = traceReducer({ ...start, index: 2, hints: 2 }, { type: 'reset', total: 3 })
    expect(s).toEqual({ ...TRACE_START, total: 3 })
  })
})

describe('pointerDown (palm rejection)', () => {
  const idle = { drawing: null, penAt: -Infinity }
  it('starts a stroke with a finger, a pen or the main mouse button', () => {
    expect(pointerDown(idle, { pointerType: 'touch' }, 0)).toBe('start')
    expect(pointerDown(idle, { pointerType: 'pen', button: 0 }, 0)).toBe('start')
    expect(pointerDown(idle, { pointerType: 'mouse', button: 0 }, 0)).toBe('start')
    expect(pointerDown(idle, { pointerType: 'mouse', button: 2 }, 0)).toBe('ignore')
  })
  it('ignores a palm while the pen is down or was just there', () => {
    const pen = { drawing: { id: 1, type: 'pen' }, penAt: 100 }
    expect(pointerDown(pen, { pointerType: 'touch' }, 150)).toBe('ignore')
    const lifted = { drawing: null, penAt: 100 }
    expect(pointerDown(lifted, { pointerType: 'touch' }, 100 + PALM_MS - 1)).toBe('ignore')
    expect(pointerDown(lifted, { pointerType: 'touch' }, 100 + PALM_MS + 1)).toBe('start')
  })
  it('lets the pen take over from a palm that landed first, never a second finger', () => {
    const palm = { drawing: { id: 1, type: 'touch' }, penAt: -Infinity }
    expect(pointerDown(palm, { pointerType: 'pen', button: 0 }, 0)).toBe('replace')
    expect(pointerDown(palm, { pointerType: 'touch' }, 0)).toBe('ignore')
  })
})

describe('uniqueKun', () => {
  it('drops repeats and suffix forms that only add a dakuten', () => {
    expect(uniqueKun(['は.れる', 'は.れ', 'は.れ-', '-ば.れ', 'は.らす'])).toEqual(['は.れる', 'は.れ-', 'は.らす'])
    expect(uniqueKun(['とき', '-どき'])).toEqual(['とき'])
    expect(uniqueKun(['-ばこ'])).toEqual(['-ばこ'])
  })
})

describe('familyCount', () => {
  it('gives the same, near and other counts', () => {
    expect(familyCount({ same: 6, near: 4, total: 10 })).toEqual({ same: 6, near: 4, other: 0, total: 10 })
  })
})

describe('matchStroke on the real strokes', async () => {
  const { default: data } = await import('../../../backend/content/kanji/kanji.json')
  const sample = Object.entries(data.kanji).slice(0, 120)

  it('accepts every stroke traced exactly, and refuses it backwards when it is long enough', () => {
    for (const [ch, k] of sample) {
      for (const d of k.strokes) {
        const pts = pathPoints(d)
        expect(matchStroke(pts, pts).ok, ch).toBe(true)
        if (pathLength(pts) > 30) expect(matchStroke([...pts].reverse(), pts).ok, ch).toBe(false)
      }
    }
  })

  it('rarely takes a different stroke of the same kanji for the expected one', () => {
    let pairs = 0
    let taken = 0
    for (const [, k] of sample) {
      const strokes = k.strokes.map(pathPoints)
      for (let i = 0; i + 1 < strokes.length; i += 1) {
        pairs += 1
        if (matchStroke(strokes[i + 1], strokes[i]).ok) taken += 1
      }
    }
    expect(taken / pairs).toBeLessThan(0.08)
  })
})
