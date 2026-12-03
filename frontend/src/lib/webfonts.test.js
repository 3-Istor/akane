import { describe, expect, it } from 'vitest'
import { enableWebFonts } from './webfonts.js'

function fakeDoc(link) {
  return { getElementById: (id) => (id === 'webfonts' ? link : null) }
}

function fakeLink(sheet) {
  const handlers = {}
  return {
    media: 'print',
    sheet,
    addEventListener: (type, fn) => {
      handlers[type] = fn
    },
    fire: (type) => handlers[type]?.(),
  }
}

describe('enableWebFonts', () => {
  it('switches a stylesheet already loaded on at once', () => {
    const link = fakeLink({})
    enableWebFonts(fakeDoc(link))
    expect(link.media).toBe('all')
  })

  it('waits for a stylesheet still loading', () => {
    const link = fakeLink(null)
    enableWebFonts(fakeDoc(link))
    expect(link.media).toBe('print')
    link.fire('load')
    expect(link.media).toBe('all')
  })

  it('does nothing without the link', () => {
    expect(() => enableWebFonts(fakeDoc(null))).not.toThrow()
    expect(() => enableWebFonts(undefined)).not.toThrow()
  })
})
