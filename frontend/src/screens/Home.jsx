import { useEffect, useRef, useState } from 'react'
import { getMe, getStats, startSession } from '../api.js'
import { dismissSuggestion, getNightPlan, getScenes, getSuggestions, getVigil } from '../api.js'
import { SceneSuggestion } from '../components/SceneSuggestion.jsx'
import Avatar from '../components/Avatar.jsx'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import NextSteps from '../components/NextSteps.jsx'
import Omikuji from '../components/Omikuji.jsx'
import { HelpButton, HelpText } from '../components/RetainedHelp.jsx'
import Shrine from '../components/Shrine.jsx'
import WeekDots from '../components/WeekDots.jsx'
import { errorMessage, sessionExpired } from '../lib/errors.js'
import { t, useT } from '../i18n/index.js'
import { sessionCounts } from '../lib/cards.js'
import { nbsp } from '../lib/lire.js'
import { track } from '../lib/track.js'
import { go } from '../router.js'
import { offerVigil, parisDay, readNotTonight, saveNotTonight } from '../lib/vigil.js'
import { Lantern } from '../components/WeekDots.jsx'
import Icon from '../components/Icon.jsx'
import { loadProfile } from '../lib/profile.js'
import { NIGHT_FEATURE, blockLabel, planBlocks, showPlan } from '../lib/nightplan.js'
import { hasSuggestion, withoutSuggestion } from '../lib/suggestions.js'
import { loadIndex as loadDojoIndex } from '../lib/dojo.js'
import './Home.css'
import './Vigil.css'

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
  if (!session) return t('home.looking')
  const { reviews, readings, fresh } = sessionCounts(session)
  const parts = []
  if (reviews) parts.push(t('count.reviews', { n: reviews }))
  if (readings) parts.push(t('home.readings', { n: readings }))
  if (fresh) parts.push(t('home.newWords', { n: fresh }))
  if (session.story) parts.push(t('home.oneStory'))
  if (parts.length === 0) return t(session.completed_today ? 'home.reviewIfYouLike' : 'home.nothingDue')
  // The label already says the day is done: the summary offers more.
  return session.completed_today ? t('home.moreIfYouLike', { list: parts.join(' · ') }) : parts.join(' · ')
}

// The mystery of the day: a curiosity question whose answer hides in today's story (Lire mieux).
// Shown until the day's session is done, which leads to the story.
function MysteryCard({ question }) {
  const t = useT()
  const seen = useRef(false)
  useEffect(() => {
    if (seen.current) return
    seen.current = true
    track('mystery_seen', { feature: 'mystery' })
  }, [])
  return (
    <section className="home__mystery" aria-labelledby="mystery-title">
      <span className="home__mystery-seal" lang="ja" aria-hidden="true">
        謎
      </span>
      <div className="home__mystery-text">
        <h2 id="mystery-title" className="home__mystery-kicker">
          {t('mystery.kicker')}
        </h2>
        <p className="home__mystery-q">{nbsp(question)}</p>
        <p className="home__mystery-hint">{t('mystery.homeHint')}</p>
      </div>
    </section>
  )
}

// La veillée de Kon (Labo): in the evening, once the day's session is done, a quiet offer. "Pas ce soir"
// puts it away until tomorrow on this device. Never a notification.
function VigilCard({ count, onLater }) {
  const t = useT()
  return (
    <section className="home__vigil" aria-labelledby="vigil-title">
      <span className="home__vigil-lantern" aria-hidden="true">
        <Lantern lit />
      </span>
      <div className="home__vigil-text">
        <h2 id="vigil-title" className="home__vigil-kicker">
          {t('vigil.kicker')}
        </h2>
        <p className="home__vigil-offer">{t('vigil.offer', { n: count })}</p>
        <div className="home__vigil-actions">
          <Button variant="primary" size="sm" onClick={() => go('/veillee')}>
            {t('vigil.start')}
          </Button>
          <button type="button" className="link-action" onClick={onLater}>
            {t('vigil.notTonight')}
          </button>
        </div>
      </div>
    </section>
  )
}

// La boucle de nuit (Labo): the session Kon prepared overnight from the learner's own stats, with its message and
// up to four steps, each a link to a screen the app already has. Shown until the day's session is done.
function NightPlanCard({ plan }) {
  const t = useT()
  const seen = useRef(false)
  useEffect(() => {
    if (seen.current) return
    seen.current = true
    track('night_plan_seen', { feature: NIGHT_FEATURE })
  }, [])
  const blocks = planBlocks(plan)
  const focus = (plan.focus ?? []).slice(0, 8)
  return (
    <section className="home__night" aria-labelledby="night-title">
      <div className="home__night-head">
        <span className="home__night-seal" lang="ja" aria-hidden="true">
          備
        </span>
        <h2 id="night-title" className="home__night-kicker">
          {t('night.kicker')}
        </h2>
      </div>
      <p className="home__night-message">{plan.message}</p>
      {focus.length > 0 && (
        <p className="home__night-focus">
          <span>{t('night.focus', { n: focus.length })}</span>{' '}
          <span lang="ja" className="home__night-words">
            {focus.map((f) => f.jp).join('・')}
          </span>
        </p>
      )}
      {blocks.length > 0 && (
        <ol className="home__night-steps">
          {blocks.map((block) => {
            const { key, vars } = blockLabel(block)
            const filled = Object.fromEntries(Object.entries(vars).map(([k, v]) => [k, k === 'what' ? t(v) : v]))
            return (
              <li key={block.id}>
                <a
                  href={block.href}
                  className="home__night-step"
                  onClick={() => track('night_plan_block', { feature: NIGHT_FEATURE, props: { block: block.id } })}
                >
                  <span>{t(key, filled)}</span>
                  <Icon name="chevron-right" size={20} />
                </a>
              </li>
            )
          })}
        </ol>
      )}
      <p className="home__night-note">
        {t('night.note')}{' '}
        <a href="#/labo" className="home__night-labo">
          {t('night.noteLink')}
        </a>
      </p>
    </section>
  )
}

export default function Home() {
  const t = useT()
  const [me, setMe] = useState(null)
  const [session, setSession] = useState(null)
  const [stats, setStats] = useState(null)
  const [later, setLater] = useState(readLater)
  const [banner, setBanner] = useState('')
  const [attempt, setAttempt] = useState(0)
  const [sessionFailed, setSessionFailed] = useState(false)
  const [profile, setProfile] = useState(null)
  const [profileFailed, setProfileFailed] = useState(false)
  const [help, setHelp] = useState(false)
  const [vigil, setVigil] = useState(null)
  const [notTonight, setNotTonight] = useState(() => readNotTonight(parisDay()))
  const [night, setNight] = useState(null)
  const [sceneHint, setSceneHint] = useState(null)
  const [next, setNext] = useState(null) // Et maintenant ?: once the day's session is done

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

  // La boucle de nuit: only learners an admin chose have a plan; for the others the answer is empty.
  useEffect(() => {
    if (!me?.ai_plan) return
    let ignore = false
    getNightPlan()
      .then((data) => !ignore && setNight(data))
      .catch(() => {}) // Without the plan, Home is as usual.
    return () => {
      ignore = true
    }
  }, [me?.ai_plan])

  // Parler pour de vrai: a story read this week suggests its scene (only with the switch on).
  useEffect(() => {
    if (me?.flags?.speaking !== true) return
    let ignore = false
    getScenes()
      .then((data) => !ignore && setSceneHint(data?.suggestion ?? null))
      .catch(() => {}) // Without it, Home is as usual.
    return () => {
      ignore = true
    }
  }, [me?.flags?.speaking])

  // The vigil is asked for only once the day's session is done; the server says whether it is evening.
  useEffect(() => {
    if (!session?.completed_today) return
    let ignore = false
    getVigil()
      .then((data) => !ignore && setVigil(data))
      .catch(() => {})
    return () => {
      ignore = true
    }
  }, [session?.completed_today])

  // Et maintenant ?: asked for only once the day's session is done. The dojo is suggested only when its voices
  // exist, which only the browser can see.
  useEffect(() => {
    if (!session?.completed_today) return
    let ignore = false
    loadDojoIndex()
      .then((index) => getSuggestions(Boolean(index)))
      .then((data) => !ignore && setNext(data?.items ?? []))
      .catch(() => !ignore && setNext([])) // Without them, Home is as usual (and the cards waiting for them show).
    return () => {
      ignore = true
    }
  }, [session?.completed_today])

  const putOffVigil = () => {
    saveNotTonight(parisDay())
    setNotTonight(true)
  }

  const dismissNext = (item) => {
    setNext((items) => withoutSuggestion(items, item.id))
    if (item.id === 'vigil') putOffVigil()
    dismissSuggestion(item.id).catch(() => {}) // at worst it comes back on the next visit
  }

  // The vigil card and the scene hint step aside when the ema board carries them: once the session is done, wait for
  // the board's answer before showing them, so a card never appears then vanishes under the learner's thumb.
  const nextSettled = Boolean(session) && (!session.completed_today || next !== null)

  const retained = stats ? (stats.solid_meaning ?? stats.solid ?? 0) : 0

  const putOff = () => {
    saveLater()
    setLater(true)
  }

  return (
    <main className="home">
      <h1 className="visually-hidden">{me ? t('home.hello', { name: me.display_name }) : t('home.helloAlone')}</h1>
      {/* No name until the profile is there, so the account name never flickers into the nickname. */}
      <Shrine
        name={profile ? profile.nickname || profile.display_name : profileFailed ? me?.display_name : undefined}
        corner={
          <a href="#/profil" className="home__avatar" aria-label={t('home.profileLink')}>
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
          banner === sessionExpired() ? (
            <Button variant="paper" size="sm" onClick={() => window.location.reload()}>
              {t('common.reload')}
            </Button>
          ) : banner ? (
            <Button variant="paper" size="sm" onClick={() => setAttempt((n) => n + 1)}>
              {t('common.retry')}
            </Button>
          ) : null
        }
      >
        {banner}
      </Banner>

      {showInvite && (
        <section className="card home__invite" aria-labelledby="invite-title">
          <h2 id="invite-title" className="home__invite-title">
            {t('home.inviteTitle')}
          </h2>
          <p>{t('home.inviteText')}</p>
          <Button variant="primary" block onClick={() => go('/placement')}>
            {t('home.inviteStart')}
          </Button>
          <button type="button" className="link-action home__later" onClick={putOff}>
            {t('home.inviteLater')}
          </button>
        </section>
      )}

      {!showInvite && me && (
        <Button variant="primary" size="lg" block className="home__session" sub={sessionFailed ? t('home.cardsLater') : sessionSummary(session)} onClick={() => go('/session')}>
          {t(session?.completed_today ? 'home.doneToday' : 'home.session')}
        </Button>
      )}

      {/* The omikuji comes with the session, so it sits above every card that loads after it (the vigil, the
          ema board): below them, it was pushed off screen while the learner reached for "Draw". */}
      {!showInvite && session?.completed_today && <Omikuji />}

      {!showInvite && showPlan(night, session) && <NightPlanCard plan={night.plan} />}

      {session && !session.completed_today && session.story?.mystery && <MysteryCard question={session.story.mystery} />}

      {nextSettled && offerVigil(vigil, notTonight) && !hasSuggestion(next, 'vigil') && <VigilCard count={vigil.words.length} onLater={putOffVigil} />}

      {session?.completed_today && next && <NextSteps items={next} onDismiss={dismissNext} />}

      {stats && (
        <section className="card home__progress" aria-label={t('home.week')}>
          <div className="home__solid">
            <span className="home__hanko" lang="ja" aria-hidden="true">
              覚
            </span>
            <div className="home__solid-text">
              <p className="home__solid-line">
                <span>
                  <strong className="home__solid-count">{retained}</strong> {t('words.retained', { n: retained })}
                </span>
                <HelpButton open={help} onToggle={() => setHelp((o) => !o)} controls="home-retained-help" />
              </p>
              <p className="home__solid-more">
                {stats.solid_reading > 0 && <>{t('readings.retainedCount', { n: stats.solid_reading })} · </>}
                {t('common.onTheWay', { n: stats.meaning_learning ?? 0 })}
              </p>
            </div>
          </div>
          <HelpText id="home-retained-help" open={help} />
          {stats.week && <WeekDots days={stats.week.days} done={stats.week.done} goal={stats.week.goal} chime />}
        </section>
      )}

      {me?.flags?.speaking === true && nextSettled && !hasSuggestion(next, 'scene') && <SceneSuggestion suggestion={sceneHint} />}

      {me?.flags?.survival === true && (
        <a href="#/survie" className="home__survival">
          <span className="home__survival-block" aria-hidden="true" />
          <span className="home__survival-text">
            <strong>{t('survival.homeLink')}</strong>
            <span>{t('survival.homeLinkSub')}</span>
          </span>
          <Icon name="chevron-right" size={20} />
        </a>
      )}

      {placementPending && later && (
        <a href="#/placement" className="link-action home__retest">
          {t('home.retest')}
        </a>
      )}
    </main>
  )
}
