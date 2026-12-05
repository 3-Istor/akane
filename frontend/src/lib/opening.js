// L'ouverture (docs/superpowers/specs/2026-12-05-mouvement.md, section 3). index.html draws a closed shoji at once,
// before any script (#akane-splash: two paper panels and the 茜 hanko). As soon as the first screen is drawn under it:
// - the first opening of the Paris day on Home, the panels slide apart and the shrine comes out of the dusk (about
//   750 ms, skipped by any tap or key);
// - every other time, the paper simply fades (240 ms).
// The splash never waits for data and never takes a tap (pointer-events: none): Home is usable under it at once.
// Reduced motion: a fade of 120 ms, no curtain.
import { reducedMotion } from './motion.js'
import { parisDay } from './vigil.js'

export const OPENED_KEY = 'akane.opened'
const WAIT_FRAMES = 300 // about 5 s at 60 fps: past it, the splash goes anyway

export function openingKind({ route, stored, today, reduced }) {
  if (reduced) return 'fade'
  if (route === 'home' && stored !== today) return 'curtain'
  return 'fade'
}

function readOpened(storage) {
  try {
    return storage?.getItem(OPENED_KEY) ?? null
  } catch {
    return null
  }
}

function saveOpened(day, storage) {
  try {
    storage?.setItem(OPENED_KEY, day)
  } catch {
    // Private mode: the curtain may rise again on the next opening.
  }
}

// Plays the opening over the first screen. `route` is the first route's name.
export function runOpening({ route, win = globalThis.window, now = new Date() } = {}) {
  const doc = win?.document
  const splash = doc?.getElementById('akane-splash')
  if (!splash) return
  const storage = win.localStorage
  const reduced = reducedMotion(win.matchMedia?.bind(win))
  const today = parisDay(now)
  const kind = openingKind({ route, stored: readOpened(storage), today, reduced })
  // Already faded by its own safety net (index.html, 10 s: the code came very late): never shown again.
  const gone = win.getComputedStyle?.(splash)?.visibility === 'hidden'
  if (gone || typeof splash.animate !== 'function' || doc.visibilityState === 'hidden') {
    splash.remove()
    if (kind === 'curtain') saveOpened(today, storage)
    return
  }

  let frames = 0
  const ready = () => doc.querySelector('#root > main') || frames > WAIT_FRAMES
  const start = () => {
    if (!ready()) {
      frames += 1
      win.requestAnimationFrame(start)
      return
    }
    play()
  }

  const play = () => {
    const anims = []
    const ease = 'cubic-bezier(0.16, 1, 0.3, 1)'
    if (kind === 'curtain') {
      saveOpened(today, storage)
      const left = splash.querySelector('.sp-l')
      const right = splash.querySelector('.sp-r')
      const mark = splash.querySelector('.sp-mark')
      const dusk = splash.querySelector('.sp-dusk')
      if (mark) anims.push(mark.animate([{ opacity: 1, transform: 'scale(1)' }, { opacity: 0, transform: 'scale(0.92)' }], { duration: 180, delay: 60, easing: 'ease-in', fill: 'forwards' }))
      if (left) anims.push(left.animate([{ transform: 'translateX(0)' }, { transform: 'translateX(-101%)' }], { duration: 560, delay: 140, easing: ease, fill: 'forwards' }))
      if (right) anims.push(right.animate([{ transform: 'translateX(0)' }, { transform: 'translateX(101%)' }], { duration: 560, delay: 140, easing: ease, fill: 'forwards' }))
      if (dusk) anims.push(dusk.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 480, delay: 260, easing: 'ease-out', fill: 'forwards' }))
    } else {
      anims.push(splash.animate([{ opacity: 1 }, { opacity: 0 }], { duration: reduced ? 120 : 240, easing: 'ease-out', fill: 'forwards' }))
      const main = doc.querySelector('#root > main')
      if (main && !reduced) anims.push(main.animate([{ transform: 'translateY(6px)' }, { transform: 'none' }], { duration: 240, easing: ease }))
    }
    // Any tap or key ends it at once (the tap itself still reaches Home: the splash takes none).
    const skip = () => anims.forEach((a) => a.finish())
    win.addEventListener('pointerdown', skip, { once: true, capture: true, passive: true })
    win.addEventListener('keydown', skip, { once: true, capture: true })
    Promise.all(anims.map((a) => a.finished.catch(() => {}))).then(() => {
      splash.remove()
      win.removeEventListener('pointerdown', skip, { capture: true })
      win.removeEventListener('keydown', skip, { capture: true })
    })
  }

  win.requestAnimationFrame(start)
}
