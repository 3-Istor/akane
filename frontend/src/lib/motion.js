// Motion helpers (docs/superpowers/specs/2026-12-05-mouvement.md, sections 4, 5 and 7): the kind of each navigation,
// the View Transition that plays it (with a plain update where the browser has none), the tapped element that grows
// into the next screen, an ink drop under a finger. transform and opacity only; prefers-reduced-motion turns every
// move into a short fade (theme/motion.css).
import { depthOf, tabIndex } from './tabs.js'

export function reducedMotion(media = globalThis.matchMedia) {
  try {
    return Boolean(media?.('(prefers-reduced-motion: reduce)')?.matches)
  } catch {
    return false
  }
}

// The kind of a move from one route name to another:
// 'tab-right' / 'tab-left' between tabs, 'enter' deeper (an activity, a screen under a tab), 'back' up again,
// 'fade' between two screens at the same depth, 'none' when the screen stays.
export function navType(from, to, { traversal = false } = {}) {
  if (!from || !to) return 'none'
  const a = tabIndex(from)
  const b = tabIndex(to)
  if (a !== -1 && b !== -1 && a !== b) return b > a ? 'tab-right' : 'tab-left'
  const da = depthOf(from)
  const db = depthOf(to)
  if (db > da) return traversal ? 'back' : 'enter'
  if (db < da) return 'back'
  if (from === to) return 'fade'
  return traversal ? 'back' : 'fade'
}

export const canTransition = (doc = globalThis.document) => typeof doc?.startViewTransition === 'function'

// ---------------------------------------------------------------- the tapped element

// The last element tapped that could grow into the next screen: a link, a button or anything marked data-vt.
let tapped = null
const TAP_FRESH_MS = 1200

export function vtKey(el) {
  if (!el) return null
  return el.dataset?.vt || el.getAttribute?.('href') || null
}

export function rememberTap(event, now = Date.now()) {
  const el = event?.target?.closest?.('[data-vt], a[href^="#/"], .card, button')
  if (!el) return
  tapped = { el, key: vtKey(el), at: now }
}

// The tapped element if it was tapped just now and is still on screen, else null. Taken once.
export function takeTapped(now = Date.now()) {
  const t = tapped
  tapped = null
  if (!t || now - t.at > TAP_FRESH_MS || !t.el.isConnected) return null
  return t
}

export function installTapMemory(doc = globalThis.document) {
  if (!doc?.addEventListener) return
  doc.addEventListener('pointerdown', (e) => rememberTap(e), { capture: true, passive: true })
  doc.addEventListener('click', (e) => rememberTap(e), { capture: true, passive: true })
}

// An element whose box is mostly in the viewport: worth morphing into (a source scrolled away is not).
export function onScreen(el, win = globalThis.window) {
  const r = el?.getBoundingClientRect?.()
  if (!r || r.width === 0 || r.height === 0) return false
  return r.bottom > 0 && r.top < (win?.innerHeight ?? 0)
}

// Finds the element a key names: [data-vt="key"] or a link to it.
export function findByKey(key, doc = globalThis.document) {
  if (!key || !doc) return null
  const quoted = key.replace(/["\\]/g, '\\$&')
  return doc.querySelector(`[data-vt="${quoted}"]`) ?? doc.querySelector(`a[href="${quoted}"]`)
}

// ---------------------------------------------------------------- will-change, only while moving

export function addWillChange(el, props = 'transform, opacity') {
  if (!el?.style) return () => {}
  el.style.willChange = props
  return () => {
    el.style.willChange = ''
  }
}

// ---------------------------------------------------------------- the ink drop (FSRS buttons)

// A drop of ink spreading from the point touched, 300 ms, then gone. Nothing under reduced motion.
export function inkDrop(event, { reduced = reducedMotion() } = {}) {
  const host = event?.currentTarget
  if (reduced || !host?.getBoundingClientRect || typeof host.animate !== 'function') return null
  const r = host.getBoundingClientRect()
  const x = (event.clientX ?? r.left + r.width / 2) - r.left
  const y = (event.clientY ?? r.top + r.height / 2) - r.top
  const size = Math.hypot(Math.max(x, r.width - x), Math.max(y, r.height - y)) * 2
  const drop = host.ownerDocument.createElement('span')
  drop.className = 'ink-drop'
  drop.setAttribute('aria-hidden', 'true')
  Object.assign(drop.style, { width: `${size}px`, height: `${size}px`, left: `${x - size / 2}px`, top: `${y - size / 2}px` })
  host.appendChild(drop)
  const anim = drop.animate(
    [
      { transform: 'scale(0)', opacity: 0.45 },
      { transform: 'scale(1)', opacity: 0 },
    ],
    { duration: 300, easing: 'cubic-bezier(0.2, 0.8, 0.2, 1)' },
  )
  const remove = () => drop.remove()
  anim.onfinish = remove
  anim.oncancel = remove
  return anim
}

// ---------------------------------------------------------------- first visit of a screen

// True the first time a screen asks during this visit of the app, false after: a list rises in once, not at every
// return to its tab.
const visited = new Set()
export function firstVisit(name) {
  if (visited.has(name)) return false
  visited.add(name)
  return true
}

// ---------------------------------------------------------------- pause what is out of sight

// Adds .is-paused (theme/motion.css) to an animated element while it is off screen or the page is hidden.
export function pauseOffscreen(el, win = globalThis.window) {
  if (!el || !win) return () => {}
  let visible = true
  const apply = () => el.classList.toggle('is-paused', !visible || win.document?.visibilityState === 'hidden')
  const io = typeof win.IntersectionObserver === 'function' ? new win.IntersectionObserver(([e]) => {
    visible = e?.isIntersecting ?? true
    apply()
  }) : null
  io?.observe(el)
  win.document?.addEventListener('visibilitychange', apply)
  return () => {
    io?.disconnect()
    win.document?.removeEventListener('visibilitychange', apply)
    el.classList.remove('is-paused')
  }
}

// ---------------------------------------------------------------- loops off React's event path

// An endless CSS animation fires `animationiteration` at each loop, and React listens to it at its root: Chrome then
// runs a main-thread frame (the style of every animation on the page) each time any loop comes round, even when the
// compositor plays them. A map with thirty loops of different lengths gets such a frame several times a second. Here
// each endless CSS animation under `root` is replaced by the same Web Animation (same keyframes, timing and moment),
// which fires no event; one-shot animations are left alone. While `root` carries one of `pauseClasses`, is out of
// sight or the page is hidden, the lifted loops hold still, as the CSS rules did. New elements are lifted as they come.
export function liftLoops(root, { pauseClasses = ['is-paused', 'is-covered'], win = globalThis.window } = {}) {
  if (!root?.getAnimations || !win || typeof win.CSSAnimation !== 'function') return () => {}
  const doc = root.ownerDocument
  const lifted = new Map()
  let inSight = true
  const held = () => !inSight || pauseClasses.some((c) => root.classList.contains(c)) || doc.visibilityState === 'hidden'
  const sync = () => {
    const hold = held()
    for (const [el, anim] of lifted) {
      if (!el.isConnected) lifted.delete(el)
      else if (hold && anim.playState === 'running') anim.pause()
      else if (!hold && anim.playState === 'paused') anim.play()
    }
  }
  const lift = () => {
    for (const css of root.getAnimations({ subtree: true })) {
      if (!(css instanceof win.CSSAnimation) || css.effect?.getTiming().iterations !== Infinity) continue
      const el = css.effect.target
      if (!el || css.effect.pseudoElement || lifted.has(el)) continue
      const keyframes = css.effect.getKeyframes().map(({ computedOffset, ...k }) => k) // eslint-disable-line no-unused-vars
      const { delay, duration, iterations, direction, fill } = css.effect.getTiming()
      const at = css.currentTime
      el.style.animationName = 'none'
      const anim = el.animate(keyframes, { delay, duration, iterations, direction, fill })
      if (at != null) anim.currentTime = at
      lifted.set(el, anim)
    }
    sync()
  }
  let pending = 0
  const later = () => {
    if (!pending) pending = win.requestAnimationFrame(() => ((pending = 0), lift()))
  }
  // Two observers: observing the same node twice with one observer replaces its options (the second call used to drop
  // the childList one, and elements added later were never lifted).
  const mo = new win.MutationObserver(later)
  mo.observe(root, { childList: true, subtree: true })
  const classes = new win.MutationObserver(sync)
  classes.observe(root, { attributes: true, attributeFilter: ['class'] })
  // Out of sight (a week of lanterns scrolled away, a speaker below the fold): nothing plays.
  const io = typeof win.IntersectionObserver === 'function' ? new win.IntersectionObserver(([e]) => {
    inSight = e?.isIntersecting ?? true
    sync()
  }) : null
  io?.observe(root)
  doc.addEventListener('visibilitychange', sync)
  later()
  return () => {
    mo.disconnect()
    classes.disconnect()
    io?.disconnect()
    doc.removeEventListener('visibilitychange', sync)
    if (pending) win.cancelAnimationFrame(pending)
    for (const [el, anim] of lifted) {
      anim.cancel()
      el.style.animationName = ''
    }
    lifted.clear()
  }
}
