import { useEffect, useState } from 'react'
import { getMe, getStats, startSession } from '../api.js'
import Avatar from '../components/Avatar.jsx'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import Icon from '../components/Icon.jsx'
import Omikuji from '../components/Omikuji.jsx'
import Shrine from '../components/Shrine.jsx'
import WeekDots from '../components/WeekDots.jsx'
import { errorMessage, SESSION_EXPIRED } from '../lib/errors.js'
import { count } from '../lib/format.js'
import { sessionCounts } from '../lib/review.js'
import { go } from '../router.js'
import { loadProfile } from './Profile.jsx'
import './Home.css'

const LATER_KEY = 'akane.placementLater'

function readLater() {
  try {
    return window.localStorage.getItem(LATER_KEY) === '1'
  } catch {
    return false
  }
}

function saveLater() {
  try {
    window.localStorage.setItem(LATER_KEY, '1')
  } catch {
    // Private mode: the choice lasts until the page is reloaded.
  }
}

function sessionSummary(session) {
  if (!session) return "On regarde ce qui t'attend…"
  const { reviews, readings, fresh } = sessionCounts(session)
  const parts = []
  if (reviews) parts.push(count(reviews, 'révision', 'révisions'))
  if (readings) parts.push(count(readings, 'lecture', 'lectures'))
  if (fresh) parts.push(count(fresh, 'nouveau mot', 'nouveaux mots'))
  if (session.story) parts.push('1 histoire')
  if (parts.length === 0) return session.completed_today ? 'Tu peux revoir tes mots si tu veux' : "Rien à réviser pour l'instant"
  // The label already says the day is done: the summary offers more.
  return session.completed_today ? `Encore si tu veux : ${parts.join(' · ')}` : parts.join(' · ')
}

export default function Home() {
  const [me, setMe] = useState(null)
  const [session, setSession] = useState(null)
  const [stats, setStats] = useState(null)
  const [later, setLater] = useState(readLater)
  const [banner, setBanner] = useState('')
  const [attempt, setAttempt] = useState(0)
  const [sessionFailed, setSessionFailed] = useState(false)
  const [profile, setProfile] = useState(null)
  const [profileFailed, setProfileFailed] = useState(false)

  const placementPending = me !== null && !me.placement_done
  const showInvite = placementPending && !later

  useEffect(() => {
    let ignore = false
    if (me !== null) return
    getMe()
      .then((data) => {
        if (ignore) return
        setMe(data)
        setBanner('')
      })
      .catch((error) => !ignore && setBanner(errorMessage(error)))
    getStats()
      .then((data) => !ignore && setStats(data))
      .catch(() => {}) // Stats are a bonus on this screen; the session button still works without them.
    return () => {
      ignore = true
    }
    // `me` is read only to skip a reload once it is there; a retry bumps `attempt`.
  }, [attempt])

  // The avatar in the corner. Seals earned by past progress are caught up here and shown.
  useEffect(() => {
    let ignore = false
    loadProfile()
      .then((p) => !ignore && setProfile(p))
      .catch(() => !ignore && setProfileFailed(true)) // The corner stays a plain link to the profile.
    return () => {
      ignore = true
    }
  }, [])

  // Starting the session creates today's new cards: wait until the placement test is done or put off,
  // so words he already knows are not introduced as new first.
  useEffect(() => {
    if (me === null || showInvite) return
    let ignore = false
    setSessionFailed(false)
    startSession()
      .then((data) => {
        if (ignore) return
        setSession(data)
        setBanner('')
      })
      .catch((error) => {
        if (ignore) return
        setSessionFailed(true)
        setBanner(errorMessage(error))
      })
    return () => {
      ignore = true
    }
  }, [me, showInvite, attempt])

  const putOff = () => {
    saveLater()
    setLater(true)
  }

  return (
    <main className="home">
      <h1 className="visually-hidden">{me ? `Bonjour ${me.display_name}` : 'Bonjour'}</h1>
      {/* No name until the profile is there, so the account name never flickers into the nickname. */}
      <Shrine
        name={profile ? profile.nickname || profile.display_name : profileFailed ? me?.display_name : undefined}
        corner={
          <a href="#/profil" className="home__avatar" aria-label="Ton profil et tes succès">
            <Avatar
              size={40}
              character={profile?.character}
              bandana={profile?.bandana}
              hex={profile?.catalog?.bandanas?.find((b) => b.id === profile?.bandana)?.hex}
              accessory={profile?.accessory}
              background={profile?.background}
            />
          </a>
        }
      />

      <Banner
        action={
          banner === SESSION_EXPIRED ? (
            <Button variant="paper" size="sm" onClick={() => window.location.reload()}>
              Recharger
            </Button>
          ) : banner ? (
            <Button variant="paper" size="sm" onClick={() => setAttempt((n) => n + 1)}>
              Réessayer
            </Button>
          ) : null
        }
      >
        {banner}
      </Banner>

      {showInvite && (
        <section className="card home__invite" aria-labelledby="invite-title">
          <h2 id="invite-title" className="home__invite-title">
            On commence par un petit test ?
          </h2>
          <p>
            Je te montre des mots, tu me dis si tu les connais. Comme ça, tes révisions partent de ton vrai niveau.
            Compte cinq minutes.
          </p>
          <Button variant="primary" block onClick={() => go('/placement')}>
            Faire le test
          </Button>
          <button type="button" className="link-action home__later" onClick={putOff}>
            Plus tard
          </button>
        </section>
      )}

      {!showInvite && me && (
        <Button variant="primary" size="lg" block className="home__session" sub={sessionFailed ? 'Tes cartes se chargeront en ouvrant la session' : sessionSummary(session)} onClick={() => go('/session')}>
          {session?.completed_today ? "Faite pour aujourd'hui" : 'Session du jour'}
        </Button>
      )}

      {session?.completed_today && <Omikuji />}

      {stats && (
        <section className="card home__progress" aria-label="Ta semaine">
          <div className="home__solid">
            <span className="home__hanko" lang="ja" aria-hidden="true">
              覚
            </span>
            <p>
              <strong className="home__solid-count">{stats.solid_meaning ?? stats.solid}</strong>{' '}
              {(stats.solid_meaning ?? stats.solid) > 1 ? 'sens solides' : 'sens solide'}
              {stats.solid_reading > 0 && (
                <span className="home__solid-reading">
                  {' '}
                  · {count(stats.solid_reading, 'lecture', 'lectures')}
                </span>
              )}
            </p>
          </div>
          {stats.week && <WeekDots days={stats.week.days} done={stats.week.done} goal={stats.week.goal} />}
        </section>
      )}

      <nav className="home__links" aria-label="Autres pages">
        <a href="#/progress" className="btn btn--indigo btn--md">
          <span className="home__inline">
            <Icon name="chart" /> Progression
          </span>
        </a>
        <a href="#/stories" className="btn btn--indigo btn--md">
          <span className="home__inline">
            <Icon name="book" /> Histoires
          </span>
        </a>
      </nav>

      {placementPending && later && (
        <a href="#/placement" className="link-action home__retest">
          Faire le test de placement
        </a>
      )}
    </main>
  )
}
