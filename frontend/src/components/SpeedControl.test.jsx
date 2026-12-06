import { readFileSync } from 'node:fs'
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

  it('gives each choice a full tap target (44 px), wherever it is drawn', () => {
    const css = readFileSync(new URL('./SpeedControl.css', import.meta.url), 'utf8')
    const opt = css.match(/\n\.speed__opt \{([^}]*)\}/)[1]
    expect(opt).toContain('min-width: var(--touch-min);')
    expect(opt).toContain('min-height: var(--touch-min);')
  })
})
