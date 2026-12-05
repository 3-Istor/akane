import { describe, expect, it } from 'vitest'
import raw from '../art/avatar-kon.svg?raw'
import { shade, stillSvg } from './avatar.js'

describe('the avatar for the world', () => {
  it('shades the bandana like the CSS color-mix', () => {
    expect(shade('#c63a22')).toBe('#8f3026')
    expect(shade('nope')).toBe('#97291a')
  })

  it('writes the colour in, stops the animations, drops its own shadow', () => {
    const svg = stillSvg(raw, '#7a9a3a')
    expect(svg).not.toContain('var(--bandana')
    expect(svg).toContain('#7a9a3a')
    expect(svg).not.toMatch(/animation:/)
    expect(svg).not.toContain('opacity=".16"/>')
    expect(svg).toContain('width="200" height="240"')
  })

  it('closes the eyes for the blink frame', () => {
    expect(stillSvg(raw, '#c63a22', { blink: true })).toMatch(/-blink\{transform:scaleY\(\.1\)\}<\/style>/)
  })
})
