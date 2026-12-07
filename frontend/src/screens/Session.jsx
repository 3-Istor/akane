import { lazy, Suspense, useCallback, useEffect, useRef, useState } from 'react'
import { checkReview, claimSessionStart, completeSession, getMe, keptMe as readKeptMe, logLookup, review, startSession } from '../api.js'
import { getKonMistake, getVigil, postKonLesson, postVigilMorning } from '../api.js'
import { getTwinsToday, postTwinRound } from '../api.js'
import { getWritingToday } from '../api.js'
import { readSlot, slotInPhase, slotOpen } from '../lib/writingPath.js'
import { readHomeCache } from '../lib/home.js'
import TwinsRound from '../components/twins/TwinsRound.jsx'
import { isTwinRound } from '../lib/twins.js'
import SessionAtelier, { useSessionAtelier } from '../components/atelier/SessionAtelier.jsx'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import Icon from '../components/Icon.jsx'
import WeekDots from '../components/WeekDots.jsx'
import Art from '../components/Art.jsx'
import KonTrail from '../components/KonTrail.jsx'
import Omikuji from '../components/Omikuji.jsx'
import KonNotebook from '../components/KonNotebook.jsx'
import MusicControl from '../components/MusicControl.jsx'
import SoundToggle from '../components/SoundToggle.jsx'
import TodayTime from '../components/TodayTime.jsx'
import { RATE_SOUNDS, sfx } from '../lib/sfx.js'
import WordFlip from '../components/WordFlip.jsx'
import { isKonMistake } from '../lib/kon.js'
import { useT } from '../i18n/index.js'
import { companionForTheme } from '../lib/universe.js'
import { formatInterval } from '../lib/format.js'
import { errorMessage, offlineReview, sessionExpired } from '../lib/errors.js'
import { normalizeKana, verdictFor } from '../lib/reading.js'
import { playSpoken, readAutoListen, saveAutoListen, stop, wordUrl } from '../lib/audio.js'
import { inkDrop } from '../lib/motion.js'
import { readSessionDone, readSessionSteps, saveSessionDone, saveSessionStep } from '../lib/endstate.js'
import { answeredToday, expectsEnd, progressOf, resumeSession } from '../lib/sessionResume.js'
import SpeedControl from '../components/SpeedControl.jsx'
import {
  answerOnReveal,
  hintFrom,
  isReadingCard,
  isTextEntry,
  prefersTyping,
  preselectAfterHint,
  RATINGS,
  ratingLabel,
  needsCheck,
  reviewExtras,
  sessionFlags,
  solidAnnouncement,
} from '../lib/review.js'
import { announceUnlocked } from '../lib/unlocked.js'
import { go } from '../router.js'
import KanjiSheet from '../components/kanji/KanjiSheet.jsx'
import { flagsOf } from '../lib/labo.js'
import ReviewCard, { canPeek } from './ReviewCard.jsx'
import './Session.css'

// Écrire, le parcours (docs/superpowers/specs/2026-12-06-ecrire-parcours-design.md): the day's writing slot, its own
// chunk, fetched only when there is one today.
const loadWritingSlot = () => import('../components/writing/WritingSlot.jsx')
const WritingSlot = lazy(loadWritingSlot)

const STAMP_IN_MS = 400
const STAMP_HOLD_MS = 900

function reducedMotion() {
  return typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
}

function ReloadButton({ message }) {
  const t = useT()
  if (message !== sessionExpired()) return null
  return (
    <Button variant="paper" size="sm" onClick={() => window.location.reload()}>
      {t('common.reload')}
    </Button>
  )
}

// La veillée (Labo): last night's vigil words, flipped through before the cards.
function WakeUp({ words, onDone }) {
  const t = useT()
  return (
    <section className="session__wake" aria-labelledby="wake-title">
      <h2 id="wake-title" className="session__wake-title">
        <span lang="ja" aria-hidden="true">
          お目覚め
        </span>{' '}
        {t('wake.kicker')}
      </h2>
      <p className="session__wake-text">{t('wake.text', { n: words.length })}</p>
      <WordFlip words={words} doneLabel={t('wake.start')} onDone={onDone} />
      <button type="button" className="link-action" onClick={onDone}>
        {t('wake.skip')}
      </button>
    </section>
  )
}

function StoryCard({ story, onRead, busy }) {
  const t = useT()
  return (
    <section className="card session__story" aria-labelledby="story-title">
      <Art name={companionForTheme(story.theme).art} className="session__teller" decorative />
      <span className="session__kicker">{t('session.storyOfDay')}</span>
      <h2 id="story-title" lang="ja" className="session__story-jp">
        {story.title_jp}
      </h2>
      <p className="session__story-fr">{story.title_fr}</p>
      <Button variant="primary" block onClick={onRead} disabled={busy}>
        <span className="session__inline">
          <Icon name="book" /> {t('session.readStory')}
        </span>
      </Button>
    </section>
  )
}

// Once the first card is painted, at the next quiet moment (2 s at most): never in the way of the card.
function afterFirstCard(fn) {
  const w = globalThis.window
  let idle = null
  let timeout = null
  const frame = requestAnimationFrame(() => {
    if (typeof w?.requestIdleCallback === 'function') idle = w.requestIdleCallback(fn, { timeout: 2000 })
    else timeout = setTimeout(fn, 300)
  })
  return () => {
    cancelAnimationFrame(frame)
    if (idle !== null) w.cancelIdleCallback(idle)
    if (timeout !== null) clearTimeout(timeout)
  }
}

export default function Session() {
  const t = useT()
  const [phase, setPhase] = useState('loading') // loading | failed | cards | end | done
  const [settled, setSettled] = useState(false) // the first card is drawn (or none is coming): the rest may load
  const [cards, setCards] = useState([])
  const [before, setBefore] = useState(0) // cards answered today before this visit: the session resumes after them
  const [story, setStory] = useState(null)
  const [completedToday, setCompletedToday] = useState(false)
  const [index, setIndex] = useState(0)
  const [revealed, setRevealed] = useState(false)
  const [peek, setPeek] = useState(false) // reading shown on the front of the current card
  const [busy, setBusy] = useState(false)
  const [stamped, setStamped] = useState(false)
  const [banner, setBanner] = useState('')
  const [announce, setAnnounce] = useState('')
  const [week, setWeek] = useState(null)
  const [attempt, setAttempt] = useState(0)
  const [typingDefault] = useState(() => prefersTyping()) // fine pointer: the field is shown at once
  const [typing, setTyping] = useState(typingDefault)
  const [answer, setAnswer] = useState(null) // {typed, verdict, confident?, firstTyped?} of the current reading card
  // The learner's /me kept in memory (Home brought it), read before the session's start (a write) drops it; when
  // Home's button started the session early, as it was kept just before.
  const [keptMe] = useState(() => readKeptMe())
  // Features being tested (Labo), off until /api/me says otherwise: the card then works as it always did.
  const [flags, setFlags] = useState(() => (keptMe ? sessionFlags(keptMe) : { golden: false, hint: false }))
  const [kanjiOn, setKanjiOn] = useState(() => (keptMe ? Boolean(flagsOf(keptMe).kanji) : false)) // "Voir le kanji"
  const [kanji, setKanji] = useState(null) // the kanji shown in the sheet over the session
  const [hint, setHint] = useState(null) // {code, firstTyped}: the hint shown before a second try
  const [checking, setChecking] = useState(false) // POST /reviews/check in flight
  const [mood, setMood] = useState(null) // Kon on the path: 'good' | 'again', replayed by `beat`
  const [beat, setBeat] = useState(0)
  const [autoListen, setAutoListen] = useState(readAutoListen) // the word is heard as the card turns
  // Labo tests, decided by the server (each answers empty when switched off): the morning wake-up of
  // la veillée before the cards, and Kon's notebook after the last card.
  const [wake, setWake] = useState(null)
  const [kon, setKon] = useState(null)
  // Les jumeaux (Labo): at most one round a day, after the cards (and Kon's notebook), before the story.
  const [twins, setTwins] = useState(null)
  // Écrire, le parcours: the day's writing slot after the cards, Kon and the twins, before the end; always skippable.
  const [writing, setWriting] = useState(null)
  // Steps after the cards put off or passed in this tab today, not offered again when coming back.
  const [passed] = useState(() => readSessionSteps())
  // L'atelier des composants (Labo): at most one lesson or review round a day, after the twins. The server knows a
  // lesson played or put off ("Pas aujourd'hui"), so coming back never offers it twice.
  const [atelier, closeAtelier] = useSessionAtelier(settled)
  // While loading, the screen is laid out as it will most likely be once the answer comes, so nothing moves:
  // the cards' layout (the sun behind the card, a card-sized sheet), or the calm end when this device knows no
  // card is left today (the day recorded, the writing slot begun, a step after the cards passed, Home's counts at 0).
  const [expectCalm] = useState(() =>
    expectsEnd({ doneWeek: readSessionDone(), slot: readSlot(), steps: passed, home: readHomeCache() }),
  )

  const screenRef = useRef(null)
  const cardRef = useRef(null)
  const inputRef = useRef(null)
  const shownAt = useRef(0)
  const firstDuration = useRef(null) // time to the first answer, kept across a failed attempt
  const timer = useRef(null)
  // {cardId, typed, confident} of the check in flight; cleared when the card turns or changes
  const pendingCheck = useRef(null)

  useEffect(() => {
    let ignore = false
    setPhase('loading')
    // Without a kept /me, the first card waits for the flags too (one shared request with the effect below):
    // "Sûr·e / Je tente" never drops in under a card already shown.
    // The first visit takes the start Home's button sent at `pointerdown` (when fresh); a retry asks again.
    const started = attempt === 0 ? claimSessionStart() : startSession()
    Promise.all([started, keptMe ? null : getMe().catch(() => null)])
      .then(([data, me]) => {
        if (ignore) return
        if (me) {
          setFlags(sessionFlags(me))
          setKanjiOn(flagsOf(me).kanji)
        }
        // The server gives what is left of the day's session: coming back (back, a reload, another device)
        // resumes it, never with a card answered today that FSRS does not want again today.
        const resumed = resumeSession(data, readSessionDone())
        setCards(resumed.cards)
        setBefore(resumed.before)
        setStory(data.story ?? null)
        setCompletedToday(resumed.completedToday)
        setIndex(0)
        setRevealed(false)
        setPeek(false)
        setTyping(typingDefault)
        setAnswer(null)
        setBanner('')
        // Done today (then the story, and back; or on another device): the end of the day's session as it was.
        if (resumed.week) setWeek(resumed.week)
        setPhase(resumed.phase)
      })
      .catch((error) => {
        if (ignore) return
        setBanner(errorMessage(error))
        setPhase('failed')
      })
    return () => {
      ignore = true
    }
  }, [attempt, typingDefault, keptMe])

  useEffect(() => () => clearTimeout(timer.current), [])

  // What comes after the cards (Kon's notebook, the twins, the writing slot, the atelier) and a fresh /me when one was
  // kept are asked for once the first card is drawn, at a quiet moment: the backend answers one request at a time,
  // so asked with the session's start they made the first card wait behind them (0.7 to 2 s in production).
  useEffect(() => {
    if (settled || phase === 'loading' || phase === 'failed') return
    if (phase !== 'cards') {
      setSettled(true)
      return
    }
    return afterFirstCard(() => setSettled(true))
  }, [phase, settled])

  // The learner's test flags. Without them (older backend, offline), both stay off. Without a kept /me the start
  // already asked for it (shared request); with one, a fresh copy comes once the first card is drawn.
  const wantMe = !keptMe || settled // turns true once, so /me is asked once
  useEffect(() => {
    if (!wantMe) return
    let ignore = false
    getMe()
      .then((me) => {
        if (ignore) return
        setFlags(sessionFlags(me))
        setKanjiOn(flagsOf(me).kanji)
      })
      .catch(() => {})
    return () => {
      ignore = true
    }
  }, [wantMe])

  // La veillée's morning wake-up comes before the cards: asked with the start.
  useEffect(() => {
    let ignore = false
    getVigil()
      .then((data) => !ignore && setWake(data?.morning?.length ? data.morning : null))
      .catch(() => {})
    return () => {
      ignore = true
    }
  }, [])

  useEffect(() => {
    if (!settled) return
    let ignore = false
    getKonMistake()
      .then((data) => !ignore && !passed.includes('kon') && setKon(isKonMistake(data?.mistake) ? data.mistake : null))
      .catch(() => {})
    getTwinsToday()
      .then((data) => !ignore && !passed.includes('twins') && setTwins(isTwinRound(data?.round) ? data.round : null))
      .catch(() => {})
    getWritingToday()
      .then((data) => {
        if (ignore || !slotOpen(data)) return
        // Shown only once its chunk is here: offline or a failed load, the session ends as before.
        return loadWritingSlot().then(() => !ignore && setWriting(data))
      })
      .catch(() => {})
    return () => {
      ignore = true
    }
  }, [passed, settled])

  const konDone = () => {
    saveSessionStep('kon')
    setKon(null)
  }

  const twinsDone = () => {
    saveSessionStep('twins')
    setTwins(null)
  }

  const wakeUp = () => {
    setWake(null)
    postVigilMorning().catch(() => {})
  }

  // A new card is on screen: start its clock and give it the focus for the keyboard.
  useEffect(() => {
    if (phase !== 'cards' || wake) return
    shownAt.current = performance.now()
    firstDuration.current = null
    // A reading card with its field: the field has the focus (it takes it when it mounts).
    ;(inputRef.current ?? cardRef.current)?.focus({ preventScroll: true })
  }, [phase, index, wake])

  // Always called from a tap or a key, so the browser lets the word play.
  // sound: what is heard as the card turns when no word is about to play (the word comes first).
  const reveal = useCallback((sound = 'flip') => {
    const slug = cards[index]?.item?.slug
    if (!(autoListen && slug)) sfx(sound)
    if (autoListen && slug) playSpoken(wordUrl(slug))
    pendingCheck.current = null
    setChecking(false)
    setRevealed(true)
    // The card stops being a button; keep the focus inside the screen so 1 to 4 still work.
    screenRef.current?.focus({ preventScroll: true })
  }, [cards, index, autoListen])

  const toggleAutoListen = () => {
    setAutoListen((on) => {
      saveAutoListen(!on)
      if (on) stop()
      return !on
    })
  }

  useEffect(() => () => stop(), [])

  // Shows the reading on the front without turning the card; logged once per card, no effect on the rating.
  const peekReading = () => {
    const current = cards[index]
    if (revealed || peek || isReadingCard(current) || !canPeek(current?.item)) return
    setPeek(true)
    logLookup({ kind: 'reading', item_slug: current.item.slug }, () => setBanner(sessionExpired()))
    cardRef.current?.focus({ preventScroll: true }) // Space or Enter still turns the card
  }

  // The card turned by a tap (or Space) instead of a typed answer. While a check is in flight, the
  // reading being checked is the answer. After a hint, the first try is the answer that was given, and
  // it is also sent as first_typed so the server counts the hint that was shown.
  const revealCard = useCallback(() => {
    const current = cards[index]
    const pending = pendingCheck.current?.cardId === current?.card_id ? pendingCheck.current : null
    if (current && !answer) {
      const given = answerOnReveal(current.item.reading, pending, hint)
      if (given) setAnswer(given)
    }
    reveal()
  }, [cards, index, hint, answer, reveal])

  // Enter in the field (or Sure / Guessing): judge the typed reading, turn the card, preselect a rating.
  // With the hint on, a first try that is not right is checked by the server first: if it names the
  // slip, the card stays on its front for a second try. If the check fails, the card turns as usual.
  // A right reading (same rules as the server) turns at once: no wait, and the word still plays from the tap.
  // The field stays mounted, editable and focused during the check (the phone keyboard stays open);
  // extra submits are ignored until the server answers.
  const submitTyped = useCallback(
    async (typed, { sure = false } = {}) => {
      const current = cards[index]
      if (!current || revealed || pendingCheck.current !== null) return
      const confident = flags.golden ? sure : undefined
      const verdict = verdictFor(typed, current.item.reading)
      if (needsCheck(flags, Boolean(hint), verdict)) {
        pendingCheck.current = { cardId: current.card_id, typed, confident }
        setChecking(true)
        let result = null
        try {
          result = await checkReview(current.card_id, normalizeKana(typed) || typed)
        } catch {
          result = null // network or server trouble: no hint, the usual flow
        }
        // The card was turned (or left) while the server answered: nothing more to do here.
        if (pendingCheck.current?.cardId !== current.card_id) return
        pendingCheck.current = null
        setChecking(false)
        const code = hintFrom(flags, result, false)
        if (code) {
          setHint({ code, firstTyped: typed })
          const input = inputRef.current
          if (input) {
            input.value = ''
            input.focus({ preventScroll: true })
          }
          return
        }
      }
      setAnswer({ typed, verdict, confident, firstTyped: hint?.firstTyped })
      reveal(verdict === 'correct' ? 'ok' : verdict === 'wrong' ? 'ko' : 'flip')
    },
    [cards, index, revealed, reveal, flags, hint],
  )

  const advance = useCallback(
    (from) => {
      clearTimeout(timer.current)
      stop()
      setStamped(false)
      setRevealed(false)
      setPeek(false)
      setTyping(typingDefault)
      setAnswer(null)
      setHint(null)
      pendingCheck.current = null
      setChecking(false)
      setBusy(false)
      if (from + 1 >= cards.length) setPhase('end')
      else setIndex(from + 1)
    },
    [cards.length, typingDefault],
  )

  const rate = useCallback(
    async (rating) => {
      const card = cards[index]
      if (!card) return
      // During the hanko hold, any answer just moves on to the next card.
      if (stamped) {
        advance(index)
        return
      }
      if (busy) return
      setBusy(true)
      sfx(RATE_SOUNDS[rating])
      // Measured at the first attempt: time spent offline before a retry is not thinking time.
      if (firstDuration.current === null) {
        firstDuration.current = Math.max(0, Math.round(performance.now() - shownAt.current))
      }
      const durationMs = firstDuration.current
      try {
        const result = await review(
          card.card_id,
          rating,
          durationMs,
          answer?.typed ? normalizeKana(answer.typed) || answer.typed : undefined,
          reviewExtras(answer),
        )
        setBanner('')
        announceUnlocked(result?.unlocked)
        setMood(rating === 1 ? 'again' : rating >= 3 ? 'good' : null)
        setBeat((n) => n + 1)
        if (result?.became_solid) {
          setAnnounce(solidAnnouncement(card))
          setStamped(true)
          const wait = reducedMotion() ? STAMP_HOLD_MS : STAMP_IN_MS + STAMP_HOLD_MS
          timer.current = setTimeout(() => advance(index), wait)
        } else {
          advance(index)
        }
      } catch (error) {
        // The card stays where it is so the answer can be given again.
        setBanner(errorMessage(error, offlineReview()))
        setBusy(false)
      }
    },
    [cards, index, busy, stamped, advance, answer],
  )

  const finish = async (thenGo) => {
    setBusy(true)
    try {
      const result = await completeSession()
      setBanner('')
      announceUnlocked(result?.unlocked)
      saveSessionDone(result)
      if (thenGo) {
        go(thenGo)
        return
      }
      setWeek(result)
      setPhase('done')
      sfx('done')
    } catch (error) {
      setBanner(errorMessage(error))
    } finally {
      setBusy(false)
    }
  }

  const preselected = revealed ? preselectAfterHint(answer?.verdict, Boolean(answer?.firstTyped)) : null

  const answered = answeredToday(before, cards.length)
  // Maquette UX : après les cartes, au plus 2 étapes par jour, choisies à tour de rôle ; les autres reviennent demain.
  const [hub, setHub] = useState('open') // open | going | skipped
  const steps = [
    kon && { id: 'kon', jp: '帳', name: 'Le cahier de Kon', time: '1 min', drop: () => setKon(null) },
    twins && { id: 'twins', jp: '双', name: 'Les jumeaux', time: '2 min', drop: () => setTwins(null) },
    writing && { id: 'writing', jp: '書', name: 'Écrire un peu', time: `${writing.minutes ?? 5} min`, drop: () => setWriting(null) },
    atelier && { id: 'atelier', jp: '部', name: "L'atelier des composants", time: '3 min', drop: closeAtelier },
  ].filter(Boolean)
  const turn = new Date().getDay() % Math.max(steps.length, 1)
  const chosen = [...steps.slice(turn), ...steps.slice(0, turn)].slice(0, 2)
  const later = steps.filter((x) => !chosen.includes(x))
  const showHub = hub === 'open' && phase === 'end' && answered > 0 && steps.length > 0
  const startSteps = () => {
    later.forEach((x) => x.drop())
    setHub('going')
  }
  const skipSteps = () => {
    steps.forEach((x) => x.drop())
    setHub('skipped')
  }

  const showWake = Boolean(wake) && (phase === 'cards' || phase === 'end')
  const showKon = Boolean(kon) && !showWake && !showHub && phase === 'end' && answered > 0
  const showTwins = Boolean(twins) && !showWake && !showHub && !showKon && phase === 'end'
  const showWriting = Boolean(writing) && !showWake && !showHub && !showKon && !showTwins && slotInPhase(phase)
  const showAtelier = Boolean(atelier) && !showWake && !showHub && !showKon && !showTwins && !showWriting && phase === 'end'
  // A reload during the lesson is a step after the cards: the screen waits for it in the calm layout.
  useEffect(() => {
    if (showAtelier) saveSessionStep('atelier')
  }, [showAtelier])

  const onKeyDown = (event) => {
    if (showWake || phase !== 'cards' || event.altKey || event.ctrlKey || event.metaKey) return
    // Letters, digits and Enter typed in the reading field belong to the field.
    if (isTextEntry(event.target)) return
    // Enter or Space on a speaker button plays it, on the voice's speed or "Écoute automatique" chooses it,
    // instead of rating the card.
    if ((event.key === 'Enter' || event.key === ' ') && event.target.closest?.('.speaker, .speed, .session__auto')) return
    const onCardOrScreen = event.target === event.currentTarget || event.target === cardRef.current
    if (stamped) {
      if (event.key === ' ' || event.key === 'Enter' || /^[1-4]$/.test(event.key)) {
        event.preventDefault()
        advance(index)
      }
      return
    }
    if (!revealed) {
      if (event.key === 'l' || event.key === 'L') {
        event.preventDefault()
        peekReading()
        return
      }
      if ((event.key === ' ' || event.key === 'Enter') && onCardOrScreen) {
        event.preventDefault()
        revealCard()
      }
      return
    }
    if (event.key === 'Enter' && preselected !== null) {
      event.preventDefault()
      if (!event.repeat) rate(preselected)
      return
    }
    const rating = Number(event.key)
    if (rating >= 1 && rating <= 4) {
      event.preventDefault()
      rate(rating)
    }
  }

  const card = cards[index]
  const total = cards.length
  const progress = progressOf(before, index, total)
  const waiting = phase === 'loading' || phase === 'failed'
  const calm = waiting ? expectCalm : phase !== 'cards'

  return (
    <main className={`session${calm ? ' session--calm' : ''}`} ref={screenRef} tabIndex={-1} onKeyDown={onKeyDown}>
      <div className="session__sun" aria-hidden="true" />

      <header className="session__head">
        <a href="#/" className="session__back" aria-label={t('common.backHome')}>
          <Icon name="chevron-left" size={22} />
        </a>
        <div className="session__title">
          <span lang="ja" className="session__title-jp">
            復習
          </span>
          <h1 className="session__title-fr">{t('session.title')}</h1>
        </div>
        {phase === 'cards' && !showWake && (
          <span className="session__count" aria-label={t('session.cardOf', { n: progress.position, total: progress.total })}>
            {progress.position} / {progress.total}
          </span>
        )}
        <MusicControl tone="indigo" />
        <SoundToggle tone="indigo" />
      </header>

      {showWake && <WakeUp words={wake} onDone={wakeUp} />}

      {showHub && (
        <div className="session__stack">
          <div className="session__calm">
            <Art name="kon-correct" className="session__kon" once decorative />
            <p className="session__calm-title">{t('session.allDone')}</p>
            <p className="muted">{t('session.reviewed', { n: answered })}</p>
          </div>
          <section className="card session__hub" aria-labelledby="hub-title">
            <h2 id="hub-title" className="session__hub-title">
              Encore {chosen.length === 1 ? 'une petite chose' : 'deux petites choses'}
            </h2>
            <ol className="session__hub-list">
              {chosen.map((x, i) => (
                <li key={x.id}>
                  <span className="session__hub-n">{i + 1}</span>
                  <span className="session__hub-jp" lang="ja" aria-hidden="true">
                    {x.jp}
                  </span>
                  <span className="session__hub-name">{x.name}</span>
                  <span className="session__hub-time">{x.time}</span>
                </li>
              ))}
            </ol>
            {later.length > 0 && <p className="session__hub-later">Demain : {later.map((x) => x.name.charAt(0).toLowerCase() + x.name.slice(1)).join(', ')}.</p>}
            <Button variant="primary" size="lg" block onClick={startSteps}>
              Commencer
            </Button>
            <button type="button" className="link-action" onClick={skipSteps}>
              Pas aujourd'hui, aller à l'histoire
            </button>
          </section>
        </div>
      )}

      {showKon && (
        <KonNotebook
          mistake={kon}
          judge={(typed, via) => postKonLesson(kon.answer_id, typed, via)}
          doneLabel={t('kon.continue')}
          onDone={konDone}
        />
      )}

      {showTwins && (
        <TwinsRound
          round={twins}
          submit={(answers) => postTwinRound(twins.key, 'session', answers)}
          onDone={twinsDone}
          onLater={twinsDone}
        />
      )}

      {showWriting && (
        <Suspense fallback={<p className="session__calm muted">{t('session.preparing')}</p>}>
          <WritingSlot slot={writing} mode="session" onDone={() => setWriting(null)} />
        </Suspense>
      )}

      {showAtelier && <SessionAtelier round={atelier} onClose={closeAtelier} />}

      {phase === 'cards' && !showWake && (
        <KonTrail total={progress.total} done={progress.done} current={progress.done} label={t('session.trail')} mood={mood} beat={beat} />
      )}

      <Banner action={<ReloadButton message={banner} />}>{banner}</Banner>
      <p className="visually-hidden" aria-live="polite">
        {announce}
      </p>

      {phase === 'loading' && expectCalm && <p className="session__calm session__wait muted">{t('session.preparing')}</p>}

      {/* The cards' boxes from the first frame (Kon's path, the card), so the card comes in without a jump */}
      {phase === 'loading' && !expectCalm && (
        <>
          <div className="session__trail-skeleton" aria-hidden="true" />
          <div className="card session__card-skeleton" aria-busy="true">
            <p className="session__preparing session__wait">{t('session.preparing')}</p>
          </div>
        </>
      )}

      {phase === 'failed' && (
        <div className="session__stack">
          <Button variant="paper" onClick={() => setAttempt((n) => n + 1)}>
            {t('common.retry')}
          </Button>
        </div>
      )}

      {phase === 'cards' && card && !showWake && (
        <>
          <ReviewCard
            key={card.card_id}
            ref={cardRef}
            card={card}
            revealed={revealed}
            onReveal={revealCard}
            stamped={stamped}
            peek={peek}
            onPeek={peekReading}
            typing={typing}
            onStartTyping={() => setTyping(true)}
            onTyped={submitTyped}
            inputRef={inputRef}
            answer={answer}
            askSure={flags.golden}
            hintCode={hint?.code ?? null}
            checking={checking}
            keyboard={typingDefault}
            onKanji={kanjiOn ? (char, word) => setKanji({ char, word }) : null}
          />
          {kanji && <KanjiSheet char={kanji.char} word={kanji.word} from="review" onClose={() => setKanji(null)} />}
          {revealed && (
            <div className="session__ratings" role="group" aria-label={t('session.howDidItGo')}>
              {RATINGS.map((r) => (
                <Button
                  key={r.value}
                  variant={preselected === null ? (r.value === 3 ? 'paper' : 'indigo') : r.value === preselected ? 'primary' : 'indigo'}
                  className={`ink-host${r.value === preselected ? ' session__rating--chosen' : ''}`}
                  onPointerDown={inkDrop}
                  aria-describedby={r.value === preselected ? 'preselect-note' : undefined}
                  sub={formatInterval(card.intervals?.[String(r.value)])}
                  onClick={() => rate(r.value)}
                  // Not `disabled`: the buttons would flash dimmed on every answer; rate() ignores taps in flight.
                  aria-disabled={busy && !stamped ? true : undefined}
                  aria-keyshortcuts={String(r.value)}
                >
                  {ratingLabel(r.value)}
                </Button>
              ))}
              {preselected !== null && (
                <p id="preselect-note" className="session__preselect">
                  {typingDefault ? t('session.enterFor', { label: ratingLabel(preselected) }) : t('session.suggested')}
                </p>
              )}
            </div>
          )}
          {/* The voice's speed on the left, "Écoute automatique" on the right, on one line while it fits */}
          <div className="session__tools">
            <SpeedControl tone="indigo" className="session__speed" />
            <button
              type="button"
              role="switch"
              className={`session__auto${autoListen ? ' session__auto--on' : ''}`}
              aria-checked={autoListen}
              onClick={toggleAutoListen}
            >
              <span className="session__auto-label">{t('session.autoListen')}</span>
              <span className="session__switch" aria-hidden="true" />
            </button>
          </div>
        </>
      )}

      {phase === 'end' && answered === 0 && !showWake && !showTwins && !showWriting && !showAtelier && (
        <div className="session__stack">
          <div className="session__calm">
            <Art name="kon-done" className="session__kon" decorative />
            <p className="session__calm-title">{t('home.nothingDue')}</p>
            <p className="muted">
              {completedToday ? `${t('session.doneToday')} ` : ''}
              {t('session.wordsComeBack')}
            </p>
          </div>
          {story && <StoryCard story={story} onRead={() => go(`/story/${encodeURIComponent(story.slug)}`)} />}
          <a href="#/" className="link-action">
            {t('common.backHome')}
          </a>
        </div>
      )}

      {phase === 'end' && answered > 0 && !showWake && !showKon && !showTwins && !showWriting && !showAtelier && (
        <div className="session__stack">
          <div className="session__calm">
            <Art name="kon-correct" className="session__kon" once decorative />
            <p className="session__calm-title">{t('session.allDone')}</p>
            <p className="muted">{t('session.reviewed', { n: answered })}</p>
          </div>
          {story ? (
            <>
              <StoryCard
                story={story}
                busy={busy}
                onRead={() => finish(`/story/${encodeURIComponent(story.slug)}`)}
              />
              <button type="button" className="link-action" onClick={() => finish()} disabled={busy}>
                {t('session.finishWithoutStory')}
              </button>
            </>
          ) : (
            <Button variant="primary" size="lg" block onClick={() => finish()} disabled={busy}>
              {t('session.finish')}
            </Button>
          )}
        </div>
      )}

      {phase === 'done' && week && !showWriting && (
        <div className="session__stack">
          <div className="session__calm">
            <Art name="kon-done" className="session__kon" decorative />
            <p className="session__calm-title">
              <span lang="ja">お疲れさま</span>
            </p>
            <p className="muted">{t('session.lanternLit')}</p>
          </div>
          <section className="card session__week" aria-labelledby="week-title">
            <h2 id="week-title" className="session__week-title">
              {t('session.saved')}
            </h2>
            <WeekDots days={week.days} done={week.done} goal={week.goal} />
          </section>
          <Omikuji />
          <TodayTime className="session__today" />
          <Button variant="paper" block onClick={() => go('/')}>
            {t('common.backHome')}
          </Button>
        </div>
      )}
    </main>
  )
}
