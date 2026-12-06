import { describe, expect, it } from 'vitest'
import { answerCheck, currentQuestion, startCheck } from './kanaCheck.js'

const row = (id, chars) => ({ id, kana: [...chars].map((k) => ({ k, r: k, options: [] })) })
const ROWS = [row('a', 'あいうえお'), row('ka', 'かきくけこ'), row('sa', 'さしすせそ'), row('ta', 'たちつてと')]

function run(answer) {
  let s = startCheck(ROWS)
  let guard = 0
  while (!s.done && guard++ < 100) s = answerCheck(s, answer(currentQuestion(s).k))
  return s
}

describe('the kana check', () => {
  it('takes a whole row as read after three right answers', () => {
    const s = run((k) => 'あいうえお'.includes(k))
    expect(s.read.sort()).toEqual([...'あいうえお'].sort())
  })
  it('stops after two rows missed in a row', () => {
    const s = run(() => false)
    expect(s.done).toBe(true)
    expect(s.count).toBe(4)
    expect(s.read).toEqual([])
  })
  it('asks every kana of a row with a miss and keeps only those read', () => {
    const s = run((k) => 'あいうえおかく'.includes(k))
    expect(s.read).toEqual(expect.arrayContaining(['か', 'く']))
    expect(s.read).not.toContain('き')
  })
  it('never asks more than forty kana', () => {
    const many = Array.from({ length: 20 }, (_, i) => row(`r${i}`, 'あいうえお'))
    let s = startCheck(many)
    let n = 0
    while (!s.done) {
      s = answerCheck(s, n % 2 === 0)
      n++
    }
    expect(n).toBeLessThanOrEqual(40)
  })
})
