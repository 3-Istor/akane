import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { getWritingSentences, getWritingWords, postWritingAttempt, postWritingReview } from '../api.js'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import Icon from '../components/Icon.jsx'
import Kana from '../components/Kana.jsx'
import SpeakerButton from '../components/SpeakerButton.jsx'
import DemoInput from '../components/labo/DemoInput.jsx'
import WritingCredits from '../components/writing/Credits.jsx'
import MissedKanji, { useWritingFlag, useWritingMisses } from '../components/writing/MissedKanji.jsx'
import WritingPad, { useRecognizer } from '../components/writing/WritingPad.jsx'
import '../components/kanji/Kanji.css'
import '../components/writing/Writing.css'
import { useT } from '../i18n/index.js'
import { wordUrl } from '../lib/audio.js'
import { storyHash } from '../lib/endstate.js'
import { errorMessage } from '../lib/errors.js'
import { formatInterval } from '../lib/format.js'
import { RATINGS, ratingLabel } from '../lib/review.js'
import {
  attemptChars,
  defaultForms,
  INPUTS,
  isKanji,
  planSteps,
  ratingCap,
  readInput,
  recallChars,
  recordsMisses,
  saveInput,
  suggestedRating,
  targetText,
  typedMatches,
} from '../lib/writing.js'
import { RATE_SOUNDS, sfx, sfxVerdict } from '../lib/sfx.js'
import { track } from '../lib/track.js'
import { go } from '../router.js'

const WORDS_PER_ROUND = 6

function query() {
  return new URLSearchParams(window.location.hash.split('?')[1] ?? '')
}

function Header({ back, label }) {
  const t = useT()
  return (
    <header className="kanji-screen__head">
      <a href={back} className="kanji-screen__back" aria-label={label}>
        <Icon name="chevron-left" size={24} />
      </a>
      <div className="kanji-screen__title">
        <span lang="ja" className="kanji-screen__title-jp" aria-hidden="true">
          書く
        </span>
        <h1 className="kanji-screen__title-fr">{t('writing.title')}</h1>
      </div>
    </header>
  )
}

function Off() {
  const t = useT()
  return (
    <section className="card kanji-off">
      <p>{t('writing.off')}</p>
      <a className="link-action" href="#/moi/experiences">
        {t('kanji.offLink')}
      </a>
    </section>
  )
}

// ---------------------------------------------------------------- hub

function Hub() {
  const t = useT()
  const on = useWritingFlag()
  const misses = useWritingMisses(on)
  const entries = [
    { href: '#/ecrire/dictee', jp: '聞', name: 'writing.hub.dictation', sub: 'writing.hub.dictationSub' },
    { href: '#/ecrire/phrase?mode=copy', jp: '写', name: 'writing.hub.copy', sub: 'writing.hub.copySub' },
    { href: '#/ecrire/phrase?mode=french', jp: '訳', name: 'writing.hub.french', sub: 'writing.hub.frenchSub' },
  ]
  return (
    <main className="kanji-screen writing-screen">
      <Header back="#/pratiquer" label={t('writing.backProgress')} />
      <p className="kanji-screen__intro">{t('writing.intro')}</p>
      {!on ? (
        <Off />
      ) : (
        <>
          <ul className="writing-hub">
            {entries.map((e) => (
              <li key={e.href}>
                <a href={e.href} className="btn btn--paper btn--md btn--block writing-hub__entry">
                  <span className="writing-hub__seal" lang="ja" aria-hidden="true">
                    {e.jp}
                  </span>
                  <span className="writing-hub__text">
                    <span>{t(e.name)}</span>
                    <span className="btn__sub">{t(e.sub)}</span>
                  </span>
                </a>
              </li>
            ))}
          </ul>
          <MissedKanji misses={misses} />
          <p className="kanji-screen__intro">{t('writing.tip')}</p>
        </>
      )}
      <WritingCredits />
    </main>
  )
}

// ---------------------------------------------------------------- one exercise

// "Je trace au : doigt / stylet / souris": how lenient the recogniser is, chosen in the game, kept on the device.
function useWritingInput() {
  const [input, setInput] = useState(() => readInput())
  const choose = useCallback((value) => {
    saveInput(value)
    setInput(value)
  }, [])
  return [input, choose]
}

function InputChoice({ input, onChange }) {
  const t = useT()
  return (
    <fieldset className="writing-input">
      <legend>{t('writing.input.label')}</legend>
      <span className="writing-input__options">
        {INPUTS.map((value) => (
          <button
            key={value}
            type="button"
            className="writing-input__option"
            aria-pressed={input === value}
            onClick={() => {
              if (value !== input) sfx('tap')
              onChange(value)
            }}
          >
            {t(`writing.input.${value}`)}
          </button>
        ))}
      </span>
    </fieldset>
  )
}

// The steps of one item: 影 a trace over the shadow, 書 a writing from memory; done, now, to come.
function Steps({ steps, index }) {
  const t = useT()
  if (steps.length < 2) return null
  return (
    <ol className="writing-steps" aria-label={t('writing.steps.label')}>
      {steps.map((step, i) => (
        <li
          key={i}
          className={i < index ? 'writing-steps--done' : i === index ? 'writing-steps--now' : undefined}
          aria-current={i === index ? 'step' : undefined}
          aria-label={t(step === 'trace' ? 'writing.steps.traceAria' : 'writing.steps.recallAria', { n: i + 1 })}
        >
          <span lang="ja" aria-hidden="true">
            {step === 'trace' ? '影' : '書'}
          </span>
        </li>
      ))}
    </ol>
  )
}

// The four buttons of the session after the last step; above the cap (the shadow's malus) they are greyed.
function Ratings({ intervals, cap, suggested, busy, onRate }) {
  const t = useT()
  return (
    <div className="writing-ratings" role="group" aria-label={t('session.howDidItGo')}>
      {RATINGS.map(({ value }) => {
        const off = value > cap
        return (
          <Button
            key={value}
            variant={value === suggested ? 'primary' : 'indigo'}
            className={value === suggested ? 'writing-ratings__suggested' : undefined}
            sub={formatInterval(intervals?.[String(value)])}
            aria-disabled={off || busy ? true : undefined}
            onClick={() => !off && !busy && onRate(value)}
          >
            {ratingLabel(value)}
          </Button>
        )
      })}
      <p className="writing-ratings__note">{t(cap < 4 ? (cap === 1 ? 'writing.rate.shadowAgain' : 'writing.rate.shadowHard') : 'writing.rate.how')}</p>
    </div>
  )
}

// One written item, step by step (Écrire, pas à pas): traces over the shadow while it is new, then writings from
// memory; each step is checked square by square; after the last one, the learner rates it (FSRS, its own card).
// target: {key, itemKey, kind: 'word' | 'sentence', stage, intervals, tokens, mode: 'dictation' | 'copy' | 'french'}.
function Exercise({ target, exercise, input, onInput, onNext, children }) {
  const t = useT()
  const { rec, failed, retry } = useRecognizer()
  const steps = useMemo(() => planSteps(target.stage, target.kind), [target.stage, target.kind])
  const [step, setStep] = useState(0)
  const [forms, setForms] = useState(() => defaultForms(target.tokens, target.mode))
  const [checked, setChecked] = useState(null) // {chars, ok, total, missedKanji, typed?}
  const [keys, setKeys] = useState(false)
  const [typed, setTyped] = useState('')
  const [big, setBig] = useState(false)
  const [written, setWritten] = useState(0)
  const [banner, setBanner] = useState('')
  const [shadowNow, setShadowNow] = useState(false) // the shadow shown during this step from memory
  const [shadowUsed, setShadowUsed] = useState(false) // ...during any step of this item: the malus
  const [recalled, setRecalled] = useState([]) // the verdicts of the steps from memory
  const [busy, setBusy] = useState(false)
  const pad = useRef(null)
  const typedRef = useRef(null)
  const startedAt = useRef(Date.now())

  const kind = steps[step]
  const last = step >= steps.length - 1
  const shadow = kind === 'trace' || shadowNow
  const toggle = (i) => setForms((f) => f.map((x, k) => (k === i ? (x === 'kana' ? 'kanji' : 'kana') : x)))
  const onChange = useCallback((state) => setWritten(state.written), [])

  const check = () => {
    const { boxes, results } = pad.current.check()
    // From memory, a square left empty is a miss too (the learner did not know it); a trace counts only what was read.
    const chars = kind === 'recall' ? recallChars(boxes, results) : attemptChars(boxes, results)
    const ok = chars.filter((c) => c.ok).length
    const missedKanji = [...new Set(chars.filter((c) => !c.ok && isKanji(c.char)).map((c) => c.char))]
    // Kanji the recogniser has no pattern for (碗, 鎧, 兜, 輿): never counted, compared by eye with the tracing pad.
    const unread = [...new Set(boxes.filter((b, i) => results[i]?.status === 'unknown').map((b) => b.char))]
    setChecked({ chars, ok, total: boxes.filter((b) => b.write).length, missedKanji, unread })
    if (kind === 'recall') setRecalled((r) => [...r, ...chars])
    if (chars.length) sfxVerdict(ok === chars.length)
    track('writing_done', {
      feature: 'writing',
      props: {
        exercise, boxes: boxes.filter((b) => b.write).length, ok, via: 'pen', input, step: kind, stage: target.stage,
        shadow: shadow, ms: Date.now() - startedAt.current,
      },
    })
    // Only a step from memory without the shadow says what is known: "Les kanji que je rate" counts those (with the
    // shadow, they were recorded when it was shown).
    if (chars.length && recordsMisses(kind, shadowNow)) record(chars)
  }

  const checkTyped = (value = typed) => {
    const good = typedMatches(value, target.tokens)
    setChecked({ chars: [], ok: good ? 1 : 0, total: 1, missedKanji: [], typed: good ? 'ok' : 'miss' })
    setRecalled((r) => [...r, { char: '', ok: good }])
    sfxVerdict(good)
    track('writing_done', { feature: 'writing', props: { exercise, boxes: 0, ok: good ? 1 : 0, via: 'keys', step: kind, stage: target.stage } })
  }

  const clearStep = () => {
    pad.current?.reset()
    typedRef.current?.clear?.()
    setTyped('')
    setChecked(null)
    setShadowNow(false)
    startedAt.current = Date.now()
  }

  // The same step again: what it recorded from memory stays recorded.
  const again = () => clearStep()

  const nextStep = () => {
    clearStep()
    setKeys(false)
    setStep((n) => n + 1)
  }

  const record = (chars) => postWritingAttempt(exercise, chars).catch((e) => setBanner(errorMessage(e)))

  // Showing the shadow while writing from memory gives up on the squares not yet right: they are recorded as missed
  // now (the check that follows records nothing more).
  const showShadow = () => {
    if (kind === 'recall' && !shadowNow && pad.current) {
      const { boxes, results } = pad.current.verdicts()
      const chars = recallChars(boxes, results)
      if (chars.length) record(chars)
    }
    sfx('flip')
    setShadowNow(true)
    setShadowUsed(true)
  }

  const cap = ratingCap(target.stage, shadowUsed)
  const rate = async (rating) => {
    setBusy(true)
    sfx(RATE_SOUNDS[rating])
    try {
      await postWritingReview(target.itemKey, rating, shadowUsed)
      onNext()
    } catch (e) {
      setBanner(errorMessage(e))
      setBusy(false)
    }
  }

  const answer = targetText(target.tokens, forms)
  const finished = checked && last
  const shown = steps.filter((x) => x === kind)
  const nth = steps.slice(0, step + 1).filter((x) => x === kind).length
  return (
    <>
      <Banner>{banner}</Banner>
      {children}
      <section className="kanji-screen__paper writing-paper" aria-label={t('writing.padLabel')}>
        <Steps steps={steps} index={step} />
        <p className="writing-step__title" aria-live="polite">
          {t(kind === 'trace' ? 'writing.steps.trace' : 'writing.steps.recall', { n: nth, total: shown.length })}
        </p>
        <p className="writing-step__how">
          {t(kind === 'trace' ? 'writing.steps.traceHow' : shadowNow ? 'writing.steps.shadowHow' : 'writing.steps.recallHow')}
        </p>
        {!checked && <InputChoice input={input} onChange={onInput} />}
        {failed ? (
          <div>
            <p className="kanji-error">{t('writing.loadFailed')}</p>
            <button type="button" className="kanji-ctl" onClick={retry}>
              {t('common.retry')}
            </button>
          </div>
        ) : keys ? (
          <div className="writing-keys">
            <DemoInput ref={typedRef} id={`typed-${target.key}-${step}`} label={t('writing.keys.label')} onValue={setTyped} onEnter={checkTyped} autoFocus />
            <p className="muted writing-keys__note">{t('writing.keys.note')}</p>
          </div>
        ) : !rec ? (
          <p className="kanji-note">{t('writing.loading')}</p>
        ) : (
          <WritingPad
            key={`${target.key}:${step}`}
            ref={pad}
            tokens={target.tokens}
            forms={forms}
            onToggleForm={checked || kind === 'trace' ? null : toggle}
            rec={rec}
            revealed={Boolean(finished)}
            shadow={shadow}
            input={input}
            big={big}
            onChange={onChange}
          />
        )}
        {!checked && kind === 'recall' && !shadowNow && !keys && (
          <>
            <button type="button" className="kanji-ctl kanji-ctl--quiet writing-shadow-btn" onClick={showShadow}>
              {t('writing.shadow.show')}
            </button>
            <p className="writing-shadow-note">{t(target.stage === 'review' ? 'writing.shadow.noteAgain' : 'writing.shadow.noteHard')}</p>
          </>
        )}
        {checked && (
          <div className={`writing-result writing-result--${checked.typed ?? (checked.ok === checked.chars.length ? 'ok' : 'miss')}`} role="status">
            {finished && (
              <p className="writing-result__answer" lang="ja">
                {target.text ?? answer}
              </p>
            )}
            {checked.typed ? (
              <p>{t(checked.typed === 'ok' ? 'writing.result.typedOk' : 'writing.result.typedMiss')}</p>
            ) : checked.chars.length ? (
              <p>{t('writing.result.firstTry', { ok: checked.ok, n: checked.chars.length })}</p>
            ) : checked.unread?.length ? null : (
              <p>{t('writing.result.nothing')}</p>
            )}
            {checked.unread?.length > 0 && (
              <div className="kanji-buttons writing-result__unread">
                <span className="kanji-buttons__label">{t('writing.result.unread')}</span>
                {checked.unread.map((c) => (
                  <a key={c} className="kanji-buttons__btn" lang="ja" href={`#/kanji/${encodeURIComponent(c)}?from=writing`} aria-label={t('kanji.seeAria', { char: c })}>
                    {c}
                  </a>
                ))}
              </div>
            )}
            {finished && checked.missedKanji.length > 0 && (
              <div className="kanji-buttons">
                <span className="kanji-buttons__label">{t('writing.result.seeKanji')}</span>
                {checked.missedKanji.map((c) => (
                  <a key={c} className="kanji-buttons__btn" lang="ja" href={`#/kanji/${encodeURIComponent(c)}?from=writing`} aria-label={t('kanji.seeAria', { char: c })}>
                    {c}
                  </a>
                ))}
              </div>
            )}
          </div>
        )}
        <div className="writing-actions">
          {finished ? (
            <>
              <Ratings intervals={target.intervals} cap={cap} suggested={suggestedRating(recalled, cap)} busy={busy} onRate={rate} />
            </>
          ) : checked ? (
            <>
              <Button variant="primary" block onClick={nextStep}>
                {t(steps[step + 1] === 'trace' ? 'writing.steps.nextTrace' : 'writing.steps.nextRecall')}
              </Button>
              <button type="button" className="kanji-ctl kanji-ctl--quiet" onClick={again}>
                {t('writing.again')}
              </button>
            </>
          ) : keys ? (
            <Button variant="primary" block onClick={() => checkTyped()} disabled={!typed.trim()}>
              {t('writing.check')}
            </Button>
          ) : (
            <Button variant="primary" block onClick={check} disabled={!rec || written === 0}>
              {t('writing.check')}
            </Button>
          )}
        </div>
        {!checked && (
          <div className="writing-options">
            {!keys && (
              <button type="button" className="kanji-ctl kanji-ctl--quiet" aria-pressed={big} onClick={() => setBig((b) => !b)}>
                {t(big ? 'writing.smallBoxes' : 'writing.bigBoxes')}
              </button>
            )}
            {kind === 'recall' && (
              <button type="button" className="kanji-ctl kanji-ctl--quiet" aria-pressed={keys} onClick={() => setKeys((k) => !k)}>
                {t(keys ? 'writing.keys.back' : 'writing.keys.open')}
              </button>
            )}
          </div>
        )}
      </section>
    </>
  )
}

// ---------------------------------------------------------------- dictation

function Dictation() {
  const t = useT()
  const on = useWritingFlag()
  const kanji = useMemo(() => (query().get('kanji') ?? '').split(',').filter(Boolean), [])
  const [words, setWords] = useState(null)
  const [index, setIndex] = useState(0)
  const [banner, setBanner] = useState('')
  useEffect(() => {
    if (!on) return undefined
    let ignore = false
    track('writing_open', { feature: 'writing', props: { exercise: 'dictation', kanji: kanji.length > 0 } })
    getWritingWords(kanji)
      // In the server's order: the words due first, then the new ones.
      .then((body) => !ignore && setWords(body.words.slice(0, WORDS_PER_ROUND)))
      .catch((e) => !ignore && setBanner(errorMessage(e)))
    return () => {
      ignore = true
    }
  }, [on, kanji])
  const word = words?.[index]
  const target = useMemo(
    () =>
      word && {
        key: `${word.slug}:${index}`,
        itemKey: word.key,
        kind: 'word',
        stage: word.stage,
        intervals: word.intervals,
        mode: 'dictation',
        text: word.jp,
        tokens: [{ t: word.jp, r: word.reading, accept_kana: word.accept_kana }],
      },
    [word, index],
  )
  const last = words && index >= words.length - 1
  const [input, setInput] = useWritingInput()
  return (
    <main className="kanji-screen writing-screen">
      <Header back="#/ecrire" label={t('writing.backHub')} />
      <Banner>{banner}</Banner>
      {!on && <Off />}
      {on && words && !words.length && (
        <section className="card">
          <p>{t('writing.dictation.none')}</p>
          <a className="link-action" href="#/session">
            {t('writing.dictation.toSession')}
          </a>
        </section>
      )}
      {on && target && (
        <Exercise
          key={target.key}
          target={target}
          exercise="dictation"
          input={input}
          onInput={setInput}
          onNext={() => (last ? go('/ecrire') : setIndex((i) => i + 1))}
        >
          <section className="card writing-prompt" aria-live="polite">
            <p className="writing-prompt__step">{t('writing.step', { n: index + 1, total: words.length })}</p>
            <div className="writing-prompt__row">
              <SpeakerButton url={wordUrl(word.slug)} label={t('writing.dictation.listen')} size="lg" />
              <p className="writing-prompt__meaning">{word.meaning}</p>
            </div>
            <p className="muted">{t(word.accept_kana ? 'writing.dictation.kanaOk' : 'writing.dictation.write')}</p>
          </section>
        </Exercise>
      )}
      <p className="writing-voice">
        {t('common.voice')} VOICEVOX:<span lang="ja">四国めたん</span>
      </p>
      <WritingCredits />
    </main>
  )
}

// ---------------------------------------------------------------- sentences

function Sentence() {
  const t = useT()
  const on = useWritingFlag()
  const params = useMemo(() => query(), [])
  const story = params.get('story')
  const [mode, setMode] = useState(params.get('mode') === 'french' ? 'french' : 'copy')
  const [all, setAll] = useState(null)
  const [index, setIndex] = useState(0)
  const [round, setRound] = useState(0) // a new round reads the stages again (the ratings moved them)
  const [looking, setLooking] = useState(mode === 'copy')
  const [banner, setBanner] = useState('')
  useEffect(() => {
    if (!on) return undefined
    let ignore = false
    getWritingSentences(story)
      // In the server's order: due, new, then the others.
      .then((body) => !ignore && setAll(body.sentences))
      .catch((e) => !ignore && setBanner(errorMessage(e)))
    return () => {
      ignore = true
    }
  }, [on, story, round])
  useEffect(() => {
    if (on) track('writing_open', { feature: 'writing', props: { exercise: mode, story: Boolean(story) } })
  }, [on, mode, story])
  const list = useMemo(() => (all && mode === 'french' ? all.filter((s) => s.fr) : all), [all, mode])
  const sentence = list?.[index]
  const target = useMemo(
    () =>
      sentence && {
        key: `${sentence.id}:${mode}`,
        itemKey: sentence.key,
        kind: 'sentence',
        stage: sentence.stage,
        intervals: sentence.intervals,
        mode,
        text: sentence.text,
        tokens: sentence.tokens,
      },
    [sentence, mode],
  )
  const [input, setInput] = useWritingInput()
  const next = () => {
    if (index + 1 >= list.length) {
      setAll(null)
      setRound((n) => n + 1)
      setIndex(0)
    } else setIndex(index + 1)
    setLooking(mode === 'copy')
  }
  // Copy then recall: the sentence is looked at, then hidden. A new sentence skips that view: its first step is a
  // trace over its shadow, which already shows it.
  const look = looking && sentence?.stage !== 'new'
  const segments = sentence?.tokens.map((tok) => (tok.r ? { t: tok.t, r: tok.r } : { t: tok.t }))
  const other = mode === 'copy' ? 'french' : 'copy'
  return (
    <main className="kanji-screen writing-screen">
      <Header back={story ? storyHash(story, { end: true }) : '#/ecrire'} label={t(story ? 'writing.backStory' : 'writing.backHub')} />
      <Banner>{banner}</Banner>
      {!on && <Off />}
      {on && list && !list.length && (
        <section className="card">
          <p>{t(mode === 'french' ? 'writing.sentence.noneFrench' : 'writing.sentence.none')}</p>
          <a className="link-action" href="#/stories">
            {t('writing.sentence.toStories')}
          </a>
        </section>
      )}
      {on && sentence && look && (
        <section className="card writing-prompt writing-look" aria-labelledby="look-title">
          <p className="writing-prompt__step" id="look-title">
            {t('writing.copy.look')}
          </p>
          <Kana segments={segments} showFurigana className="writing-look__text" />
          {sentence.fr && <p className="muted">{sentence.fr}</p>}
          <p className="muted">{t('writing.copy.how')}</p>
          <Button variant="primary" block onClick={() => setLooking(false)}>
            {t('writing.copy.hide')}
          </Button>
          <p className="writing-prompt__from">{t('writing.from', { title: sentence.story_title })}</p>
        </section>
      )}
      {on && target && !look && (
        <Exercise key={target.key} target={target} exercise={mode} input={input} onInput={setInput} onNext={next}>
          <section className="card writing-prompt">
            {mode === 'copy' ? (
              <>
                {/* No "look again" here: it would show the sentence during a step from memory without the shadow's
                    malus. "Voir l'ombre" does that, with the malus. */}
                <p className="writing-prompt__step">{t(sentence.stage === 'new' ? 'writing.copy.trace' : 'writing.copy.write')}</p>
                {sentence.fr && <p className="muted">{sentence.fr}</p>}
              </>
            ) : (
              <>
                <p className="writing-prompt__step">{t('writing.french.prompt')}</p>
                <p className="writing-prompt__meaning">{sentence.fr}</p>
                <p className="muted">{t('writing.french.kana')}</p>
              </>
            )}
            <p className="writing-prompt__from">{t('writing.from', { title: sentence.story_title })}</p>
          </section>
        </Exercise>
      )}
      {on && list?.length > 0 && (
        <button
          type="button"
          className="link-action writing-switch"
          onClick={() => {
            setMode(other)
            setIndex(0)
            setLooking(other === 'copy')
          }}
        >
          {t(other === 'french' ? 'writing.toFrench' : 'writing.toCopy')}
        </button>
      )}
      <WritingCredits />
    </main>
  )
}

export default function Writing({ view }) {
  if (view === 'dictation') return <Dictation />
  if (view === 'sentence') return <Sentence />
  return <Hub />
}
