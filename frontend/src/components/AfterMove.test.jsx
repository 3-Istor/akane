import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import AfterMove from './AfterMove.jsx'

const html = (props) => renderToStaticMarkup(createElement(AfterMove, props, createElement('p', null, 'bas')))

describe('AfterMove', () => {
  it('draws its part at once outside a move (a deep link, no View Transitions)', () => {
    expect(html({})).toBe('<p>bas</p>')
  })

  it('keeps the room of a part asked in a task of its own (`always`)', () => {
    expect(html({ always: true, minHeight: 800 })).toBe('<div class="after-move" style="min-height:800px" aria-hidden="true"></div>')
  })
})
