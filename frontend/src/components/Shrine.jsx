import { useEffect, useRef, useState } from 'react'
import { useT } from '../i18n/index.js'
import { pauseOffscreen } from '../lib/motion.js'
import { daypart, FACTS, GREETINGS, nextFact, sceneName, season } from '../lib/universe.js'
import Art from './Art.jsx'
import { whenIdle } from './Art.jsx'
import FlatScene, { hasFlat, preloadScene, warmAtlas } from './FlatScene.jsx'
import './Shrine.css'

// The shrine at the top of the home screen, lit for the time of day. Tapping Kon makes him call out and tell one of
// his anecdotes; each tap gives the next one. With the world switched on (`world`), the rest of the picture is the way
// down to it: a link to #/monde growing into the world ('open'), or, before the day's session is done ('locked'),
// Kon saying the shrine opens after it. Switched off ('off'), the whole picture is Kon's, as before.
// Kon's box in the picture (per cent of the stage): the same in all 16 scenes (tools/art/b3.py, class d1).
export const KON_BOX = { left: 57, top: 56, width: 23, height: 42 }
const CROP = '150 90 960 720' // Kon on the steps, the torii, and the sun or moon

// The scene of this hour, fetched while the app starts (only when the app opens on Home).
if (typeof window !== 'undefined' && /^#?\/?$/.test(window.location.hash)) preloadScene(sceneName(season(), daypart()))

function startFact() {
  const now = new Date()
  const start = new Date(now.getFullYear(), 0, 0)
  return Math.floor((now - start) / 86400000) % FACTS.length
}

// What Kon says after a tap: on Kon (or the whole picture with the world off) the next anecdote, the first one of
// the day after his line about the world; on the shrine while the world is locked, that line ('locked').
export function reaction(fact, who, first) {
  if (who === 'locked') return 'locked'
  return fact === null || fact === 'locked' ? first : nextFact(fact)
}

// A festival greeting with the learner's name in its {name}, or without it ("Bonne année, {name} !" -> "Bonne année !").
export const withName = (text, name) => (name ? text.replace('{name}', name) : text.replace(/,? ?\{name\}/, ''))

// `corner`: a link shown at the top right (the avatar), outside the button so it is not nested. Le calendrier d'Akane:
// `almanac`, the day's line at the bottom left; `greeting`, Kon's festival greeting ({jp, text}, on the festival's own
// day only), in place of the hour's; `props`, the festival whose props (tools/art/calendrier.py) stand in the picture,
// an image fetched only during it.
export default function Shrine({ name, corner, world = 'off', almanac = null, greeting = null, props = null }) {
  const t = useT()
  const [part, setPart] = useState(daypart)
  const [time, setTime] = useState(season)
  const [fact, setFact] = useState(null) // an index of FACTS, or 'locked' for Kon's line about the world
  const [calls, setCalls] = useState(0)
  const first = useRef(startFact())
  const stage = useRef(null)

  // The shrine's mist, shide and lanterns stop moving once scrolled away or while the page is hidden: nothing is
  // repainted for no one (mouvement.md, section 7).
  useEffect(() => pauseOffscreen(stage.current), [])

  // The scene of the next part of the day comes from the cache when its hour comes (fetched once, kept a year). Not on
  // a first visit (no service worker yet): that one already fetches the app.
  useEffect(() => {
    let cancel = () => {}
    const timer = window.setTimeout(() => {
      cancel = whenIdle(() => {
        if (!globalThis.navigator?.serviceWorker?.controller) return
        const now = daypart()
        for (let h = 1; h <= 9; h++) {
          const later = new Date(Date.now() + h * 3600 * 1000)
          if (daypart(later) !== now) return warmAtlas(sceneName(season(later), daypart(later)), { low: true })
        }
      }, 8000)
    }, 5000)
    return () => {
      window.clearTimeout(timer)
      cancel()
    }
  }, [])

  // The light changes if the app stays open across an hour boundary.
  useEffect(() => {
    const id = setInterval(() => {
      setPart(daypart())
      setTime(season())
    }, 5 * 60 * 1000)
    return () => clearInterval(id)
  }, [])

  const hour = GREETINGS[part]
  const tap = () => {
    setFact((i) => reaction(i, 'kon', first.current))
    setCalls((n) => n + 1)
  }
  const locked = () => {
    setFact((i) => reaction(i, 'locked', first.current))
    setCalls((n) => n + 1)
  }

  const scene = (
    <>
      {hasFlat(sceneName(time, part)) ? (
        <FlatScene name={sceneName(time, part)} viewBox={CROP} className="shrine__scene" />
      ) : (
        <Art name={sceneName(time, part)} viewBox={CROP} className="shrine__scene" decorative />
      )}
      {props && <img className="shrine__props" src={`/calendrier/kon/${props}.svg`} alt="" decoding="async" />}
      <span className={greeting ? 'shrine__greeting shrine__greeting--fete' : 'shrine__greeting'}>
        <span lang="ja" className="shrine__greeting-jp">
          {greeting ? greeting.jp : hour.jp}
        </span>
        <span className="shrine__greeting-fr">
          {greeting ? withName(greeting.text, name) : t(`greeting.${part}`)}
          {!greeting && name ? `, ${name}` : ''}
        </span>
      </span>
      {calls > 0 && (
        <span key={calls} lang="ja" className="shrine__call" aria-hidden="true">
          コン！
        </span>
      )}
    </>
  )

  return (
    <section ref={stage} className={`shrine shrine--${part} shrine--${time}${corner ? ' shrine--corner' : ''}`} aria-label={t('shrine.label')}>
      {/* The picture is drawn once and never remounted: only the control laid over it changes with the world's state
          (a link once open, a button else), and Kon has his own button over him. */}
      <div className="shrine__frame">
        {world === 'open' ? (
          <a href="#/monde" className="shrine__hit" data-vt="monde-shrine" aria-label={t('monde.homeLink')} />
        ) : (
          <button
            type="button"
            className="shrine__hit"
            onClick={world === 'locked' ? locked : tap}
            aria-label={t(world === 'locked' ? 'shrine.locked' : 'shrine.tap')}
          />
        )}
        <div className="shrine__stage" aria-hidden="true">
          {scene}
        </div>
        {world !== 'off' && (
          <button
            type="button"
            className="shrine__kon"
            style={{ left: `${KON_BOX.left}%`, top: `${KON_BOX.top}%`, width: `${KON_BOX.width}%`, height: `${KON_BOX.height}%` }}
            onClick={tap}
            aria-label={t('shrine.tap')}
          />
        )}
        {almanac}
      </div>
      {corner && <div className="shrine__corner">{corner}</div>}
      {fact !== null && (
        <p className="shrine__fact" aria-live="polite">
          <span className="shrine__fact-kicker">{t('shrine.factKicker')}</span>
          {t(fact === 'locked' ? 'shrine.lockedLine' : FACTS[fact])}
        </p>
      )}
    </section>
  )
}
