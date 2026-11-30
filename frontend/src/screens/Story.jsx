import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { finishStory, getStory } from '../api.js'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import Icon from '../components/Icon.jsx'
import Kana from '../components/Kana.jsx'
import { errorMessage, SESSION_EXPIRED } from '../lib/errors.js'
import { count } from '../lib/format.js'
import { placePopover } from '../lib/popover.js'
import { go } from '../router.js'
import './Story.css'

const FURIGANA_KEY = 'akane.furigana'
const GLOSS_ID = 'story-gloss'
const OFFLINE_FINISH = 'Pas de connexion, réessaie dans un instant'

function readFurigana() {
  try {
    return window.localStorage.getItem(FURIGANA_KEY) !== '0'
  } catch {
    return true
  }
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
  const [showTranslation, setShowTranslation] = useState(false)
  const [addWords, setAddWords] = useState(true)
  const [busy, setBusy] = useState(false)
  const [added, setAdded] = useState(0)
  const [finishError, setFinishError] = useState('')

  const textRef = useRef(null)
  const popRef = useRef(null)
  const doneRef = useRef(null)

  useEffect(() => {
    let ignore = false
    setPhase('loading')
    setGloss(null)
    setShowTranslation(false)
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

  const onWordTap = (segment, event, index) => {
    if (gloss?.index === index) {
      setGloss(null)
      return
    }
    setGloss({ index, segment, anchor: event.currentTarget, place: null })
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

  // Outside tap, Escape or a resize closes the gloss.
  useEffect(() => {
    if (!gloss) return
    const onPointerDown = (event) => {
      if (popRef.current?.contains(event.target)) return
      if (event.target.closest?.('.kana__word')) return // the word's own click switches or closes it
      setGloss(null)
    }
    const onKeyDown = (event) => {
      if (event.key !== 'Escape') return
      gloss.anchor?.focus({ preventScroll: true })
      setGloss(null)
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
  }, [gloss])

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
      const result = await finishStory(slug, addWords)
      setGloss(null)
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

          <div className="story__text" ref={textRef}>
            <Kana
              segments={story.segments}
              showFurigana={furigana}
              onWordTap={phase === 'reading' ? onWordTap : undefined}
              activeIndex={gloss?.index ?? -1}
              popupId={GLOSS_ID}
              className="story__kana"
            />
            {gloss && <Gloss gloss={gloss} popRef={popRef} />}
          </div>
          {phase === 'reading' && (
            <p className="story__hint">Touche un mot souligné pour voir son sens.</p>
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
              <label className="story__check">
                <input type="checkbox" checked={addWords} onChange={(e) => setAddWords(e.target.checked)} />
                <span>Ajouter les mots de l'histoire à mes révisions</span>
              </label>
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
                {finishError ? 'Réessayer' : "J'ai fini"}
              </Button>
            </section>
          )}

          {phase === 'finished' && (
            <section className="card story__done" aria-labelledby="story-done-title">
              <span className="story__hanko" lang="ja" aria-hidden="true">
                読
              </span>
              <h2 id="story-done-title" className="story__done-title" tabIndex={-1} ref={doneRef}>
                {added > 0 ? `${count(added, 'mot ajouté', 'mots ajoutés')}, à partir de demain` : 'Histoire terminée'}
              </h2>
              <p className="muted">
                {added > 0 ? 'Trois par jour au plus, dans tes prochaines sessions.' : 'Bien lu. À la prochaine histoire.'}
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
    </main>
  )
}
