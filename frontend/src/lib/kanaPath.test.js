import { describe, expect, it } from 'vitest'
import { buildQueue, requeue } from './kanaPath.js'

const q = (char, extra = {}) => ({ char, mode: 'sound', lesson: 'h-a', is_new: true, prompt: char, options: ['a', 'i', 'u', 'e'], ...extra })

describe('the day of kana', () => {
  it('puts reviews first, then each row taught and asked, then the new kana mixed, then new writings', () => {
    const data = {
      questions: [q('か', { is_new: false, lesson: 'h-ka' }), q('あ'), q('い'), q('う', { mode: 'write', is_new: true }), q('き', { mode: 'write', is_new: false })],
      lessons: [{ id: 'h-a', kana: [] }],
    }
    const queue = buildQueue(data)
    expect(queue.map((s) => s.type)).toEqual(['sound', 'write', 'teach', 'sound', 'sound', 'sound', 'sound', 'write'])
    expect(queue[0].q.char).toBe('か')
    expect(queue.slice(5, 7).map((s) => s.q.char).sort()).toEqual(['あ', 'い'])
    expect(queue[7].q.char).toBe('う')
  })
  it('brings a missed kana back at the end, twice at most, never a lesson', () => {
    let queue = buildQueue({ questions: [q('あ', { is_new: false })], lessons: [] })
    queue = requeue(queue, 0)
    expect(queue).toHaveLength(2)
    expect([...queue[1].options].sort()).toEqual(['a', 'e', 'i', 'u'])
    queue = requeue(requeue(queue, 1), 2)
    expect(queue).toHaveLength(3)
    expect(requeue([{ type: 'teach', lesson: {} }], 0)).toHaveLength(1)
  })
})
