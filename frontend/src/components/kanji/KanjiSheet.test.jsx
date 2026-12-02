import { describe, expect, it, vi } from 'vitest'
import { cycleFocus } from './KanjiSheet.jsx'

function panel(n, activeIndex) {
  const items = Array.from({ length: n }, () => ({ focus: vi.fn(), closest: () => null }))
  const doc = { activeElement: activeIndex == null ? { outside: true } : items[activeIndex] }
  return { items, el: { querySelectorAll: () => items, contains: (x) => items.includes(x), ownerDocument: doc } }
}
const key = (shiftKey = false) => ({ key: 'Tab', shiftKey, preventDefault: vi.fn() })

describe('cycleFocus (the kanji sheet keeps the focus)', () => {
  it('goes from the last element to the first, and back with Shift+Tab', () => {
    const { items, el } = panel(3, 2)
    const e = key()
    cycleFocus(el, e)
    expect(items[0].focus).toHaveBeenCalled()
    expect(e.preventDefault).toHaveBeenCalled()
    const back = panel(3, 0)
    cycleFocus(back.el, key(true))
    expect(back.items[2].focus).toHaveBeenCalled()
  })

  it('lets Tab move inside the panel, and brings a lost focus back in', () => {
    const { items, el } = panel(3, 1)
    const e = key()
    cycleFocus(el, e)
    expect(e.preventDefault).not.toHaveBeenCalled()
    expect(items.some((i) => i.focus.mock.calls.length)).toBe(false)
    const lost = panel(3, null)
    cycleFocus(lost.el, key())
    expect(lost.items[0].focus).toHaveBeenCalled()
  })

  it('ignores other keys', () => {
    const { items, el } = panel(2, 1)
    cycleFocus(el, { key: 'Enter', preventDefault: vi.fn() })
    expect(items[0].focus).not.toHaveBeenCalled()
  })
})
