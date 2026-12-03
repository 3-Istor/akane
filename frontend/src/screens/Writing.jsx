import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { getWritingSentences, getWritingWords, postWritingAttempt } from '../api.js'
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
import { errorMessage } from '../lib/errors.js'
import { attemptChars, defaultForms, isKanji, targetText, typedMatches } from '../lib/writing.js'
import { sfxVerdict } from '../lib/sfx.js'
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
      <a className="link-action" href="#/labo">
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
      <Header back="#/progress" label={t('writing.backProgress')} />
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

// The pad on one target, the keyboard fallback, the check and its summary.
// target: {key, tokens, mode: 'dictation' | 'copy' | 'french'}; `hidden`: the pad waits (copy: still looking).
function Exercise({ target, exercise, onNext, nextLabel, children }) {
  const t = useT()
  const { rec, failed, retry } = useRecognizer()
  const [forms, setForms] = useState(() => defaultForms(target.tokens, target.mode))
  const [checked, setChecked] = useState(null) // {chars, ok, total, missedKanji, typed?}
  const [keys, setKeys] = useState(false)
  const [typed, setTyped] = useState('')
  const [big, setBig] = useState(false)
  const [written, setWritten] = useState(0)
  const [banner, setBanner] = useState('')
  const pad = useRef(null)
  const typedRef = useRef(null)
  const startedAt = useRef(Date.now())

  const toggle = (i) => setForms((f) => f.map((x, k) => (k === i ? (x === 'kana' ? 'kanji' : 'kana') : x)))
  const onChange = useCallback((state) => setWritten(state.written), [])

  const check = () => {
    const { boxes, results } = pad.current.check()
    const chars = attemptChars(boxes, results)
    const ok = chars.filter((c) => c.ok).length
    const missedKanji = [...new Set(chars.filter((c) => !c.ok && isKanji(c.char)).map((c) => c.char))]
    // Kanji the recogniser has no pattern for (碗, 鎧, 兜, 輿): never counted, compared by eye with the tracing pad.
    const unread = [...new Set(boxes.filter((b, i) => results[i]?.status === 'unknown').map((b) => b.char))]
    setChecked({ chars, ok, total: boxes.filter((b) => b.write).length, missedKanji, unread })
    if (chars.length) sfxVerdict(ok === chars.length)
    track('writing_done', {
      feature: 'writing',
      props: { exercise, boxes: boxes.filter((b) => b.write).length, ok, via: 'pen', ms: Date.now() - startedAt.current },
    })
    if (chars.length) postWritingAttempt(exercise, chars).catch((e) => setBanner(errorMessage(e)))
  }

  const checkTyped = (value = typed) => {
    const good = typedMatches(value, target.tokens)
    setChecked({ chars: [], ok: good ? 1 : 0, total: 1, missedKanji: [], typed: good ? 'ok' : 'miss' })
    sfxVerdict(good)
    track('writing_done', { feature: 'writing', props: { exercise, boxes: 0, ok: good ? 1 : 0, via: 'keys' } })
  }

  const again = () => {
    pad.current?.reset()
    typedRef.current?.clear?.()
    setTyped('')
    setChecked(null)
    startedAt.current = Date.now()
  }

  const answer = targetText(target.tokens, forms)
  return (
    <>
      <Banner>{banner}</Banner>
      {children}
      <section className="kanji-screen__paper writing-paper" aria-label={t('writing.padLabel')}>
        {failed ? (
          <div>
            <p className="kanji-error">{t('writing.loadFailed')}</p>
            <button type="button" className="kanji-ctl" onClick={retry}>
              {t('common.retry')}
            </button>
          </div>
        ) : keys ? (
          <div className="writing-keys">
            <DemoInput ref={typedRef} id={`typed-${target.key}`} label={t('writing.keys.label')} onValue={setTyped} onEnter={checkTyped} autoFocus />
            <p className="muted writing-keys__note">{t('writing.keys.note')}</p>
          </div>
        ) : !rec ? (
          <p className="kanji-note">{t('writing.loading')}</p>
        ) : (
          <WritingPad
            key={target.key}
            ref={pad}
            tokens={target.tokens}
            forms={forms}
            onToggleForm={checked ? null : toggle}
            rec={rec}
            revealed={Boolean(checked)}
            big={big}
            onChange={onChange}
          />
        )}
        {checked && (
          <div className={`writing-result writing-result--${checked.typed ?? (checked.ok === checked.chars.length ? 'ok' : 'miss')}`} role="status">
            <p className="writing-result__answer" lang="ja">
              {target.text ?? answer}
            </p>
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
            {checked.missedKanji.length > 0 && (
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
          {checked ? (
            <>
              <Button variant="primary" block onClick={onNext}>
                {nextLabel}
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
            <button type="button" className="kanji-ctl kanji-ctl--quiet" aria-pressed={keys} onClick={() => setKeys((k) => !k)}>
              {t(keys ? 'writing.keys.back' : 'writing.keys.open')}
            </button>
          </div>
        )}
      </section>
    </>
  )
}

// ---------------------------------------------------------------- dictation

const shuffle = (list) => {
  const out = [...list]
  for (let i = out.length - 1; i > 0; i -= 1) {
    const j = Math.floor(Math.random() * (i + 1))
    ;[out[i], out[j]] = [out[j], out[i]]
  }
  return out
}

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
      .then((body) => !ignore && setWords((kanji.length ? body.words : shuffle(body.words)).slice(0, WORDS_PER_ROUND)))
      .catch((e) => !ignore && setBanner(errorMessage(e)))
    return () => {
      ignore = true
    }
  }, [on, kanji])
  const word = words?.[index]
  const target = useMemo(
    () => word && { key: `${word.slug}:${index}`, mode: 'dictation', text: word.jp, tokens: [{ t: word.jp, r: word.reading, accept_kana: word.accept_kana }] },
    [word, index],
  )
  const last = words && index >= words.length - 1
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
          nextLabel={last ? t('writing.finish') : t('writing.next')}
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
  const [looking, setLooking] = useState(mode === 'copy')
  const [banner, setBanner] = useState('')
  useEffect(() => {
    if (!on) return undefined
    let ignore = false
    getWritingSentences(story)
      .then((body) => !ignore && setAll(shuffle(body.sentences)))
      .catch((e) => !ignore && setBanner(errorMessage(e)))
    return () => {
      ignore = true
    }
  }, [on, story])
  useEffect(() => {
    if (on) track('writing_open', { feature: 'writing', props: { exercise: mode, story: Boolean(story) } })
  }, [on, mode, story])
  const list = useMemo(() => (all && mode === 'french' ? all.filter((s) => s.fr) : all), [all, mode])
  const sentence = list?.[index]
  const target = useMemo(() => sentence && { key: `${sentence.id}:${mode}`, mode, text: sentence.text, tokens: sentence.tokens }, [sentence, mode])
  const next = () => {
    setIndex((i) => (i + 1) % list.length)
    setLooking(mode === 'copy')
  }
  const segments = sentence?.tokens.map((tok) => (tok.r ? { t: tok.t, r: tok.r } : { t: tok.t }))
  const other = mode === 'copy' ? 'french' : 'copy'
  return (
    <main className="kanji-screen writing-screen">
      <Header back={story ? `#/story/${encodeURIComponent(story)}` : '#/ecrire'} label={t(story ? 'writing.backStory' : 'writing.backHub')} />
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
      {on && sentence && looking && (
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
      {on && target && !looking && (
        <Exercise key={target.key} target={target} exercise={mode} nextLabel={t('writing.nextSentence')} onNext={next}>
          <section className="card writing-prompt">
            {mode === 'copy' ? (
              <>
                <p className="writing-prompt__step">{t('writing.copy.write')}</p>
                <button type="button" className="kanji-ctl kanji-ctl--quiet" onClick={() => setLooking(true)}>
                  {t('writing.copy.peek')}
                </button>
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
