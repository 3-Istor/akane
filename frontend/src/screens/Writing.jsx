import { lazy, Suspense, useEffect, useMemo, useState } from 'react'
import { getWritingExpressions, getWritingKanji, getWritingSentences, getWritingToday, getWritingWords } from '../api.js'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import Icon from '../components/Icon.jsx'
import Kana from '../components/Kana.jsx'
import SpeakerButton from '../components/SpeakerButton.jsx'
import WritingCredits from '../components/writing/Credits.jsx'
import Exercise, { useWritingInput } from '../components/writing/Exercise.jsx'
import MissedKanji, { useWritingFlag, useWritingMisses } from '../components/writing/MissedKanji.jsx'
import PathItem from '../components/writing/PathItem.jsx'
import '../components/kanji/Kanji.css'
import '../components/writing/Writing.css'
import { useT } from '../i18n/index.js'
import { wordUrl } from '../lib/audio.js'
import { storyHash } from '../lib/endstate.js'
import { errorMessage } from '../lib/errors.js'
import { afterRating } from '../lib/writingPath.js'
import { track } from '../lib/track.js'
import { go } from '../router.js'
import { Gate as SoftGate } from '../components/debut/Lazy.jsx'

// The day's slot, the same chunk as the session's (Écrire, le parcours).
const loadWritingSlot = () => import('../components/writing/WritingSlot.jsx')
const WritingSlot = lazy(loadWritingSlot)

const WORDS_PER_ROUND = 6

function query() {
  return new URLSearchParams(window.location.hash.split('?')[1] ?? '')
}

function Header({ back, label }) {
  const t = useT()
  return (
    <>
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
    <SoftGate />
    </>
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
  // Écrire, le parcours: the day's path first, then kanji one by one and the expressions; then the dictation and the
  // sentences of the stories read.
  const entries = [
    { href: '#/ecrire/parcours', jp: '道', name: 'ecrire.hub.path', sub: 'ecrire.hub.pathSub' },
    { href: '#/ecrire/kanji', jp: '字', name: 'ecrire.hub.kanji', sub: 'ecrire.hub.kanjiSub' },
    { href: '#/ecrire/expressions', jp: '言', name: 'ecrire.hub.expressions', sub: 'ecrire.hub.expressionsSub' },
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
            {entries.map((e, i) => (
              <li key={e.href}>
                {i === 4 && <h2 className="writing-hub__head">{t('ecrire.hub.sentences')}</h2>}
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

// ---------------------------------------------------------------- écrire, le parcours

// One list of path items written one after the other (kanji one by one, expressions): an item rated Again comes back
// once at the end, as in the day's slot.
function PathList({ load, progress, none }) {
  const t = useT()
  const on = useWritingFlag()
  const [data, setData] = useState(null)
  const [queue, setQueue] = useState([])
  const [index, setIndex] = useState(0)
  const [banner, setBanner] = useState('')
  const [input, setInput] = useWritingInput()
  useEffect(() => {
    if (!on) return undefined
    let ignore = false
    load()
      .then((body) => {
        if (ignore) return
        setData(body)
        setQueue(body.items ?? [])
      })
      .catch((e) => !ignore && setBanner(errorMessage(e)))
    return () => {
      ignore = true
    }
  }, [on, load])
  const item = queue[index]
  const next = (result) => {
    const nextQueue = afterRating(queue, index, result)
    setQueue(nextQueue)
    setIndex(index + 1)
  }
  return (
    <main className="kanji-screen writing-screen">
      <Header back="#/ecrire" label={t('writing.backHub')} />
      <Banner>{banner}</Banner>
      {!on && <Off />}
      {on && data && <p className="kanji-screen__intro">{progress(data)}</p>}
      {on && data && !queue.length && (
        <section className="card">
          <p>{none}</p>
        </section>
      )}
      {on && item && (
        <>
          <p className="writing-slot__again">{t('ecrire.slot.count', { n: index + 1, total: queue.length })}</p>
          <PathItem key={`${item.key}:${index}`} item={item} round={index} input={input} onInput={setInput} onNext={next} />
        </>
      )}
      {on && data && queue.length > 0 && !item && (
        <section className="card">
          <p>{t('ecrire.list.done')}</p>
          <a className="link-action" href="#/ecrire">
            {t('writing.backHub')}
          </a>
        </section>
      )}
      <WritingCredits />
    </main>
  )
}

function KanjiOneByOne() {
  const t = useT()
  const char = useMemo(() => query().get('char'), [])
  const load = useMemo(() => () => getWritingKanji(char), [char])
  useEffect(() => {
    track('writing_open', { feature: 'writing', props: { exercise: 'kanji', char: Boolean(char) } })
  }, [char])
  return (
    <PathList
      load={load}
      progress={(d) => t('ecrire.kanji.progress', { n: d.written, total: d.pool })}
      none={t('ecrire.kanji.none')}
    />
  )
}

function Expressions() {
  const t = useT()
  useEffect(() => {
    track('writing_open', { feature: 'writing', props: { exercise: 'expressions' } })
  }, [])
  return (
    <PathList
      load={getWritingExpressions}
      progress={(d) => t('ecrire.expression.progress', { n: d.written, total: d.total })}
      none={t('ecrire.slot.empty')}
    />
  )
}

// The day's path replayed from Pratiquer: the same slot as in the session, its budget shown but never in the way.
function Path() {
  const t = useT()
  const on = useWritingFlag()
  const [slot, setSlot] = useState(null)
  const [banner, setBanner] = useState('')
  useEffect(() => {
    if (!on) return undefined
    let ignore = false
    track('writing_open', { feature: 'writing', props: { exercise: 'path' } })
    // The slot is drawn once its chunk is here (no error boundary: a failed load says so in the banner).
    Promise.all([getWritingToday(), loadWritingSlot()])
      .then(([body]) => !ignore && setSlot(body))
      .catch((e) => !ignore && setBanner(errorMessage(e)))
    return () => {
      ignore = true
    }
  }, [on])
  return (
    <main className="kanji-screen writing-screen">
      <Header back="#/ecrire" label={t('writing.backHub')} />
      <Banner>{banner}</Banner>
      {!on && <Off />}
      {on && slot && (
        <Suspense fallback={<p className="kanji-screen__intro">{t('writing.loading')}</p>}>
          <WritingSlot slot={slot} mode="practice" onDone={() => go('/ecrire')} />
        </Suspense>
      )}
      <WritingCredits />
    </main>
  )
}

export default function Writing({ view }) {
  if (view === 'dictation') return <Dictation />
  if (view === 'sentence') return <Sentence />
  if (view === 'path') return <Path />
  if (view === 'kanji') return <KanjiOneByOne />
  if (view === 'expressions') return <Expressions />
  return <Hub />
}
