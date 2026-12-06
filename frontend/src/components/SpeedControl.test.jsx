import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import SpeedControl from './SpeedControl.jsx'

describe('SpeedControl', () => {
  it('is a radio group of four speeds, the chosen one checked and the only tab stop', () => {
    const html = renderToStaticMarkup(createElement(SpeedControl, { tone: 'indigo' }))
    expect(html).toContain('role="radiogroup"')
    expect(html).toContain('aria-label="Vitesse de la voix"')
    expect(html.match(/role="radio"/g)).toHaveLength(4)
    expect(html.match(/aria-checked="true"/g)).toHaveLength(1)
    expect(html).toMatch(/aria-checked="true" tabindex="0"[^>]*speed__opt--on[^>]*aria-label="Vitesse ×1"/)
    expect(html.match(/tabindex="-1"/g)).toHaveLength(3)
    expect(html).toContain('speed--indigo')
  })
})
