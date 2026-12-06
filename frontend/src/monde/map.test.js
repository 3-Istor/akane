import { describe, expect, it } from 'vitest'
import { approach, buildGrid, facingToward, findPath, isNextTo, isWalkable, keyStep, lineClear, nearestWalkable, smoothPath, tileAt } from './map.js'

const LEGEND = { '.': 'herbe', '#': 'paves', '~': 'eau', x: 'bois' }
const zone = (ground, extra = {}) => ({ ground, legend: LEGEND, props: [], npcs: [], ...extra })

describe('buildGrid', () => {
  it('marks water, wood, props and inhabitants as blocked', () => {
    const grid = buildGrid(zone(['..~x', '....'], { props: [{ solid: [[0, 1]] }], npcs: [{ x: 3, y: 1 }] }))
    expect([grid.w, grid.h]).toEqual([4, 2])
    expect(isWalkable(grid, 0, 0)).toBe(true)
    expect(isWalkable(grid, 2, 0)).toBe(false)
    expect(isWalkable(grid, 3, 0)).toBe(false)
    expect(isWalkable(grid, 0, 1)).toBe(false)
    expect(isWalkable(grid, 3, 1)).toBe(false)
    expect(isWalkable(grid, -1, 0)).toBe(false)
    expect(isWalkable(grid, 4, 0)).toBe(false)
  })
})

describe('findPath', () => {
  const grid = buildGrid(zone(['.....', '.~~~.', '.~.~.', '.....']))

  it('goes around the water, 4 directions, shortest', () => {
    const path = findPath(grid, [2, 0], [2, 2])
    expect(path[0]).toEqual([2, 0])
    expect(path.at(-1)).toEqual([2, 2])
    expect(path).toHaveLength(9) // round the pond by one side
    for (let i = 1; i < path.length; i += 1) {
      const [ax, ay] = path[i - 1]
      const [bx, by] = path[i]
      expect(Math.abs(ax - bx) + Math.abs(ay - by)).toBe(1)
      expect(isWalkable(grid, bx, by)).toBe(true)
    }
  })

  it('refuses a blocked goal and a walled-in one', () => {
    expect(findPath(grid, [0, 0], [1, 1])).toBeNull()
    const walled = buildGrid(zone(['..~..', '..~..']))
    expect(findPath(walled, [0, 0], [4, 1])).toBeNull()
  })

  it('returns the start alone when already there', () => {
    expect(findPath(grid, [0, 0], [0, 0])).toEqual([[0, 0]])
  })

  it('finds its way across the real shrine (from the foot of the path to Kon)', async () => {
    const real = (await import('../../../backend/content/monde/zones/sanctuaire.json')).default
    const shrine = buildGrid({ ...real, props: real.props.map((p) => ({ solid: p.solid === true ? [[Math.floor(p.x), Math.floor(p.y)]] : p.solid || [] })) })
    const found = approach(shrine, [real.spawn.x, real.spawn.y], [[8, 7]])
    expect(found).not.toBeNull()
    expect(isNextTo(found.stand, [8, 7])).toBe(true)
    expect(found.path.length).toBeLessThan(30)
    // The bridge is the only way over the stream.
    expect(found.path.some(([x, y]) => y === 19 && (x === 7 || x === 8))).toBe(true)
    // Beside Kon rather than over his feet, so the two figures never stack.
    const beside = approach(shrine, [real.spawn.x, real.spawn.y], [[8, 7]], { side: 3 })
    expect(beside.stand[1]).toBe(7)
    expect(beside.path.length).toBeLessThanOrEqual(found.path.length + 3)
  })
})

describe('smoothPath', () => {
  it('straightens an open field into one leg', () => {
    const grid = buildGrid(zone(['.....', '.....', '.....']))
    const path = findPath(grid, [0, 0], [4, 2])
    expect(smoothPath(grid, path)).toEqual([
      [0, 0],
      [4, 2],
    ])
  })

  it('never cuts the corner of a blocked tile', () => {
    const grid = buildGrid(zone(['...', '.~.', '...']))
    const path = findPath(grid, [0, 0], [2, 2])
    const smooth = smoothPath(grid, path)
    for (let i = 1; i < smooth.length; i += 1) expect(lineClear(grid, smooth[i - 1], smooth[i])).toBe(true)
    expect(smooth.length).toBe(3)
  })
})

describe('helpers', () => {
  it('finds the nearest walkable tile', () => {
    const grid = buildGrid(zone(['~~~', '~~.']))
    expect(nearestWalkable(grid, 0, 0)).toEqual([2, 1])
    expect(nearestWalkable(grid, 0, 0, 1)).toBeNull()
  })

  it('says where one faces and who is next to whom', () => {
    expect(facingToward([0, 0], [1, 0])).toBe('e')
    expect(facingToward([1, 0], [0, 0])).toBe('w')
    expect(facingToward([0, 1], [0, 0])).toBe('n')
    expect(isNextTo([1, 1], [2, 2])).toBe(true)
    expect(isNextTo([1, 1], [3, 1])).toBe(false)
    expect(tileAt(33, 70)).toEqual([1, 2])
  })

  it('reads arrows, WASD and ZQSD', () => {
    expect(keyStep('ArrowUp')).toEqual([0, -1])
    expect(keyStep('z')).toEqual([0, -1])
    expect(keyStep('Q')).toEqual([-1, 0])
    expect(keyStep('Enter')).toBeNull()
  })
})

describe('the mist (PR 5)', () => {
  it('blocks every tile of an area still under the mist', () => {
    const zone = { ground: ['.....', '.....', '.....'], legend: { '.': 'herbe' }, walkable: ['herbe'], fog: [{ x: 1, y: 0, w: 2, h: 2 }] }
    const grid = buildGrid(zone)
    expect(isWalkable(grid, 1, 0)).toBe(false)
    expect(isWalkable(grid, 2, 1)).toBe(false)
    expect(isWalkable(grid, 3, 1)).toBe(true)
    expect(isWalkable(grid, 1, 2)).toBe(true)
  })
})
