import { useEffect, useRef, useState } from 'react'
import { buttonConcept, ceremonyDue, ceremonyPlayed, idleParticle, TAP_SOUND } from '../../lib/calendar.js'
import { reducedMotion } from '../../lib/motion.js'
import { sfx } from '../../lib/sfx.js'
import './Living.css'

// Le calendrier d'Akane: the decor of Home's session button (design docs/superpowers/specs/2026-12-06-calendrier-
// design.md, "Le bouton vivant"). Drawn under the label inside the button, never changing its size: the label stays
// real text over the vermilion paper. Its own chunk, mounted once Home is drawn (the first paint shows the plain
// button). Nothing loops: a petal, a leaf or a snowflake now and then, a short answer to a press (petals burst, the
// bell swings, the drum skin gives), and once a Paris day the move to the done state (900 ms at most). Under reduced
// motion nothing moves; the sounds follow the sound setting (lib/sfx.js).
// Each drawing is its own small chunk, fetched only for the design of the day (never precached: vite.sw.js).
const ART = import.meta.glob('../../art/calendrier/*.svg', { query: '?raw', import: 'default' })
const loaded = new Map()
const art = (name) => loaded.get(name) ?? ''
const fetchArt = (names) =>
  Promise.all(
    names.map((name) => {
      const load = ART[`../../art/calendrier/${name}.svg`]
      if (loaded.has(name) || !load) return null
      return load().then((svg) => loaded.set(name, svg))
    }),
  )

// The drawings a design needs, its particle with them.
export function partsOf(concept, part, done, particle) {
  const parts = {
    branch: [`branch-${concept.branch}`, `flower-${concept.branch}`],
    sun: ['moon', 'sun', 'hills'],
    window: [`window-sky-${part}`, 'window-sky-soir', 'window-sky-nuit', 'moon', 'fullmoon', 'window-susuki', 'window-frame'],
    lantern: ['water', 'toro'],
    suzu: ['suzu-halo', 'suzu'],
    taiko: ['taiko-rim', 'taiko-skin', done ? 'bachi' : 'bachi-one'],
    mask: ['mask', 'mask-smile'],
  }[concept.kind] ?? []
  return particle ? [...parts, particle] : parts
}

function Part({ name, className, style }) {
  return <span className={`lv__part ${className}`} style={style} dangerouslySetInnerHTML={{ __html: art(name) }} />
}

const SUN_TOP = { matin: 26, jour: 10, soir: 34, nuit: 34 }

// The parts of each design in their start or done state. `.lv--done` moves them to the done state in CSS; the
// ceremony replays that move once (play below).
function Scene({ concept, part, done }) {
  switch (concept.kind) {
    case 'branch':
      return (
        <>
          <Part name={`branch-${concept.branch}`} className="lv-branch" />
          {done && <Part name={`flower-${concept.branch}`} className="lv-fallen" />}
        </>
      )
    case 'sun':
      return (
        <>
          <Part name="moon" className="lv-moon" />
          <Part name="sun" className="lv-sun" style={{ top: `${SUN_TOP[part] ?? 18}px` }} />
          <Part name="hills" className="lv-hills" />
        </>
      )
    case 'window': {
      const sky = done && part !== 'nuit' ? 'soir' : part
      const tsukimi = concept.event === 'tsukimi'
      return (
        <span className="lv-window">
          <span className="lv-window__sky">
            <Part name={`window-sky-${tsukimi ? 'nuit' : sky}`} className="lv-window__bg" />
            <Part name={tsukimi ? 'fullmoon' : 'moon'} className={`lv-window__moon${tsukimi ? ' lv-window__moon--full' : ''}`} />
            {tsukimi && <Part name="window-susuki" className="lv-window__susuki" />}
          </span>
          <Part name="window-frame" className="lv-window__frame" />
        </span>
      )
    }
    case 'lantern':
      return (
        <>
          <Part name="water" className="lv-water" />
          <Part name="toro" className="lv-toro" />
        </>
      )
    case 'suzu':
      return (
        <>
          <Part name="suzu-halo" className="lv-suzu-halo" />
          <Part name="suzu" className="lv-suzu" />
        </>
      )
    case 'taiko':
      return (
        <span className="lv-taiko">
          <Part name="taiko-rim" className="lv-taiko__rim" />
          <Part name="taiko-skin" className="lv-taiko__skin" />
          <Part name={done ? 'bachi' : 'bachi-one'} className="lv-taiko__bachi" />
        </span>
      )
    case 'mask':
      return (
        <span className="lv-mask">
          <Part name="mask" className="lv-mask__open" />
          <Part name="mask-smile" className="lv-mask__smile" />
        </span>
      )
    default:
      return null
  }
}

// The move from the start state to the done state, once a Paris day: [selector, keyframes] of each part.
const CEREMONY = {
  branch: [['.lv-fallen', [{ transform: 'translate(-40px, -70px) rotate(-60deg)', opacity: 0 }, { opacity: 1, offset: 0.2 }, { transform: 'none', opacity: 1 }]]],
  sun: [
    ['.lv-sun', [{ transform: 'none' }, { transform: 'translateY(48px)' }]],
    ['.lv-moon', [{ transform: 'translateY(30px)', opacity: 0 }, { transform: 'none', opacity: 1 }]],
  ],
  window: [['.lv-window__moon', [{ transform: 'translateY(46px)' }, { transform: 'none' }]]],
  lantern: [['.lv-toro', [{ transform: 'none' }, { transform: 'translate(4px, -20px) scale(0.6)' }]]],
  suzu: [['.lv-suzu-halo', [{ opacity: 0, transform: 'scale(0.6)' }, { opacity: 1, transform: 'none' }]]],
  taiko: [['.lv-taiko__bachi', [{ opacity: 0, transform: 'translateY(-14px) rotate(-12deg)' }, { opacity: 1, transform: 'none' }]]],
  mask: [
    ['.lv-mask__smile', [{ opacity: 0 }, { opacity: 1 }]],
    ['.lv-mask__open', [{ opacity: 1 }, { opacity: 0 }]],
  ],
}

// The answer to a press, before the session screen grows out of the button (the press navigates at once).
const PRESS = {
  sun: [['.lv-sun', [{ transform: 'none' }, { transform: 'scale(1.12)' }, { transform: 'none' }], 360]],
  window: [['.lv-window', [{ transform: 'translateY(-50%) scale(0.72)' }, { transform: 'translateY(-50%) scale(0.78)' }, { transform: 'translateY(-50%) scale(0.72)' }], 320]],
  lantern: [['.lv-toro', [{ translate: '0 0' }, { translate: '0 -5px' }, { translate: '0 0' }], 420]],
  suzu: [['.lv-suzu', [{ rotate: '0deg' }, { rotate: '12deg' }, { rotate: '-9deg' }, { rotate: '5deg' }, { rotate: '0deg' }], 700]],
  taiko: [['.lv-taiko__skin', [{ transform: 'none' }, { transform: 'scale(0.94)', offset: 0.25 }, { transform: 'none' }], 240]],
  mask: [['.lv-mask', [{ rotate: '0deg' }, { rotate: '-8deg' }, { rotate: '0deg' }], 420]],
}

function particle(root, name, x, y) {
  const el = root.ownerDocument.createElement('i')
  el.className = 'lv-p'
  el.setAttribute('aria-hidden', 'true')
  el.style.left = `${x}px`
  el.style.top = `${y}px`
  el.innerHTML = art(name)
  root.appendChild(el)
  return el
}

// A few petals (or leaves, flowers, snowflakes) thrown from the branch.
function burst(root, name) {
  const width = root.clientWidth
  for (let i = 0; i < 5; i++) {
    const el = particle(root, name, width - 28 - (i % 2) * 10, 10 + i * 12)
    const dx = -10 - Math.random() * 24
    const dy = 16 + Math.random() * 30
    const a = el.animate(
      [
        { transform: 'translate(0, 0) rotate(0deg)', opacity: 1 },
        { transform: `translate(${dx}px, ${dy}px) rotate(${120 + i * 40}deg)`, opacity: 0 },
      ],
      { duration: 650 + i * 40, easing: 'cubic-bezier(0.16, 1, 0.3, 1)' },
    )
    a.onfinish = () => el.remove()
  }
}

export default function Living({ calendar, part, done, day }) {
  const concept = buttonConcept(calendar, part)
  const tapParticle = concept?.kind === 'branch' ? (['sakura', 'ume', 'momo'].includes(concept.branch) ? 'petal' : `flower-${concept.branch}`) : null
  const names = concept ? partsOf(concept, part, done, idleParticle(concept, calendar?.season)).concat(tapParticle ?? []) : []
  const key = names.join(' ')
  const [ready, setReady] = useState(() => names.every((n) => loaded.has(n)))
  useEffect(() => {
    let live = true
    fetchArt(key.split(' ').filter(Boolean)).then(
      () => live && setReady(true),
      () => {},
    )
    return () => {
      live = false
    }
  }, [key])
  if (!concept || !ready) return null
  return <Drawn calendar={calendar} concept={concept} part={part} done={done} day={day} tapParticle={tapParticle} />
}

function Drawn({ calendar, concept, part, done, day, tapParticle }) {
  const root = useRef(null)

  // The press: on pointerdown, before the click that navigates.
  useEffect(() => {
    const host = root.current
    const button = host?.closest('button')
    if (!button || !concept) return undefined
    const press = () => {
      sfx(TAP_SOUND[concept.kind] ?? 'tap')
      if (reducedMotion()) return
      if (tapParticle) {
        burst(host, tapParticle)
        return
      }
      for (const [selector, frames, duration] of PRESS[concept.kind] ?? []) {
        host.querySelector(selector)?.animate(frames, { duration, easing: 'ease-out' })
      }
    }
    button.addEventListener('pointerdown', press)
    return () => button.removeEventListener('pointerdown', press)
  }, [concept.kind, concept.branch, tapParticle])

  // Fades in once drawn, and plays the done ceremony once a Paris day.
  useEffect(() => {
    const host = root.current
    if (!host || !concept) return
    const reduced = reducedMotion()
    host.animate([{ opacity: 0 }, { opacity: 1 }], { duration: reduced ? 120 : 400, easing: 'ease-out' })
    if (!done || !ceremonyDue(day)) return
    ceremonyPlayed(day)
    if (reduced) return
    for (const [selector, frames] of CEREMONY[concept.kind] ?? []) {
      host.querySelector(selector)?.animate(frames, { duration: 900, delay: 250, easing: 'cubic-bezier(0.16, 1, 0.3, 1)', fill: 'backwards' })
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [concept?.kind, done])

  // Now and then, one petal, leaf or snowflake drifts down: 8 at most a visit, only while the button is in view and
  // the page shown, never under reduced motion.
  useEffect(() => {
    const host = root.current
    const name = idleParticle(concept, calendar?.season)
    if (!host || !name || reducedMotion()) return undefined
    let visible = true
    let left = 8
    let timer = 0
    const io = typeof IntersectionObserver === 'function' ? new IntersectionObserver(([e]) => (visible = e.isIntersecting)) : null
    io?.observe(host)
    const drop = () => {
      if (left <= 0) return
      if (visible && document.visibilityState === 'visible') {
        left -= 1
        const width = host.clientWidth
        const el = particle(host, name, width * (0.15 + Math.random() * 0.6), -14)
        const sway = 14 + Math.random() * 16
        const a = el.animate(
          [
            { transform: 'translate(0, 0) rotate(0deg)', opacity: 0 },
            { transform: `translate(${-sway}px, 30px) rotate(90deg)`, opacity: 1, offset: 0.3 },
            { transform: `translate(${sway / 2}px, 70px) rotate(200deg)`, opacity: 1, offset: 0.7 },
            { transform: `translate(${-sway}px, 120px) rotate(300deg)`, opacity: 0 },
          ],
          { duration: 3600, easing: 'linear' },
        )
        a.onfinish = () => el.remove()
      }
      timer = window.setTimeout(drop, 14000 + Math.random() * 22000)
    }
    timer = window.setTimeout(drop, 4000 + Math.random() * 6000)
    return () => {
      window.clearTimeout(timer)
      io?.disconnect()
    }
  }, [concept?.kind, concept?.branch, calendar?.season])

  return (
    <span ref={root} className={`btn__decor lv lv--${concept.kind}${done ? ' lv--done' : ''}`} data-decor="" aria-hidden="true">
      <Scene concept={concept} part={part} done={done} />
    </span>
  )
}
