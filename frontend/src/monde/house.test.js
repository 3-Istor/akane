import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { check, dims, dragTo, freeSpot, payload, pieceAt, relation, strip, tilesOf, turned } from './house.js'

// The real room and objects (the server checks the same rules: backend/app/test_house.py).
const raw = JSON.parse(readFileSync(new URL('../../../backend/content/monde/zones/maison.json', import.meta.url), 'utf8'))
const zone = { ...raw, walkable: ['herbe', 'gravier', 'paves', 'marches', 'planches', 'terre', 'tatami'] }
const items = Object.fromEntries(JSON.parse(readFileSync(new URL('../../../backend/content/monde/objets.json', import.meta.url), 'utf8')).map((o) => [o.id, o]))
let n = 0
const p = (item, x, y, rot = 0) => ({ id: (n += 1), item, x, y, rot })

describe('the layout', () => {
  it('accepts a cosy room and says what lies on what', () => {
    const desk = p('tsukue', 2, 2)
    const cup = p('yunomi', 3, 2)
    const bag = p('kaban', 2, 2)
    const res = check(zone, items, [desk, cup, bag, p('chouchin', 1, 0), p('isu-aka', 2, 3)])
    expect(res.ok).toBe(true)
    expect(res.support[cup.id]).toBe(desk.id)
    expect(res.tucked[bag.id]).toBe(desk.id)
  })

  it.each([
    [[p('tsukue', 9, 3)], 'out'],
    [[p('isu-aka', 3, 1)], 'surface'],
    [[p('chouchin', 3, 4)], 'surface'],
    [[p('chouchin', 7, 1)], 'window'],
    [[p('yunomi', 5, 5)], 'support'],
    [[p('tsukue', 2, 2), p('isu-aka', 3, 2)], 'overlap'],
    [[p('isu-aka', 2, 7)], 'doorway'],
    [[p('isu-aka', 6, 4)], 'doorway'], // Gen-san's tile
    [[p('tana', 4, 4, 1)], 'turn'],
  ])('refuses %#: %s', (pieces, code) => {
    expect(check(zone, items, pieces)).toMatchObject({ ok: false, code })
  })

  it('turns footprints and sides with the piece', () => {
    expect(dims(items.tsukue, 1)).toEqual([1, 2])
    expect(tilesOf({ x: 4, y: 3, rot: 1 }, items.tsukue)).toEqual([[4, 3], [4, 4]])
    expect(strip({ x: 2, y: 2, rot: 0 }, items.tsukue, 'front')).toEqual([[2, 3], [3, 3]])
    expect(strip({ x: 4, y: 4, rot: 1 }, items.tsukue, 'front')).toEqual([[3, 4], [3, 5]])
    expect(turned({ rot: 3 }, items.tsukue).rot).toBe(0)
    expect(turned({ rot: 0 }, items.tana).rot).toBe(0)
  })
})

describe('relations', () => {
  const judge = (rel, pieces, a, b) => relation(rel, a, b, items, check(zone, items, pieces))
  it('まえ, よこ, うしろ from a desk facing south', () => {
    const desk = p('tsukue', 2, 2)
    const front = p('isu-aka', 3, 3)
    const side = p('isu-aka', 4, 2)
    expect(judge('mae', [desk, front], front, desk)).toBe(true)
    expect(judge('mae', [desk, side], side, desk)).toBe(false)
    expect(judge('yoko', [desk, side], side, desk)).toBe(true)
    expect(judge('ushiro', [desk, front], front, desk)).toBe(false)
  })
  it('うえ, なか, した', () => {
    const desk = p('tsukue', 2, 2)
    const cup = p('yunomi', 2, 2)
    const basket = p('kago-ringo', 5, 5)
    const apple = p('ringo-aka', 5, 5)
    const stool = p('isu-chiisai', 3, 2)
    const all = [desk, cup, basket, apple, stool]
    expect(judge('ue', all, cup, desk)).toBe(true)
    expect(judge('naka', all, apple, basket)).toBe(true)
    expect(judge('naka', all, cup, desk)).toBe(false)
    expect(judge('shita', all, stool, desk)).toBe(true)
    expect(judge('mae', all, stool, desk)).toBe(false)
  })
})

describe('editing', () => {
  it('finds a free spot on the right surface, the payload and the piece under a finger', () => {
    const desk = p('tsukue', 2, 2)
    const lantern = { id: 99, item: 'chouchin', x: null, y: null, rot: 0 }
    const [x, y] = freeSpot(zone, items, [desk], lantern)
    expect(y).toBeLessThan(2)
    const cup = { id: 98, item: 'yunomi', x: null, y: null, rot: 0 }
    expect(freeSpot(zone, items, [desk], cup)).toEqual([3, 2]) // on the desk, the nearest to the middle
    expect(payload([desk, lantern])).toEqual([{ id: desk.id, x: 2, y: 2, rot: 0 }])
    const onDesk = { ...cup, x: 3, y: 2 }
    expect(pieceAt(items, [desk, onDesk], [3, 2]).id).toBe(98)
    expect(pieceAt(items, [desk, onDesk], [2, 2]).id).toBe(desk.id)
    expect(dragTo(desk, [6, 5], [1, 0])).toMatchObject({ x: 5, y: 5 })
  })
})
