import { lazy, Suspense, useEffect, useRef, useState } from 'react'
import { dismissSuggestion, seedKept, startSessionEarly, writeCount } from '../api.js'
import { SceneSuggestion } from '../components/SceneSuggestion.jsx'
import Avatar from '../components/Avatar.jsx'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import NextSteps from '../components/NextSteps.jsx'
import Omikuji from '../components/Omikuji.jsx'
import { HelpButton, HelpText } from '../components/RetainedHelp.jsx'
import { whenIdle } from '../components/Art.jsx'
import Shrine from '../components/Shrine.jsx'
import WeekDots from '../components/WeekDots.jsx'
import { errorMessage, sessionExpired } from '../lib/errors.js'
import { adoptServerLanguage, t, useT } from '../i18n/index.js'
import { adoptServerSound } from '../lib/sfx.js'
import { nbsp } from '../lib/lire.js'
import { track } from '../lib/track.js'
import { go } from '../router.js'
import { offerVigil, parisDay, readNotTonight, saveNotTonight } from '../lib/vigil.js'
import { Lantern } from '../components/WeekDots.jsx'
import Icon from '../components/Icon.jsx'
import { announceUnlocked } from '../lib/unlocked.js'
import { NIGHT_FEATURE, blockLabel, planBlocks, showPlan } from '../lib/nightplan.js'
import { hasSuggestion, withoutSuggestion } from '../lib/suggestions.js'
import { loadIndex as loadDojoIndex } from '../lib/dojo.js'
import { prefetchTabs } from '../lib/kept.js'
import { readHomeCache, readLater, saveDojoAudio, saveHomeCache, saveLater, takeHome } from '../lib/home.js'
import { daypart } from '../lib/universe.js'
import './Home.css'
import './Vigil.css'

// Débutants: the gentle offer to tell one's real level, in its own chunk (only an account with little history sees it).
const LevelOffer = lazy(() => import('../components/debut/LevelOffer.jsx'))

// Le calendrier d'Akane (docs/superpowers/specs/2026-12-06-calendrier-design.md): the living session button and the
// backdrop come in one lazy chunk once Home is drawn; the "?" sheet in its own, when asked for.
// Neither is precached: offline (or a chunk gone after a release), Home simply goes without them.
const none = { default: () => null }
const decorChunk = () => import('../components/calendar/Decor.jsx')
const Living = lazy(() => decorChunk().then((m) => ({ default: m.Living }), () => none))
const Backdrop = lazy(() => decorChunk().then((m) => ({ default: m.Backdrop }), () => none))
const CalendarSheet = lazy(() => import('../components/calendar/CalendarSheet.jsx').catch(() => none))

// The almanac tag at the foot of the shrine's picture, one short line: the day's event (「花見 · Hanami」), else its
// sekki (「小雪 · Petite neige」); the kō and the meanings are in the "?" sheet it opens.
function Almanac({ calendar, onOpen }) {
  const t = useT()
  const { event, sekki, ko } = calendar
  const jp = event ? event.jp : sekki.jp
  const name = event ? event.name : `${sekki.name}, ${ko.jp}, ${ko.name}`
  return (
    <button type="button" className="shrine__almanac" onClick={() => onOpen(event?.id ?? 'almanac')} aria-label={t('calendar.more', { name: `${jp}, ${name}` })}>
      <span lang="ja" className="shrine__almanac-jp">
        {jp}
      </span>
      <span className="shrine__almanac-name">{event ? name.split(',')[0] : sekki.name}</span>
      <span className="shrine__almanac-q" aria-hidden="true">
        ?
      </span>
    </button>
  )
}

// What the session button says under its label: the counts of GET /api/home's `session`.
function sessionSummary(session) {
  if (!session) return t('home.looking')
  const { reviews, readings, fresh } = session
  const parts = []
  if (reviews) parts.push(t('count.reviews', { n: reviews }))
  if (readings) parts.push(t('home.readings', { n: readings }))
  if (fresh) parts.push(t('home.newWords', { n: fresh }))
  if (session.story) parts.push(t('home.oneStory'))
  if (parts.length === 0) return t(session.completed_today ? 'home.reviewIfYouLike' : 'home.nothingDue')
  // The label already says the day is done: the summary offers more.
  return session.completed_today ? t('home.moreIfYouLike', { list: parts.join(' · ') }) : parts.join(' · ')
}

// The kana path's button: the new kana and the reviews waiting.
function kanaSummary(kana) {
  const parts = []
  if (kana.fresh) parts.push(t('home.kanaNew', { n: kana.fresh }))
  if (kana.due) parts.push(t('count.reviews', { n: kana.due }))
  return parts.join(' · ')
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

// Maquette UX : le plan de Kon en une ligne (le détail reste dans le carnet).
function NightLine({ plan }) {
  const t = useT()
  const focus = (plan.focus ?? []).slice(0, 4)
  return (
    <a href="#/carnet" className="home__line" data-vt="carnet">
      <span className="home__line-seal" lang="ja" aria-hidden="true">
        備
      </span>
      <span className="home__line-text">
        <strong>{t('night.kicker')}</strong>
        <span>
          En tête : <span lang="ja">{focus.map((f) => f.jp).join('・')}</span>
        </span>
      </span>
      <Icon name="chevron-right" size={20} />
    </a>
  )
}

// Maquette UX : les raccourcis du plan de Kon restent, en petites puces sous sa ligne.
function NightShortcuts({ plan }) {
  const t = useT()
  const blocks = planBlocks(plan)
  if (blocks.length === 0) return null
  return (
    <ul className="home__line-chips">
      {blocks.map((block) => {
        const { key, vars } = blockLabel(block)
        const filled = Object.fromEntries(Object.entries(vars).map(([k, v]) => [k, k === 'what' ? t(v) : v]))
        return (
          <li key={block.id}>
            <a href={block.href} className="home__line-chip" onClick={() => track('night_plan_block', { feature: NIGHT_FEATURE, props: { block: block.id } })}>
              {t(key, filled)}
            </a>
          </li>
        )
      })}
    </ul>
  )
}

// Maquette UX : le mystère replié en une ligne, ouvert d'un toucher.
function MysteryLine({ question }) {
  const t = useT()
  return (
    <details className="home__line home__line--details">
      <summary>
        <span className="home__line-seal" lang="ja" aria-hidden="true">
          謎
        </span>
        <span className="home__line-text">
          <strong>{t('mystery.kicker')}</strong>
          <span>Une question, sa réponse est dans l'histoire</span>
        </span>
        <Icon name="chevron-right" size={20} />
      </summary>
      <p className="home__line-more">{nbsp(question)}</p>
    </details>
  )
}

// Maquette UX : le questionnaire du week-end (samedi, rattrapable le dimanche), deux questions de 1 à 7.
const weekendAsk = () => [0, 6].includes(new Date().getDay())
function WeekendAsk() {
  const [open, setOpen] = useState(false)
  const [a, setA] = useState(0)
  const [b, setB] = useState(0)
  const scale = (value, set, label) => (
    <div className="home__ask-q">
      <p>{label}</p>
      <div className="home__ask-scale" role="radiogroup" aria-label={label}>
        {[1, 2, 3, 4, 5, 6, 7].map((n) => (
          <button key={n} type="button" role="radio" aria-checked={value === n} className={value === n ? 'is-on' : ''} onClick={() => set(n)}>
            {n}
          </button>
        ))}
      </div>
      <p className="home__ask-ends">
        <span>Pas du tout</span>
        <span>Tout à fait</span>
      </p>
    </div>
  )
  return (
    <section className="card home__ask" aria-labelledby="ask-title">
      <div className="home__line-head">
        <span className="home__line-seal" lang="ja" aria-hidden="true">
          問
        </span>
        <h2 id="ask-title" className="home__ask-title">
          Ta semaine avec Akane
        </h2>
      </div>
      <p className="home__ask-intro">Deux questions, trente secondes. Tu peux répondre jusqu'à dimanche soir.</p>
      {!open && (
        <div className="home__ask-actions">
          <Button variant="paper" size="sm" onClick={() => setOpen(true)}>
            Répondre
          </Button>
          <button type="button" className="link-action">
            Pas cette semaine
          </button>
        </div>
      )}
      {open && scale(a, setA, 'Akane fait ce dont j\'ai besoin.')}
      {open && scale(b, setB, 'Akane est facile à utiliser.')}
      {open && <div className="home__ask-actions">
        <Button variant="primary" size="sm" disabled={!a || !b}>
          Envoyer
        </Button>
        <button type="button" className="link-action">
          Pas cette semaine
        </button>
      </div>}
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
function NightPlanCard({ plan, carnet }) {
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
      {carnet && (
        <a href="#/carnet" className="home__night-carnet" data-vt="carnet">
          <span className="home__night-carnet-seal" lang="ja" aria-hidden="true">
            帳
          </span>
          <span>{t('home.carnetLink')}</span>
          <Icon name="chevron-right" size={20} />
        </a>
      )}
      <p className="home__night-note">
        {t('night.note')}{' '}
        <a href="#/moi/experiences" className="home__night-labo">
          {t('night.noteLink')}
        </a>
      </p>
    </section>
  )
}

// Home in one piece (docs/superpowers/specs/2026-12-05-fluidite-design.md): GET /api/home brings every block, sent
// by index.html before the app's code arrives (lib/home.js). The last answer kept on the device draws Home at once,
// then the fresh one updates it in place; an answer of another day shows only the shrine and the session button
// until the fresh one comes, then every block appears at once below it, so nothing already shown moves.
export default function Home() {
  const t = useT()
  const [cached] = useState(() => readHomeCache())
  const [home, setHome] = useState(() => (cached?.sameDay ? cached.data : null))
  const [later, setLater] = useState(readLater)
  const [banner, setBanner] = useState('')
  const [attempt, setAttempt] = useState(0)
  const [help, setHelp] = useState(false)
  const [notTonight, setNotTonight] = useState(() => readNotTonight(parisDay()))
  const [decorReady, setDecorReady] = useState(false)
  const [sheet, setSheet] = useState(null)

  useEffect(() => {
    let ignore = false
    const since = writeCount()
    takeHome()
      .then((data) => {
        if (ignore) return
        // The profile's language and sound setting, as GET /api/me applies them.
        adoptServerSound(adoptServerLanguage(data.me))
        announceUnlocked(data.unlocked)
        saveHomeCache({ ...data, unlocked: [] })
        // The account came with Home: Lire and Pratiquer read it from there.
        seedKept('/me', data.me, since)
        setHome(data)
        setBanner('')
      })
      .catch((error) => !ignore && setBanner(errorMessage(error)))
    return () => {
      ignore = true
    }
  }, [attempt])

  // Once Home rests, the data of the other tabs (lib/kept.js): a tab then opens with its data inside the move.
  useEffect(() => {
    let cancel = () => {}
    const timer = window.setTimeout(() => {
      cancel = whenIdle(() => prefetchTabs(), 3000)
    }, 1500)
    return () => {
      window.clearTimeout(timer)
      cancel()
    }
  }, [])

  // The calendar's decor, once Home is drawn and the main thread rests: never on the way of the first paint.
  useEffect(() => {
    let cancel = () => {}
    const timer = window.setTimeout(() => {
      cancel = whenIdle(() => setDecorReady(true), 2000)
    }, 600)
    return () => {
      window.clearTimeout(timer)
      cancel()
    }
  }, [])

  // Et maintenant ? suggests the ear dojo only when its voices exist, which only the browser can see: what it found
  // is kept for the next GET /api/home.
  useEffect(() => {
    // Asked once Home is drawn, out of the way of its request.
    const timer = window.setTimeout(() => loadDojoIndex().then((index) => saveDojoAudio(Boolean(index))), 2000)
    return () => window.clearTimeout(timer)
  }, [])

  // While the fresh answer is on its way after a day change, the shrine keeps yesterday's name and avatar.
  const shell = home ?? cached?.data ?? null
  const me = home?.me ?? null
  const profile = shell?.profile ?? null
  const session = home?.session ?? null
  const placementPending = me !== null && !me.placement_done
  const showInvite = placementPending && !later
  const next = home?.next ?? null
  const vigil = home?.vigil ?? null

  const putOffVigil = () => {
    saveNotTonight(parisDay())
    setNotTonight(true)
  }

  const dismissNext = (item) => {
    setHome((h) => {
      const changed = { ...h, next: withoutSuggestion(h?.next, item.id) }
      saveHomeCache({ ...changed, unlocked: [] })
      return changed
    })
    if (item.id === 'vigil') putOffVigil()
    dismissSuggestion(item.id).catch(() => {}) // at worst it comes back on the next visit
  }

  const putOff = () => {
    saveLater()
    setLater(true)
    setAttempt((n) => n + 1) // the session starts now: the fresh answer carries it
  }

  // Le chemin des kana: while the hiragana are not all read, the day's session is the kana's.
  const kana = home?.kana ?? null
  const kanaDay = Boolean(kana && !kana.hiragana_done)
  // The kana first while there are some to learn or review today; then the day's words, as for everyone.
  const kanaFirst = kanaDay && (kana.due > 0 || kana.fresh > 0)
  const [offerGone, setOfferGone] = useState(false)
  const calendar = home?.calendar ?? null
  const decorEvent = calendar?.decor ? calendar.event : null
  const part = daypart()
  const retained = home?.retained?.words ?? 0
  const sessionFailed = Boolean(banner) && !session

  return (
    <main className="home" aria-busy={home ? undefined : 'true'}>
      <h1 className="visually-hidden">{me ? t('home.hello', { name: me.display_name }) : t('home.helloAlone')}</h1>
      <Shrine
        world={me?.flags?.monde === true ? (session?.completed_today ? 'open' : 'locked') : 'off'}
        name={profile ? profile.nickname || profile.display_name : undefined}
        greeting={decorEvent?.greeting}
        props={decorEvent?.id}
        almanac={calendar && <Almanac calendar={calendar} onOpen={setSheet} />}
        corner={
          <a href="#/profil" className="home__avatar" aria-label={t('home.profileLink')}>
            <Avatar
              size={40}
              character={profile?.character}
              bandana={profile?.bandana}
              hex={profile?.bandana_hex}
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

      {/* Drawn at once, at its final size, before anything is known: the blocks come below it, so it never moves. */}
      {!showInvite && (
        <Button
          variant="primary"
          size="lg"
          block
          className="home__session"
          sub={sessionFailed ? t('home.cardsLater') : kanaFirst && !session?.completed_today ? kanaSummary(kana) : sessionSummary(session)}
          onClick={() => go(kanaFirst ? '/kana' : '/session')}
          // The day's session is asked for as the finger lands: its answer travels while the screen slides in.
          onPointerDown={kanaFirst ? undefined : () => startSessionEarly()}
          decor={
            decorReady &&
            calendar && (
              <Suspense fallback={null}>
                <Living calendar={calendar} part={part} done={Boolean(session?.completed_today)} day={calendar.day} />
              </Suspense>
            )
          }
        >
          {t(session?.completed_today ? 'home.doneToday' : kanaFirst ? 'home.kanaSession' : 'home.session')}
        </Button>
      )}

      {!showInvite && kana && (kanaDay || kana.due > 0 || kana.fresh > 0) && (
        <p className="home__kana">
          {kanaDay ? (
            t('home.kanaRows', { n: kana.hira.rows_done, total: kana.hira.rows })
          ) : (
            <a href="#/kana" className="link-action">
              {t('home.kanaKata')}
            </a>
          )}
        </p>
      )}

      {/* The omikuji comes with the session, right under its button, above the other cards. */}
      {!showInvite && session?.completed_today && <Omikuji />}

      {/* Maquette UX : avant la séance, une seule ligne par chose, sous le bouton. */}
      {!showInvite && (showPlan(home?.night, session) || (session && !session.completed_today && session.story?.mystery)) && (
        <section className="card home__lines" aria-label="Pour ta séance">
          {showPlan(home?.night, session) && <NightLine plan={home.night.plan} />}
          {showPlan(home?.night, session) && <NightShortcuts plan={home.night.plan} />}
          {session && !session.completed_today && session.story?.mystery && <MysteryLine question={session.story.mystery} />}
        </section>
      )}

      {home && offerVigil(vigil, notTonight) && !hasSuggestion(next, 'vigil') && <VigilCard count={vigil.words.length} onLater={putOffVigil} />}

      {/* Le petit plus de Kon: after the day's session, never instead, until a first answer today. */}
      {false && session?.completed_today && me?.flags?.kon_extra !== false && home?.night?.plan && home.night.extra_answers_today === 0 && (
        <a href="#/carnet/plus" className="home__survival home__extra" data-vt="kon-extra">
          <span className="home__extra-seal" lang="ja" aria-hidden="true">
            足
          </span>
          <span className="home__survival-text">
            <strong>{t('extra.title')}</strong>
            <span>{t('extra.home.sub')}</span>
          </span>
          <Icon name="chevron-right" size={20} />
        </a>
      )}

      {session?.completed_today && next && (
        <NextSteps
          items={[
            ...(me?.flags?.kon_extra !== false && home?.night?.plan && home.night.extra_answers_today === 0
              ? [{ id: 'kon_extra', kind: 'useful', href: '#/carnet/plus' }]
              : []),
            ...next,
          ].slice(0, 2)}
          onDismiss={dismissNext}
        />
      )}

      {session?.completed_today && weekendAsk() && <WeekendAsk />}

      {/* Le monde: opens once the day's session is done (the server says so too). */}
      {session?.completed_today && me?.flags?.monde === true && (
        <a href="#/monde" className="home__survival home__monde">
          <span className="home__monde-torii" aria-hidden="true" />
          <span className="home__survival-text">
            <strong>{t('monde.homeLink')}</strong>
            <span>{t('monde.homeLinkSub')}</span>
          </span>
          <Icon name="chevron-right" size={20} />
        </a>
      )}

      {home && (
        <section className="card home__progress home__progress--compact" aria-label={t('home.week')}>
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
                {home.retained.readings > 0 && <>{t('readings.retainedCount', { n: home.retained.readings })} · </>}
                {t('common.onTheWay', { n: home.retained.words_on_way ?? 0 })}
              </p>
            </div>
          </div>
          <HelpText id="home-retained-help" open={help} />
          {home.week && <WeekDots days={home.week.days} done={home.week.done} goal={home.week.goal} chime />}
        </section>
      )}

      {/* Maquette UX : la scène passe dans « Et maintenant ? », l'expédition dans Pratiquer. */}

      {false && (
        <a href="#/survie" className="home__survival">
          <span className="home__survival-block" aria-hidden="true" />
          <span className="home__survival-text">
            <strong>{t('home.survivalLink')}</strong>
            <span>{t('home.survivalLinkSub')}</span>
          </span>
          <Icon name="chevron-right" size={20} />
        </a>
      )}

      {/* Last of the cards: its lazy chunk comes after Home is drawn and never pushes another one down (CLS 0). */}
      {me?.level_offer && !offerGone && (
        <Suspense fallback={null}>
          <LevelOffer onAnswered={() => setOfferGone(true)} />
        </Suspense>
      )}

      {decorReady && calendar && (
        <Suspense fallback={null}>
          <Backdrop calendar={calendar} part={part} />
        </Suspense>
      )}

      {sheet && (
        <Suspense fallback={null}>
          <CalendarSheet entry={sheet} today={calendar} onClose={() => setSheet(null)} />
        </Suspense>
      )}

      {placementPending && later && (
        <a href="#/placement" className="link-action home__retest">
          {t('home.retest')}
        </a>
      )}

      {/* Les nouveautés: the last line of Home, so it never moves anything; gone once the screen is opened. */}
      {me?.news_unseen > 0 && (
        <a href="#/nouveautes" className="home__news" data-vt="news">
          {/* A vermilion dot, not a kanji: a glyph of another font slice would cost a download on Home. */}
          <span className="home__news-dot" aria-hidden="true" />
          {t('home.newsTag', { n: me.news_unseen })}
        </a>
      )}
    </main>
  )
}
