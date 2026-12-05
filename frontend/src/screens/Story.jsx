import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react'
import { finishStory, getStory, logLookup, postStoryAnswers } from '../api.js'
import { announceUnlocked } from '../lib/unlocked.js'
import Banner from '../components/Banner.jsx'
import Art from '../components/Art.jsx'
import Button from '../components/Button.jsx'
import { getLanguage, t, useT } from '../i18n/index.js'
import { companionForTheme, storyScene, themeLabel } from '../lib/universe.js'
import Icon from '../components/Icon.jsx'
import Kana from '../components/Kana.jsx'
import MusicControl from '../components/MusicControl.jsx'
import SoundToggle from '../components/SoundToggle.jsx'
import TodayTime from '../components/TodayTime.jsx'
import { FadeHint, MysteryBand, MysteryNote, MysteryRecap, PretestCard, QuizCard, QuizResult } from '../components/story/Lire.jsx'
import { useAudioState } from '../components/SpeakerButton.jsx'
import ListenWord, { useWordIndex } from '../components/ListenWord.jsx'
import { pause, play, resume, sentenceSegments, sentenceUrl, stop, storySentences } from '../lib/audio.js'
import { errorMessage, sessionExpired } from '../lib/errors.js'
import { placePopover } from '../lib/popover.js'
import { kanjiIn } from '../lib/kanji.js'
import KanjiSheet, { KanjiButtons, useKanjiFlag } from '../components/kanji/KanjiSheet.jsx'
import { useWritingFlag } from '../components/writing/MissedKanji.jsx'
import { fadeByIndex, huntIndexes, isGone, rangeSet, sentenceRange } from '../lib/lire.js'
import { firstLookup, glossTab, lookedUpWords, lookupBody, sentencePlayButtons, glossSentence, wordClick } from '../lib/reader.js'
import { track } from '../lib/track.js'
import { go } from '../router.js'
import { StorySceneLink } from './Scenes.jsx'
import './Story.css'

// v2: furigana everywhere is now off by default, so an earlier "on" is forgotten once.
const FURIGANA_KEY = 'akane.furigana.v2'
const GLOSS_ID = 'story-gloss'
const HOVER_LOOKUP_MS = 600 // a mouse passing over a word is not a lookup
const MYSTERY_DWELL_MS = 2500 // the answer's sentence stays this long in the upper screen: found
const FLASH_MS = 2600 // a sentence pointed to by the quiz stays lit this long

function readFurigana() {
  try {
    return window.localStorage.getItem(FURIGANA_KEY) === '1'
  } catch {
    return false
  }
}

function hasFinePointer() {
  return typeof window !== 'undefined' && Boolean(window.matchMedia?.('(hover: hover) and (pointer: fine)').matches)
}

function isFocusVisible(element) {
  try {
    return element.matches(':focus-visible')
  } catch {
    return true
  }
}

function readerHint(fine, furigana, listening) {
  if (listening) return t(fine ? 'story.hintListenFine' : 'story.hintListenTouch')
  if (furigana) return t(fine ? 'story.hintFuriganaFine' : 'story.hintFuriganaTouch')
  return t(fine ? 'story.hintFine' : 'story.hintTouch')
}

function saveFurigana(on) {
  try {
    window.localStorage.setItem(FURIGANA_KEY, on ? '1' : '0')
  } catch {
    // Private mode: the choice lasts until the page is reloaded.
  }
}

// The reading page sits on paper, not indigo: the body takes the paper ground while it is open.
function usePaperGround() {
  useEffect(() => {
    document.body.classList.add('paper-ground')
    window.scrollTo(0, 0) // coming from a long list, start at the title
    return () => document.body.classList.remove('paper-ground')
  }, [])
}

// The band of the page that the gloss must leave readable: the sentence of the word (viewport pixels).
function sentenceBand(text, range) {
  if (!text || !range) return null
  let top = Infinity
  let bottom = -Infinity
  for (const node of text.querySelectorAll('[data-seg]')) {
    const i = Number(node.dataset.seg)
    if (i < range[0] || i > range[1]) continue
    for (const rect of node.getClientRects()) {
      if (!rect.height) continue
      top = Math.min(top, rect.top)
      bottom = Math.max(bottom, rect.bottom)
    }
  }
  return Number.isFinite(top) ? { top, bottom } : null
}

// A word's full gloss, placed under (or above) its sentence so the line being read stays in sight.
// It goes away as quickly as it came: its x, a tap on it (outside its buttons), a tap anywhere else,
// the same word again, or Escape.
function Gloss({ gloss, popRef, onKanji, onClose }) {
  const t = useT()
  const { segment, place } = gloss
  const chars = onKanji ? kanjiIn(segment.t) : []
  return (
    <div
      ref={popRef}
      id={GLOSS_ID}
      role="group"
      aria-label={segment.t}
      className={`gloss${place ? ' gloss--placed' : ''}${place?.above ? ' gloss--above' : ''}`}
      style={place ? { left: place.left, top: place.top } : undefined}
      onClick={(event) => {
        if (!event.target.closest?.('button')) onClose()
      }}
    >
      <button type="button" className="gloss__close" aria-label={t('story.glossClose')} onClick={onClose}>
        <Icon name="close" size={16} strokeWidth={2.6} />
      </button>
      <div className="gloss__head">
        <p lang="ja" className="gloss__jp">
          {segment.t}
        </p>
        <ListenWord slug={segment.s} word={segment.t} className="gloss__listen" />
      </div>
      {segment.r && segment.r !== segment.t && (
        <p lang="ja" className="gloss__reading">
          {segment.r}
        </p>
      )}
      <p className="gloss__fr">{segment.g}</p>
      {chars.length > 0 && <KanjiButtons chars={chars} onOpen={onKanji} className="gloss__kanji" />}
    </div>
  )
}

function LookedUpWords({ words, unchecked, onToggle }) {
  const t = useT()
  if (words.length === 0) return <p className="story__none">{t('story.noWords')}</p>
  return (
    <fieldset className="story__words">
      <legend className="story__words-title">{t('story.lookedUp')}</legend>
      {words.map((word) => (
        <label key={word.slug} className="story__word">
          <input type="checkbox" checked={!unchecked.has(word.slug)} onChange={() => onToggle(word.slug)} />
          <span className="story__word-text">
            <span className="story__word-jp" lang="ja">
              {word.jp}
              {word.reading && word.reading !== word.jp && (
                <span className="story__word-reading"> {word.reading}</span>
              )}
            </span>
            {word.gloss && <span className="story__word-gloss">{word.gloss}</span>}
          </span>
        </label>
      ))}
    </fieldset>
  )
}

function reducedMotion() {
  return Boolean(window.matchMedia?.('(prefers-reduced-motion: reduce)').matches)
}

// Brings the sentence being read into view, only when it is hidden behind the bar or below the screen.
function followSentence(text) {
  const first = text?.querySelector('.kana__speaking')
  if (!first) return
  const nodes = text.querySelectorAll('.kana__speaking')
  const top = first.getBoundingClientRect().top
  const bottom = nodes[nodes.length - 1].getBoundingClientRect().bottom
  const height = window.innerHeight
  if (top >= 96 && bottom <= height - 48) return
  window.scrollBy({ top: top - height * 0.35, behavior: reducedMotion() ? 'auto' : 'smooth' })
}

// "Listen to the story": plays the sentences in order; while listening, a bar stays at the top.
function ListenBar({ listening, paused, current, total, onStart, onPause, onResume, onStop }) {
  const t = useT()
  if (!listening) {
    return (
      <button type="button" className="story__listen" onClick={onStart}>
        <Icon name="speaker" size={22} />
        {t('story.listen')}
      </button>
    )
  }
  return (
    <div className="story__listenbar" role="group" aria-label={t('story.listenGroup')}>
      <button
        type="button"
        className="story__listen story__listen--on"
        onClick={paused ? onResume : onPause}
        aria-label={t(paused ? 'story.resumeLabel' : 'story.pauseLabel')}
      >
        <Icon name={paused ? 'play' : 'pause'} size={22} />
        {t(paused ? 'story.resume' : 'story.pause')}
      </button>
      <span className="story__listen-count" aria-live="polite">
        {t('story.sentence', { n: current + 1, total })}
      </span>
      <button type="button" className="story__listen-stop" onClick={onStop}>
        {t('story.stop')}
      </button>
    </div>
  )
}

// The small play button at the end of each sentence: hears just that sentence (or, while the whole
// story is heard, goes on from there). Words keep their own tap for the gloss.
function SentencePlay({ n, on, onPlay }) {
  const t = useT()
  return (
    <button
      type="button"
      className={`story__say${on ? ' story__say--on' : ''}`}
      lang={getLanguage()}
      aria-label={t('story.playSentence', { n: n + 1 })}
      onClick={(event) => {
        event.stopPropagation()
        onPlay(n)
      }}
    >
      <Icon name="play" size={13} strokeWidth={0} className="story__say-icon" />
    </button>
  )
}

function Translation({ text }) {
  return (
    <div className="story__translation" id="story-translation">
      {text.split('\n').filter(Boolean).map((line, i) => (
        <p key={i}>{line}</p>
      ))}
    </div>
  )
}

export default function Story({ slug }) {
  const t = useT()
  usePaperGround()
  const [story, setStory] = useState(null)
  const [phase, setPhase] = useState('loading') // loading | missing | failed | pretest | reading | quiz | finished
  const [banner, setBanner] = useState('')
  const [attempt, setAttempt] = useState(0)
  const [furigana, setFurigana] = useState(readFurigana)
  const [gloss, setGloss] = useState(null) // {index, segment, anchor, place}
  const kanjiOn = useKanjiFlag() // switch `kanji`: "Voir le kanji" in the gloss
  useWordIndex() // loaded before the first gloss, so its 🔊 is there when it opens
  const writingOn = useWritingFlag() // switch `writing`: "Écrire une phrase de l'histoire" at the end
  const [kanji, setKanji] = useState(null) // {char, anchor}: the kanji shown in the sheet over the story
  const [tapReading, setTapReading] = useState(-1) // word whose furigana a tap revealed
  const [hoverIndex, setHoverIndex] = useState(-1)
  const [focusIndex, setFocusIndex] = useState(-1)
  const [looked, setLooked] = useState(() => new Set()) // segment indexes looked up (reading or meaning)
  const [unchecked, setUnchecked] = useState(() => new Set()) // slugs not to add at the end
  const [showTranslation, setShowTranslation] = useState(false)
  const [busy, setBusy] = useState(false)
  const [added, setAdded] = useState(0)
  const [finishError, setFinishError] = useState('')
  const [sentences, setSentences] = useState(null) // [[segStart, segEnd, "NN"]] or null: no audio
  const [listening, setListening] = useState(false)
  const [sentence, setSentence] = useState(-1) // sentence being heard
  const [solo, setSolo] = useState(-1) // one sentence heard from its own play button, outside "listen"
  const audio = useAudioState()
  const [mysteryFound, setMysteryFound] = useState(false)
  const [quizChoices, setQuizChoices] = useState(null) // the quiz's answers, once done
  const [flash, setFlash] = useState(null) // [start, end] of a sentence pointed to by the quiz

  const textRef = useRef(null)
  const popRef = useRef(null)
  const doneRef = useRef(null)
  const seenRef = useRef(new Set()) // lookups already logged in this opening of the story
  const hoverTimer = useRef(null)
  const fine = useMemo(hasFinePointer, [])
  const failures = useRef(0) // files that would not play in a row

  // The sentence index is fetched once, the first time a story opens; a story without audio has no button.
  useEffect(() => {
    let ignore = false
    setSentences(null)
    storySentences(slug)
      .then((list) => {
        if (!ignore) setSentences(list)
      })
      .catch(() => {})
    return () => {
      ignore = true
    }
  }, [slug])

  const stopListening = useCallback(() => {
    stop()
    setListening(false)
    setSentence(-1)
    setSolo(-1)
  }, [])

  useEffect(() => stopListening, [slug, stopListening])

  // Plays sentence i, then the next ones. Called from a tap, then from the end of the previous file.
  const playSentence = useCallback(
    (i) => {
      if (!sentences || i < 0 || i >= sentences.length) {
        stopListening()
        return
      }
      setSentence(i)
      play(sentenceUrl(slug, sentences[i][2]), {
        onEnd: () => {
          failures.current = 0
          playSentence(i + 1)
        },
        onError: () => {
          failures.current += 1
          if (failures.current >= 2) {
            stopListening()
            setBanner(t('story.audioFails'))
          } else playSentence(i + 1)
        },
      })
    },
    [sentences, slug, stopListening],
  )

  const startListening = () => {
    setGloss(null)
    setTapReading(-1)
    setHoverIndex(-1)
    setSolo(-1)
    failures.current = 0
    setListening(true)
    playSentence(sentence >= 0 ? sentence : solo >= 0 ? solo : 0)
  }

  // A sentence's own play button: while the story is heard, the reading goes on from there;
  // otherwise only that sentence is heard, lit as it plays.
  const playOne = (i) => {
    if (!sentences?.[i]) return
    failures.current = 0
    if (listening) {
      playSentence(i)
      return
    }
    setSolo(i)
    play(sentenceUrl(slug, sentences[i][2]), {
      onEnd: () => setSolo((current) => (current === i ? -1 : current)),
      onError: () => {
        setSolo((current) => (current === i ? -1 : current))
        setBanner(t('story.audioFails'))
      },
    })
  }

  const heard = listening ? sentence : solo
  const speaking = useMemo(
    () => (heard >= 0 ? sentenceSegments(sentences?.[heard]) : listening ? new Set() : undefined),
    [listening, sentences, heard],
  )

  useEffect(() => {
    if (listening && sentence >= 0) followSentence(textRef.current)
  }, [listening, sentence])

  useEffect(() => {
    let ignore = false
    setPhase('loading')
    setGloss(null)
    setTapReading(-1)
    setShowTranslation(false)
    seenRef.current = new Set()
    setLooked(new Set())
    setUnchecked(new Set())
    getStory(slug)
      .then((data) => {
        if (ignore) return
        setStory(data)
        setBanner('')
        setMysteryFound(false)
        setQuizChoices(null)
        setFlash(null)
        setPhase(data.pretest?.length ? 'pretest' : 'reading')
      })
      .catch((error) => {
        if (ignore) return
        if (error?.status === 404) {
          setPhase('missing')
          return
        }
        setBanner(errorMessage(error))
        setPhase('failed')
      })
    return () => {
      ignore = true
    }
  }, [slug, attempt])

  useEffect(() => () => clearTimeout(hoverTimer.current), [])

  // Logged once per word and kind for this opening; the request never holds the reader up.
  const record = (kind, index, segment) => {
    if (!firstLookup(seenRef.current, kind, index)) return
    setLooked((current) => (current.has(index) ? current : new Set(current).add(index)))
    logLookup(lookupBody(kind, slug, index, segment), () => setBanner(sessionExpired()))
  }

  const openGloss = (index, segment, anchor) => {
    setGloss({ index, segment, anchor, place: null })
    record('meaning', index, segment)
  }

  // Lire mieux. Furigana of a retained word stay hidden even with "Furigana" on, until a tap shows them.
  const fade = useMemo(() => fadeByIndex(story?.segments, story?.fade), [story])
  const hunt = useMemo(() => huntIndexes(story?.segments, story?.pretest), [story])
  const hiddenReading = (index) => !furigana || isGone(fade, index)
  const peek = (index, segment) => {
    if (furigana && isGone(fade, index)) track('furigana_peek', { feature: 'furigana_fade', props: { word: segment.s } })
  }
  const readingLookup = (index, segment) => {
    if (seenRef.current.has(`reading:${index}`)) return
    peek(index, segment)
    record('reading', index, segment)
  }

  // A tap, a click or Enter on a word opens its gloss, whether the story is being heard or not, and
  // never touches the audio (lib/reader.js wordClick); each sentence has its own play button.
  const words = {
    onClick: wordClick({
      current: () => ({ reading: tapReading, gloss: gloss?.index ?? -1 }),
      apply: ({ state, opened }, { index, segment, anchor }) => {
        setTapReading(state.reading)
        if (state.gloss === -1) setGloss(null)
        else if (opened === 'meaning') openGloss(index, segment, anchor)
        if (state.reading === index && segment.r && hiddenReading(index)) readingLookup(index, segment)
      },
    }),
    onPointerEnter: (segment, event, index) => {
      if (event.pointerType !== 'mouse') return
      setHoverIndex(index)
      clearTimeout(hoverTimer.current)
      if (segment.r && hiddenReading(index)) hoverTimer.current = setTimeout(() => readingLookup(index, segment), HOVER_LOOKUP_MS)
    },
    onPointerLeave: (segment, event, index) => {
      if (event.pointerType !== 'mouse') return
      clearTimeout(hoverTimer.current)
      setHoverIndex((current) => (current === index ? -1 : current))
    },
    onFocus: (segment, event, index) => {
      if (!isFocusVisible(event.currentTarget)) return // a tap or a click also focuses: only the keyboard counts
      setFocusIndex(index)
      if (segment.r && hiddenReading(index)) readingLookup(index, segment)
    },
    onBlur: (segment, event, index) => {
      setFocusIndex((current) => (current === index ? -1 : current))
    },
  }

  const revealed = useMemo(() => new Set([tapReading, hoverIndex, focusIndex].filter((i) => i >= 0)), [
    tapReading,
    hoverIndex,
    focusIndex,
  ])
  const lookedWords = useMemo(() => lookedUpWords(story?.segments, looked, story?.words), [story, looked])
  const chosen = lookedWords.filter((w) => !unchecked.has(w.slug)).map((w) => w.slug)

  const toggleWord = (wordSlug) => {
    setUnchecked((current) => {
      const next = new Set(current)
      if (next.has(wordSlug)) next.delete(wordSlug)
      else next.add(wordSlug)
      return next
    })
  }

  // Once the popover is in the page, measure it and anchor it next to the word.
  useLayoutEffect(() => {
    if (!gloss || gloss.place || !textRef.current || !popRef.current) return
    const pop = popRef.current.getBoundingClientRect()
    const avoid = sentenceBand(textRef.current, glossSentence(gloss.index, sentences, story?.segments))
    const place = placePopover(gloss.anchor.getBoundingClientRect(), textRef.current.getBoundingClientRect(), pop.width, {
      flipBelow: window.innerHeight - 8,
      popHeight: pop.height,
      avoid,
    })
    setGloss((current) => (current && current.index === gloss.index ? { ...current, place } : current))
  }, [gloss, sentences, story])

  // Outside tap, Escape or a resize closes the gloss and hides a tapped word's furigana.
  const open = Boolean(gloss) || tapReading >= 0
  useEffect(() => {
    if (!open) return
    const onPointerDown = (event) => {
      if (popRef.current?.contains(event.target)) return
      if (event.target.closest?.('.kana__word')) return // the word's own click switches or closes it
      setGloss(null)
      setTapReading(-1)
    }
    const onKeyDown = (event) => {
      if (event.key === 'Tab') {
        // Keyboard path to "Voir le kanji": the gloss's buttons come right after its word.
        const buttons = [...(popRef.current?.querySelectorAll('button') ?? [])]
        const active = document.activeElement
        const at = gloss?.anchor && active === gloss.anchor ? 'anchor' : buttons.indexOf(active) >= 0 ? buttons.indexOf(active) : null
        const move = glossTab(at, buttons.length, event.shiftKey)
        if (move === 'first' || move === 'anchor') {
          event.preventDefault()
          ;(move === 'first' ? buttons[0] : gloss.anchor).focus()
        } else if (move === 'after') {
          gloss.anchor.focus({ preventScroll: true }) // the browser's Tab then moves on from the word
        }
        return
      }
      if (event.key !== 'Escape') return
      gloss?.anchor?.focus({ preventScroll: true })
      setGloss(null)
      setTapReading(-1)
    }
    // Mobile browsers fire resize when the address bar hides on scroll: only a width change moves the words.
    const width = window.innerWidth
    const onResize = () => {
      if (window.innerWidth !== width) setGloss(null)
    }
    document.addEventListener('pointerdown', onPointerDown)
    document.addEventListener('keydown', onKeyDown)
    window.addEventListener('resize', onResize)
    return () => {
      document.removeEventListener('pointerdown', onPointerDown)
      document.removeEventListener('keydown', onKeyDown)
      window.removeEventListener('resize', onResize)
    }
  }, [open, gloss])

  useEffect(() => {
    if (phase === 'finished') doneRef.current?.focus()
  }, [phase])

  const toggleFurigana = () => {
    setFurigana((on) => {
      saveFurigana(!on)
      return !on
    })
  }

  // From the fade hint: furigana on, and the focus goes to the Furigana button that took its place.
  const toggleRef = useRef(null)
  const turnFuriganaOn = () => {
    saveFurigana(true)
    setFurigana(true)
    toggleRef.current?.focus({ preventScroll: true })
  }

  const finish = async () => {
    setBusy(true)
    try {
      setFinishError('')
      stopListening()
      const addWords = chosen.length > 0
      const result = await finishStory(slug, addWords, addWords ? chosen : undefined)
      announceUnlocked(result?.unlocked)
      setGloss(null)
      setTapReading(-1)
      setAdded(addWords ? (result?.added ?? 0) : 0)
      setPhase(story?.quiz?.length ? 'quiz' : 'finished')
    } catch (error) {
      // Shown next to the button, which stays there to try again.
      setFinishError(errorMessage(error, t('story.offlineFinish')))
    } finally {
      setBusy(false)
    }
  }

  // The mystery: found once its sentence has stayed in the upper screen for a moment, or is being heard.
  const mystery = story?.mystery ?? null
  const mysteryRange = useMemo(() => (mystery ? sentenceRange(story.segments, mystery.seg) : null), [story, mystery])
  const markFound = useCallback(() => {
    setMysteryFound((was) => {
      if (!was) track('mystery_found', { feature: 'mystery' })
      return true
    })
  }, [])
  useEffect(() => {
    if (!mystery || mysteryFound || phase !== 'reading' || !textRef.current) return
    if (typeof IntersectionObserver === 'undefined') return
    const target = textRef.current.querySelector(`[data-seg="${mystery.seg}"]`)
    if (!target) return
    let timer = null
    const observer = new IntersectionObserver(
      ([entry]) => {
        clearTimeout(timer)
        if (entry.isIntersecting) timer = setTimeout(markFound, MYSTERY_DWELL_MS)
      },
      { rootMargin: '0px 0px -35% 0px', threshold: 1 },
    )
    observer.observe(target)
    return () => {
      clearTimeout(timer)
      observer.disconnect()
    }
  }, [mystery, mysteryFound, phase, markFound])
  useEffect(() => {
    if (mystery && speaking?.has(mystery.seg)) markFound()
  }, [mystery, speaking, markFound])

  const marked = useMemo(() => {
    const lit = mysteryFound ? rangeSet(mysteryRange) : new Set()
    for (const i of rangeSet(flash)) lit.add(i)
    return lit
  }, [mysteryFound, mysteryRange, flash])
  // After a segment: a sentence's play button, and the mystery's note after its sentence.
  const playAt = useMemo(() => (phase === 'reading' ? sentencePlayButtons(sentences, story?.segments) : {}), [phase, sentences, story])
  const after = (() => {
    const out = {}
    for (const [at, n] of Object.entries(playAt)) {
      out[at] = <SentencePlay key={`say-${n}`} n={n} on={heard === n} onPlay={playOne} />
    }
    if (mysteryFound && mysteryRange) {
      const note = <MysteryNote key="mystery" mystery={mystery} />
      out[mysteryRange[1]] = out[mysteryRange[1]] ? [out[mysteryRange[1]], note] : note
    }
    return Object.keys(out).length ? out : undefined
  })()

  // Answered or skipped, the pre-test is stored and the server never asks it again for this story.
  const pretestDone = (answers) => {
    postStoryAnswers(slug, answers.length ? 'pre' : 'skip', answers).catch(() => {}) // never holds the reader up
    setPhase('reading')
    window.scrollTo(0, 0)
  }

  const quizDone = (choices) => {
    if (choices) {
      setQuizChoices(choices)
      postStoryAnswers(slug, 'post', choices.map((choice, i) => ({ ref: String(i), choice }))).catch(() => {})
    }
    setPhase('finished')
  }

  const flashTimer = useRef(null)
  useEffect(() => () => clearTimeout(flashTimer.current), [])
  const reread = (seg) => {
    const range = sentenceRange(story.segments, seg)
    setFlash(range)
    textRef.current
      ?.querySelector(`[data-seg="${range[0]}"]`)
      ?.scrollIntoView({ block: 'center', behavior: reducedMotion() ? 'auto' : 'smooth' })
    clearTimeout(flashTimer.current)
    flashTimer.current = setTimeout(() => setFlash(null), FLASH_MS)
  }

  return (
    <main className="story">
      <header className="story__head">
        <a href="#/stories" className="story__back" aria-label={t('story.back')}>
          <Icon name="chevron-left" size={22} />
        </a>
        {story && phase !== 'missing' && (
          <span className="story__kicker">
            {t('stories.meta', { theme: themeLabel(story.theme), level: story.level })}
          </span>
        )}
        {phase === 'reading' && (
          <button
            type="button"
            className={`story__toggle${furigana ? ' story__toggle--on' : ''}`}
            aria-pressed={furigana}
            ref={toggleRef}
            onClick={toggleFurigana}
          >
            <span className="story__switch" aria-hidden="true" />
            Furigana
          </button>
        )}
        {phase === 'reading' && <MusicControl tone="paper" />}
        {phase === 'reading' && <SoundToggle tone="paper" />}
      </header>

      {story && phase === 'reading' && storyScene(story.theme) && (
        <Art name={storyScene(story.theme)} viewBox="60 150 1060 560" className="story__scene" decorative />
      )}

      <Banner
        action={
          banner === sessionExpired() ? (
            <Button variant="paper" size="sm" onClick={() => window.location.reload()}>
              {t('common.reload')}
            </Button>
          ) : null
        }
      >
        {banner}
      </Banner>

      {phase === 'loading' && <p className="story__calm">{t('story.loading')}</p>}

      {phase === 'failed' && (
        <Button variant="paper" onClick={() => setAttempt((n) => n + 1)}>
          {t('common.retry')}
        </Button>
      )}

      {phase === 'missing' && (
        <div className="story__stack">
          <p className="story__calm">{t('story.missing')}</p>
          <Button variant="paper" block onClick={() => go('/stories')}>
            {t('story.seeStories')}
          </Button>
        </div>
      )}

      {story && phase === 'pretest' && (
        <>
          <div className="story__titles">
            <h1 lang="ja" className="story__title-jp">
              {story.title_jp}
            </h1>
            <p className="story__title-fr">{story.title_fr}</p>
          </div>
          {/* The mystery waits for the reading: its question could give a guessed word away. */}
          <PretestCard questions={story.pretest} onDone={pretestDone} />
        </>
      )}

      {story && (phase === 'reading' || phase === 'quiz' || phase === 'finished') && (
        <>
          <div className="story__titles">
            <h1 lang="ja" className="story__title-jp">
              {story.title_jp}
            </h1>
            <p className="story__title-fr">{story.title_fr}</p>
          </div>

          {mystery && phase === 'reading' && <MysteryBand mystery={mystery} found={mysteryFound} />}

          {phase === 'reading' && sentences && (
            <ListenBar
              listening={listening}
              paused={audio.status === 'paused'}
              current={Math.max(0, sentence)}
              total={sentences.length}
              onStart={startListening}
              onPause={pause}
              onResume={resume}
              onStop={stopListening}
            />
          )}

          <div className={`story__text${listening ? ' story__text--listening' : ''}`} ref={textRef}>
            <Kana
              segments={story.segments}
              showFurigana={furigana}
              revealed={revealed}
              speaking={speaking}
              tagAll={Boolean(story.quiz?.length || mystery || phase === 'reading')}
              fade={fade}
              marked={marked}
              hunt={phase === 'reading' ? hunt : undefined}
              after={after}
              on={phase === 'reading' ? words : undefined}
              activeIndex={gloss?.index ?? -1}
              popupId={GLOSS_ID}
              className="story__kana"
            />
            {gloss && (
              <Gloss
                gloss={gloss}
                popRef={popRef}
                onKanji={kanjiOn ? (char) => setKanji({ char, anchor: gloss.anchor }) : null}
                onClose={() => {
                  gloss.anchor?.focus({ preventScroll: true })
                  setGloss(null)
                  setTapReading(-1)
                }}
              />
            )}
            {kanji && (
              <KanjiSheet char={kanji.char} from="story" returnTo={kanji.anchor} onClose={() => setKanji(null)} />
            )}
          </div>
          {phase === 'reading' && (
            <>
              <p className="story__hint">{readerHint(fine, furigana, listening)}</p>
              <FadeHint fade={story.fade} furigana={furigana} onTurnOn={turnFuriganaOn} />
            </>
          )}

          <div className="story__stack">
            <Button
              variant="paper"
              block
              aria-expanded={showTranslation}
              aria-controls="story-translation"
              onClick={() => setShowTranslation((v) => !v)}
            >
              {t(showTranslation ? 'story.hideTranslation' : 'story.showTranslation')}
            </Button>
            {showTranslation && <Translation text={story.translation_fr ?? ''} />}
          </div>

          {phase === 'reading' && (
            <section className="story__finish" aria-label={t('story.end')}>
              <LookedUpWords words={lookedWords} unchecked={unchecked} onToggle={toggleWord} />
              {finishError && (
                <div className="story__error" role="alert">
                  <p>{finishError}</p>
                  {finishError === sessionExpired() && (
                    <Button variant="paper" size="sm" onClick={() => window.location.reload()}>
                      {t('common.reload')}
                    </Button>
                  )}
                </div>
              )}
              <Button variant="primary" size="lg" block onClick={finish} disabled={busy}>
                {t(finishError ? 'common.retry' : chosen.length > 0 ? 'story.addWords' : 'story.finished')}
              </Button>
            </section>
          )}

          {phase === 'quiz' && <QuizCard quiz={story.quiz} onDone={quizDone} />}

          {phase === 'finished' && (
            <section className="card story__done" aria-labelledby="story-done-title">
              <div className="story__done-head">
                <Art name={companionForTheme(story.theme).art} className="story__teller" decorative />
                <span className="story__hanko" lang="ja" aria-hidden="true">
                  読
                </span>
              </div>
              <h2 id="story-done-title" className="story__done-title" tabIndex={-1} ref={doneRef}>
                {added > 0 ? t('story.added', { n: added }) : t('story.done')}
              </h2>
              <p className="muted">
                {added > 0 ? t('story.threePerDay') : t('story.wellRead', { name: companionForTheme(story.theme).name })}
              </p>
              <QuizResult quiz={story.quiz} choices={quizChoices} onReread={reread} />
              {mystery && <MysteryRecap mystery={mystery} />}
              {writingOn && (
                <a href={`#/ecrire/phrase?mode=copy&story=${encodeURIComponent(slug)}`} className="btn btn--paper btn--md btn--block">
                  <span>{t('writing.storyLink')}</span>
                </a>
              )}
              <StorySceneLink storySlug={story.slug} />
              <TodayTime className="story__today" />
              <Button variant="primary" block onClick={() => go('/')}>
                {t('common.backHome')}
              </Button>
              <a href="#/stories" className="link-action">
                {t('story.more')}
              </a>
            </section>
          )}
        </>
      )}

      {story && phase !== 'missing' && (
        <p className="story__credit">
          {t('common.voice')} VOICEVOX:<span lang="ja">四国めたん</span>
        </p>
      )}
    </main>
  )
}
