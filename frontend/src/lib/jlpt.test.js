import { readFileSync } from 'node:fs'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import {
  audioParam,
  bandPercent,
  oneAtATime,
  DRILL_SECTIONS,
  listenStep,
  listeningUrl,
  loadListeningIndex,
  resetListeningIndex,
  bandRange,
  cutPercent,
  drillSection,
  pathStatus,
  plusMinusLevels,
  retestDue,
  sessionsFrom,
  statusParts,
  stemParts,
} from './jlpt.js'

const est = (n5, n4, n3, theta = -1, se = 0.4) => ({
  theta,
  se,
  levels: { N5: { status: n5 }, N4: { status: n4 }, N3: { status: n3 } },
})

describe('statusParts', () => {
  it('names the last solid level and the levels in progress', () => {
    expect(statusParts(est('solid', 'in_progress', 'not_yet'))).toEqual([
      { level: 'N5', status: 'solid' },
      { level: 'N4', status: 'in_progress' },
    ])
    expect(statusParts(est('solid', 'solid', 'not_yet'))).toEqual([
      { level: 'N4', status: 'solid' },
      { level: 'N3', status: 'not_yet' },
    ])
    expect(statusParts(est('in_progress', 'not_yet', 'not_yet'))).toEqual([{ level: 'N5', status: 'in_progress' }])
    expect(statusParts(est('not_yet', 'not_yet', 'not_yet'))).toEqual([{ level: 'N5', status: 'not_yet' }])
    expect(statusParts(est('solid', 'solid', 'solid'))).toEqual([{ level: 'N3', status: 'solid' }])
    expect(statusParts(null)).toEqual([])
  })
})

describe('the band', () => {
  it('orders the level cuts and clamps the ends', () => {
    expect(cutPercent('N5')).toBeLessThan(cutPercent('N4'))
    expect(cutPercent('N4')).toBeLessThan(cutPercent('N3'))
    expect(cutPercent('N3')).toBeLessThan(cutPercent('N2'))
    expect(bandPercent(-20)).toBe(0)
    expect(bandPercent(20)).toBe(100)
    expect(bandPercent('x')).toBeNull()
  })

  it('draws a wider range for a less sure estimate', () => {
    const sure = bandRange({ theta: -1, se: 0.3 })
    const unsure = bandRange({ theta: -1, se: 0.8 })
    expect(unsure.to - unsure.from).toBeGreaterThan(sure.to - sure.from)
    expect(sure.from).toBeLessThan(sure.at)
    expect(sure.at).toBeLessThan(sure.to)
    expect(bandRange(null)).toBeNull()
  })

  it('says the uncertainty in half levels, never less than a half', () => {
    expect(plusMinusLevels(0.1)).toBe(0.5)
    expect(plusMinusLevels(0.4)).toBe(0.5)
    expect(plusMinusLevels(0.8)).toBe(1)
    expect(plusMinusLevels(1.5)).toBe(2)
  })

  it("draws the server's posterior range when the estimate has it", () => {
    // An asymmetric range (few answers): the band follows lo and hi, not theta +- 1.645 se.
    const est = { theta: -1, se: 0.5, lo: -1.4, hi: 0.6 }
    const r = bandRange(est)
    expect(r.from).toBe(bandPercent(-1.4))
    expect(r.to).toBe(bandPercent(0.6))
    expect(plusMinusLevels(est)).toBe(0.5) // (0.6 + 1.4) / 2 / 1.35 = 0.74 -> ½
    expect(plusMinusLevels({ theta: 0, se: 0.8 })).toBe(plusMinusLevels(0.8))
  })
})

describe('pathStatus', () => {
  it('leaves N2 unmeasured', () => {
    expect(pathStatus(est('solid', 'in_progress', 'not_yet')).map((s) => s.status)).toEqual([
      'solid',
      'in_progress',
      'not_yet',
      'unmeasured',
    ])
  })
})

describe('stemParts', () => {
  it('underlines the target', () => {
    expect(stemParts('まいあさ 新聞を よみます。', '新聞')).toEqual([
      { text: 'まいあさ ', kind: 'text' },
      { text: '新聞', kind: 'target' },
      { text: 'を よみます。', kind: 'text' },
    ])
  })

  it('cuts gaps, blanks and the star', () => {
    expect(stemParts('パン（　）たべます。').map((p) => p.kind)).toEqual(['text', 'gap', 'text'])
    expect(stemParts('きのう ＿＿ ＿★＿ かいました。').map((p) => p.kind)).toEqual(['text', 'blank', 'text', 'star', 'text'])
    expect(stemParts(null)).toEqual([])
  })
})

describe('dates', () => {
  it('suggests a retest only once the date has come', () => {
    const now = new Date('2026-12-02T10:00:00Z')
    expect(retestDue(null, now)).toBe(true)
    expect(retestDue('2026-12-16T10:00:00Z', now)).toBe(false)
    expect(retestDue('2026-12-01T10:00:00Z', now)).toBe(true)
  })

  it('marks a past session', () => {
    const [dec, jul] = sessionsFrom(new Date('2026-12-08T10:00:00Z'))
    expect(dec.past).toBe(true)
    expect(jul.past).toBe(false)
    const before = sessionsFrom(new Date('2026-12-02T10:00:00Z'))
    expect(before[0].past).toBe(false)
    expect(before.map((s) => s.next)).toEqual([false, true]) // December: registration already closed
  })

  it('trains the weakest section, else vocabulary', () => {
    expect(drillSection({ weakest: 'grammar' })).toBe('grammar')
    expect(drillSection({ weakest: null })).toBe('vocab')
    expect(drillSection(null)).toBe('vocab')
  })
})

describe('small formats', () => {
  it('writes halves', async () => {
    const { formatHalves, parisDay } = await import('./jlpt.js')
    expect(formatHalves(0.5)).toBe('½')
    expect(formatHalves(1)).toBe('1')
    expect(formatHalves(1.5)).toBe('1½')
    expect(parisDay('2026-12-02T23:30:00Z')).toBe('2026-12-03')
    expect(parisDay('nope')).toBeNull()
  })
})

describe('listening drills', () => {
  beforeEach(() => resetListeningIndex())
  const json = (body, type = 'application/json') => ({ ok: true, headers: { get: () => type }, json: async () => body })

  it('drills listening, never tests it', () => {
    expect(DRILL_SECTIONS).toEqual(['vocab', 'grammar', 'reading', 'listening'])
    expect(listeningUrl('n5-li-01')).toBe('/audio/jlpt/n5-li-01.m4a')
    expect(audioParam(['a', 'b'])).toBe('a,b')
  })

  it('offers only the ids of the index, and nothing when it is missing', async () => {
    const ids = await loadListeningIndex(async () => json(['n5-li-01', 'bad id', 3, 'n4-li-02']))
    expect(ids).toEqual(['n5-li-01', 'n4-li-02'])
    resetListeningIndex()
    expect(await loadListeningIndex(async () => json('<html>', 'text/html'))).toEqual([])
    // A failure is not kept: the next call asks again.
    expect(await loadListeningIndex(async () => ({ ok: false }))).toEqual([])
    expect(await loadListeningIndex(async () => json(['n5-li-02']))).toEqual(['n5-li-02'])
  })

  it('shows the choices once heard to the end, or when the sound will not play', () => {
    let s = listenStep(null)
    expect(s).toEqual({ heard: false, playing: false, failed: false })
    s = listenStep(s, 'play')
    expect(s.playing && !s.heard).toBe(true)
    expect(listenStep(s, 'stop').heard).toBe(false) // stopped before the end: not heard yet
    s = listenStep(s, 'end')
    expect(s).toEqual({ heard: true, playing: false, failed: false })
    s = listenStep(listenStep(s, 'play'), 'stop')
    expect(s.heard).toBe(true) // a replay never hides them again
    const failed = listenStep(listenStep(null, 'play'), 'error')
    expect(failed.heard && failed.failed).toBe(true)
  })

  it('the shipped index names existing audio files only', () => {
    const index = JSON.parse(readFileSync(new URL('../../public/audio/jlpt/index.json', import.meta.url), 'utf8'))
    expect(index.length).toBeGreaterThan(0)
    for (const id of index) {
      expect(() => readFileSync(new URL(`../../public/audio/jlpt/${id}.m4a`, import.meta.url))).not.toThrow()
    }
  })
})

describe('oneAtATime', () => {
  // A double tap on "Valider": both taps land before React disables the button.
  it('sends one answer for a double tap, and the next one once it is back', async () => {
    const gate = oneAtATime()
    let release
    const send = vi.fn(() => new Promise((resolve) => (release = resolve)))
    const first = gate.run(send)
    expect(gate.run(send)).toBeNull()
    expect(gate.busy).toBe(true)
    await Promise.resolve()
    expect(send).toHaveBeenCalledTimes(1)
    release()
    await first
    expect(gate.busy).toBe(false)
    await gate.run(async () => {})
    expect(gate.busy).toBe(false)
  })

  it('opens again after a failure', async () => {
    const gate = oneAtATime()
    await expect(gate.run(async () => Promise.reject(new Error('offline')))).rejects.toThrow('offline')
    expect(gate.busy).toBe(false)
  })
})
