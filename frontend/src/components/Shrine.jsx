import { useEffect, useRef, useState } from 'react'
import { useT } from '../i18n/index.js'
import { pauseOffscreen } from '../lib/motion.js'
import { daypart, FACTS, GREETINGS, nextFact, sceneName, season } from '../lib/universe.js'
import Art from './Art.jsx'
import { whenIdle } from './Art.jsx'
import FlatScene, { hasFlat, preloadScene, warmAtlas } from './FlatScene.jsx'
import './Shrine.css'

// The shrine at the top of the home screen, lit for the time of day. Tapping it makes Kon call out
// and tell one of his anecdotes; each tap gives the next one.
const CROP = '150 90 960 720' // Kon on the steps, the torii, and the sun or moon

// The scene of this hour, fetched while the app starts (only when the app opens on Home).
if (typeof window !== 'undefined' && /^#?\/?$/.test(window.location.hash)) preloadScene(sceneName(season(), daypart()))

function startFact() {
  const now = new Date()
  const start = new Date(now.getFullYear(), 0, 0)
  return Math.floor((now - start) / 86400000) % FACTS.length
}

// `corner`: a link shown at the top right (the avatar), outside the button so it is not nested.
export default function Shrine({ name, corner }) {
  const t = useT()
  const [part, setPart] = useState(daypart)
  const [time, setTime] = useState(season)
  const [fact, setFact] = useState(null)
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

  const greeting = GREETINGS[part]
  const tap = () => {
    setFact((i) => (i === null ? first.current : nextFact(i)))
    setCalls((n) => n + 1)
  }

  return (
    <section ref={stage} className={`shrine shrine--${part} shrine--${time}${corner ? ' shrine--corner' : ''}`} aria-label={t('shrine.label')}>
      <button type="button" className="shrine__stage" onClick={tap} aria-label={t('shrine.tap')}>
        {hasFlat(sceneName(time, part)) ? (
          <FlatScene name={sceneName(time, part)} viewBox={CROP} className="shrine__scene" />
        ) : (
          <Art name={sceneName(time, part)} viewBox={CROP} className="shrine__scene" decorative />
        )}
        <span className="shrine__greeting">
          <span lang="ja" className="shrine__greeting-jp">
            {greeting.jp}
          </span>
          <span className="shrine__greeting-fr">
            {t(`greeting.${part}`)}
            {name ? `, ${name}` : ''}
          </span>
        </span>
        {calls > 0 && (
          <span key={calls} lang="ja" className="shrine__call" aria-hidden="true">
            コン！
          </span>
        )}
      </button>
      {corner && <div className="shrine__corner">{corner}</div>}
      {fact !== null && (
        <p className="shrine__fact" aria-live="polite">
          <span className="shrine__fact-kicker">{t('shrine.factKicker')}</span>
          {t(FACTS[fact])}
        </p>
      )}
    </section>
  )
}
