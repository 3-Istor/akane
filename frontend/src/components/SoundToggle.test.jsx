import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { resetSfx, setSoundEnabled, soundEnabled } from '../lib/sfx.js'
import SoundToggle, { toggleSound } from './SoundToggle.jsx'

const store = new Map()
beforeEach(() => {
  store.clear()
  vi.stubGlobal('localStorage', {
    getItem: (k) => (store.has(k) ? store.get(k) : null),
    setItem: (k, v) => store.set(k, String(v)),
  })
  vi.stubGlobal('AudioContext', undefined)
  resetSfx()
})
afterEach(() => vi.unstubAllGlobals())

describe('SoundToggle', () => {
  it('is a pressed bell with a stable label while sounds are on', () => {
    const html = renderToStaticMarkup(createElement(SoundToggle))
    expect(html).toContain('aria-pressed="true"')
    expect(html).toContain('aria-label="Petits sons"')
    expect(html).toContain('touche pour les couper')
  })

  it('is not pressed, and says so, once muted', () => {
    setSoundEnabled(false)
    const html = renderToStaticMarkup(createElement(SoundToggle, { tone: 'paper' }))
    expect(html).toContain('aria-pressed="false"')
    expect(html).toContain('sound-toggle--off')
    expect(html).toContain('touche pour les remettre')
  })
})

describe('toggleSound', () => {
  it('switches at once and saves the setting on the server', async () => {
    const save = vi.fn().mockResolvedValue({})
    await toggleSound(false, save)
    expect(soundEnabled()).toBe(false)
    expect(save).toHaveBeenCalledWith({ sound_effects: false })
    await toggleSound(true, save)
    expect(soundEnabled()).toBe(true)
  })

  it('keeps the choice on the device when the server cannot be reached', async () => {
    await toggleSound(false, () => Promise.reject(new Error('offline')))
    expect(soundEnabled()).toBe(false)
    expect(store.get('akane.sfx')).toBe('0')
  })
})
