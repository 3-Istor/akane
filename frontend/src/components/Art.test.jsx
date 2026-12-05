import { describe, expect, it } from 'vitest'
import { stillSvg } from './Art.jsx'

describe('stillSvg', () => {
  it('turns every loop of a picture off and keeps the rest', () => {
    const svg =
      '<svg><style>.a{transform-box:fill-box;animation:akane-kon-blink 5.2s infinite}.b{animation:akane-kon-tail 3.4s ease-in-out infinite;fill:red}</style><g style="animation:x 1s"/></svg>'
    const out = stillSvg(svg)
    expect(out).not.toMatch(/akane-kon-blink 5|akane-kon-tail 3|x 1s/)
    expect(out.match(/animation:none/g)).toHaveLength(3)
    expect(out).toContain('fill:red')
    expect(out).toContain('transform-box:fill-box')
  })
})
