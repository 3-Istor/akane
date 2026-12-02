import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react'
import { finishStory, getStory, logLookup } from '../api.js'
import { announceUnlocked } from '../lib/unlocked.js'
import Banner from '../components/Banner.jsx'
import Art from '../components/Art.jsx'
import Button from '../components/Button.jsx'
import { companionForTheme, storyScene } from '../lib/universe.js'
import Icon from '../components/Icon.jsx'
import Kana from '../components/Kana.jsx'
import { useAudioState } from '../components/SpeakerButton.jsx'
import { pause, play, resume, sentenceForSegment, sentenceSegments, sentenceUrl, stop, storySentences } from '../lib/audio.js'
import { errorMessage, SESSION_EXPIRED } from '../lib/errors.js'
import { count } from '../lib/format.js'
import { placePopover } from '../lib/popover.js'
import { firstLookup, lookedUpWords, lookupBody, tapSegment } from '../lib/reader.js'
import { go } from '../router.js'
import './Story.css'

// v2: furigana everywhere is now off by default, so an earlier "on" is forgotten once.
const FURIGANA_KEY = 'akane.furigana.v2'
const GLOSS_ID = 'story-gloss'
const OFFLINE_FINISH = 'Pas de connexion, réessaie dans un instant'
const HOVER_LOOKUP_MS = 600 // a mouse passing over a word is not a lookup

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
  if (listening) return fine ? 'Clique sur une phrase pour l\'écouter.' : 'Touche une phrase pour l\'écouter.'
  if (furigana) return fine ? 'Clique sur un mot souligné pour voir son sens.' : 'Touche un mot souligné pour voir son sens.'
  return fine
    ? 'Survole un mot pour voir sa lecture, clique pour voir son sens.'
    : 'Touche un mot pour voir sa lecture, touche-le encore pour voir son sens.'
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

function Gloss({ gloss, popRef }) {
  const { segment, place } = gloss
  return (
    <div
      ref={popRef}
      id={GLOSS_ID}
      role="tooltip"
      className={`gloss${place ? ' gloss--placed' : ''}${place?.above ? ' gloss--above' : ''}`}
      style={place ? { left: place.left, top: place.top } : undefined}
    >
      <p lang="ja" className="gloss__jp">
        {segment.t}
      </p>
      {segment.r && segment.r !== segment.t && (
        <p lang="ja" className="gloss__reading">
          {segment.r}
        </p>
      )}
      <p className="gloss__fr">{segment.g}</p>
    </div>
  )
}

function LookedUpWords({ words, unchecked, onToggle }) {
  if (words.length === 0) return <p className="story__none">Tu n'as cherché aucun mot : rien à ajouter.</p>
  return (
    <fieldset className="story__words">
      <legend className="story__words-title">Les mots que tu as cherchés</legend>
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

// "Écouter l'histoire": plays the sentences in order; while listening, a bar stays at the top.
function ListenBar({ listening, paused, current, total, onStart, onPause, onResume, onStop }) {
  if (!listening) {
    return (
      <button type="button" className="story__listen" onClick={onStart}>
        <Icon name="speaker" size={22} />
        Écouter l'histoire
      </button>
    )
  }
  return (
    <div className="story__listenbar" role="group" aria-label="Écoute de l'histoire">
      <button
        type="button"
        className="story__listen story__listen--on"
        onClick={paused ? onResume : onPause}
        aria-label={paused ? 'Reprendre l\'écoute' : 'Mettre l\'écoute en pause'}
      >
        <Icon name={paused ? 'play' : 'pause'} size={22} />
        {paused ? 'Reprendre' : 'Pause'}
      </button>
      <span className="story__listen-count" aria-live="polite">
        Phrase {current + 1} / {total}
      </span>
      <button type="button" className="story__listen-stop" onClick={onStop}>
        Arrêter
      </button>
    </div>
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
  usePaperGround()
  const [story, setStory] = useState(null)
  const [phase, setPhase] = useState('loading') // loading | missing | failed | reading | finished
  const [banner, setBanner] = useState('')
  const [attempt, setAttempt] = useState(0)
  const [furigana, setFurigana] = useState(readFurigana)
  const [gloss, setGloss] = useState(null) // {index, segment, anchor, place}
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
  const audio = useAudioState()

  const textRef = useRef(null)
  const popRef = useRef(null)
  const doneRef = useRef(null)
  const seenRef = useRef(new Set()) // lookups already logged in this opening of the story
  const pointerRef = useRef(null) // pointerType of the last pointerdown on a word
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
            setBanner("L'audio ne se charge pas, réessaie dans un instant.")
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
    failures.current = 0
    setListening(true)
    playSentence(sentence >= 0 ? sentence : 0)
  }

  const jumpTo = (segmentIndex) => {
    const i = sentenceForSegment(sentences, segmentIndex)
    if (i < 0) return
    failures.current = 0
    playSentence(i)
  }

  const onTextClick = (event) => {
    if (event.target.closest?.('.kana__word')) return // the word's own handler jumps
    const node = event.target.closest?.('[data-seg]')
    if (node) jumpTo(Number(node.dataset.seg))
  }

  const listenWords = { onClick: (segment, event, index) => jumpTo(index) }
  const speaking = useMemo(() => (listening ? sentenceSegments(sentences?.[sentence]) : undefined), [listening, sentences, sentence])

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
        setPhase('reading')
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
    logLookup(lookupBody(kind, slug, index, segment), () => setBanner(SESSION_EXPIRED))
  }

  const openGloss = (index, segment, anchor) => {
    setGloss({ index, segment, anchor, place: null })
    record('meaning', index, segment)
  }

  const words = {
    onPointerDown: (segment, event) => {
      pointerRef.current = event.pointerType
    },
    onClick: (segment, event, index) => {
      const anchor = event.currentTarget
      const pointer = pointerRef.current
      pointerRef.current = null
      const keyboard = event.detail === 0 // Enter or Space: focus already shows the furigana
      const mouse = !keyboard && (pointer ? pointer === 'mouse' : fine)
      if (keyboard || mouse) {
        if (!segment.g) return
        if (gloss?.index === index) setGloss(null)
        else openGloss(index, segment, anchor)
        return
      }
      // Touch: first tap the reading, second tap the meaning. With furigana everywhere the reading is already there.
      const before = { reading: furigana ? index : tapReading, gloss: gloss?.index ?? -1 }
      const { state, opened } = tapSegment(before, index, segment)
      setTapReading(state.reading)
      if (state.gloss === -1) setGloss(null)
      else if (opened === 'meaning') openGloss(index, segment, anchor)
      if (opened === 'reading' && !furigana) record('reading', index, segment)
    },
    onPointerEnter: (segment, event, index) => {
      if (event.pointerType !== 'mouse') return
      setHoverIndex(index)
      clearTimeout(hoverTimer.current)
      if (segment.r && !furigana) hoverTimer.current = setTimeout(() => record('reading', index, segment), HOVER_LOOKUP_MS)
    },
    onPointerLeave: (segment, event, index) => {
      if (event.pointerType !== 'mouse') return
      clearTimeout(hoverTimer.current)
      setHoverIndex((current) => (current === index ? -1 : current))
    },
    onFocus: (segment, event, index) => {
      if (!isFocusVisible(event.currentTarget)) return // a tap or a click also focuses: only the keyboard counts
      setFocusIndex(index)
      if (segment.r && !furigana) record('reading', index, segment)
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
    const place = placePopover(gloss.anchor.getBoundingClientRect(), textRef.current.getBoundingClientRect(), pop.width, {
      flipBelow: window.innerHeight - 8,
      popHeight: pop.height,
    })
    setGloss((current) => (current && current.index === gloss.index ? { ...current, place } : current))
  }, [gloss])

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
      setPhase('finished')
    } catch (error) {
      // Shown next to the button, which stays there to try again.
      setFinishError(errorMessage(error, OFFLINE_FINISH))
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="story">
      <header className="story__head">
        <a href="#/stories" className="story__back" aria-label="Retour aux histoires">
          <Icon name="chevron-left" size={22} />
        </a>
        {story && phase !== 'missing' && (
          <span className="story__kicker">
            {story.theme} · niveau {story.level}
          </span>
        )}
        {phase === 'reading' && (
          <button
            type="button"
            className={`story__toggle${furigana ? ' story__toggle--on' : ''}`}
            aria-pressed={furigana}
            onClick={toggleFurigana}
          >
            <span className="story__switch" aria-hidden="true" />
            Furigana
          </button>
        )}
      </header>

      {story && phase === 'reading' && storyScene(story.theme) && (
        <Art name={storyScene(story.theme)} viewBox="60 150 1060 560" className="story__scene" decorative />
      )}

      <Banner
        action={
          banner === SESSION_EXPIRED ? (
            <Button variant="paper" size="sm" onClick={() => window.location.reload()}>
              Recharger
            </Button>
          ) : null
        }
      >
        {banner}
      </Banner>

      {phase === 'loading' && <p className="story__calm">On ouvre l'histoire…</p>}

      {phase === 'failed' && (
        <Button variant="paper" onClick={() => setAttempt((n) => n + 1)}>
          Réessayer
        </Button>
      )}

      {phase === 'missing' && (
        <div className="story__stack">
          <p className="story__calm">Cette histoire est introuvable.</p>
          <Button variant="paper" block onClick={() => go('/stories')}>
            Voir les histoires
          </Button>
        </div>
      )}

      {story && (phase === 'reading' || phase === 'finished') && (
        <>
          <div className="story__titles">
            <h1 lang="ja" className="story__title-jp">
              {story.title_jp}
            </h1>
            <p className="story__title-fr">{story.title_fr}</p>
          </div>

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

          <div
            className={`story__text${listening ? ' story__text--listening' : ''}`}
            ref={textRef}
            onClick={listening ? onTextClick : undefined}
          >
            <Kana
              segments={story.segments}
              showFurigana={furigana}
              revealed={revealed}
              speaking={speaking}
              on={phase === 'reading' ? (listening ? listenWords : words) : undefined}
              activeIndex={gloss?.index ?? -1}
              popupId={GLOSS_ID}
              className="story__kana"
            />
            {gloss && <Gloss gloss={gloss} popRef={popRef} />}
          </div>
          {phase === 'reading' && (
            <p className="story__hint">{readerHint(fine, furigana, listening)}</p>
          )}

          <div className="story__stack">
            <Button
              variant="paper"
              block
              aria-expanded={showTranslation}
              aria-controls="story-translation"
              onClick={() => setShowTranslation((v) => !v)}
            >
              {showTranslation ? 'Masquer la traduction' : 'Voir la traduction'}
            </Button>
            {showTranslation && <Translation text={story.translation_fr ?? ''} />}
          </div>

          {phase === 'reading' && (
            <section className="story__finish" aria-label="Fin de l'histoire">
              <LookedUpWords words={lookedWords} unchecked={unchecked} onToggle={toggleWord} />
              {finishError && (
                <div className="story__error" role="alert">
                  <p>{finishError}</p>
                  {finishError === SESSION_EXPIRED && (
                    <Button variant="paper" size="sm" onClick={() => window.location.reload()}>
                      Recharger
                    </Button>
                  )}
                </div>
              )}
              <Button variant="primary" size="lg" block onClick={finish} disabled={busy}>
                {finishError ? 'Réessayer' : chosen.length > 0 ? 'Ajouter ces mots à mes révisions' : "J'ai fini"}
              </Button>
            </section>
          )}

          {phase === 'finished' && (
            <section className="card story__done" aria-labelledby="story-done-title">
              <div className="story__done-head">
                <Art name={companionForTheme(story.theme).art} className="story__teller" decorative />
                <span className="story__hanko" lang="ja" aria-hidden="true">
                  読
                </span>
              </div>
              <h2 id="story-done-title" className="story__done-title" tabIndex={-1} ref={doneRef}>
                {added > 0 ? `${count(added, 'mot ajouté', 'mots ajoutés')}, à partir de demain` : 'Histoire terminée'}
              </h2>
              <p className="muted">
                {added > 0 ? 'Trois par jour au plus, dans tes prochaines sessions.' : `Bien lu. ${companionForTheme(story.theme).name} t'attend pour la prochaine.`}
              </p>
              <Button variant="primary" block onClick={() => go('/')}>
                Retour à l'accueil
              </Button>
              <a href="#/stories" className="link-action">
                Autres histoires
              </a>
            </section>
          )}
        </>
      )}

      {story && phase !== 'missing' && (
        <p className="story__credit">
          Voix : VOICEVOX:<span lang="ja">四国めたん</span>
        </p>
      )}
    </main>
  )
}
