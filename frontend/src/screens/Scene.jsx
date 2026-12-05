import { useEffect, useRef, useState } from 'react'
import { bind, unbind } from 'wanakana'
import { getScene, getScenePrompt, rateSceneTask } from '../api.js'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import Icon from '../components/Icon.jsx'
import Kana from '../components/Kana.jsx'
import SpeakerButton from '../components/SpeakerButton.jsx'
import ListenWord from '../components/ListenWord.jsx'
import { useT } from '../i18n/index.js'
import { isMissing, play, probe, wordUrl } from '../lib/audio.js'
import { errorMessage } from '../lib/errors.js'
import { sfx, sfxVerdict } from '../lib/sfx.js'
import { answerText, copyText, FEATURE, judge, sentenceUrl, tilesFor, tilesText } from '../lib/scenes.js'
import { track } from '../lib/track.js'
import './Scenes.css'

const MODE_KEY = 'akane.scenes.mode'

function readMode() {
  try {
    return window.localStorage.getItem(MODE_KEY) === 'typing' ? 'typing' : 'tiles'
  } catch {
    return 'tiles'
  }
}

function saveMode(mode) {
  try {
    window.localStorage.setItem(MODE_KEY, mode)
  } catch {
    // Private mode: the choice lasts until the page is reloaded.
  }
}

const hasKanji = (text) => /[㐀-鿿々]/.test(text)

// One tile or token, with its reading above when it has kanji.
function Word({ t, r }) {
  if (!r || !hasKanji(t)) return t
  return (
    <ruby>
      {t}
      <rp>(</rp>
      <rt>{r}</rt>
      <rp>)</rp>
    </ruby>
  )
}

export function Tiles({ task, onCheck, disabled }) {
  const t = useT()
  const [pool, setPool] = useState(() => tilesFor(task))
  const [chosen, setChosen] = useState([])
  const take = (tile) => {
    sfx('tap')
    setPool((list) => list.filter((x) => x.key !== tile.key))
    setChosen((list) => [...list, tile])
  }
  const give = (tile) => {
    sfx('tap')
    setChosen((list) => list.filter((x) => x.key !== tile.key))
    setPool((list) => [...list, tile])
  }
  return (
    <div className="scene-tiles">
      <p className="visually-hidden" id={`line-${task.id}`}>
        {t('scenes.yourSentence')}
      </p>
      <div className="scene-tiles__line" lang="ja" aria-labelledby={`line-${task.id}`} aria-live="polite">
        {chosen.length === 0 && <span className="scene-tiles__hint">{t('scenes.tapTiles')}</span>}
        {chosen.map((tile) => (
          <button
            key={tile.key}
            type="button"
            className="scene-tile scene-tile--placed"
            disabled={disabled}
            aria-label={t('scenes.removeTile', { word: tile.t })}
            onClick={() => give(tile)}
          >
            <Word t={tile.t} r={tile.r} />
          </button>
        ))}
      </div>
      <div className="scene-tiles__pool" lang="ja">
        {pool.map((tile) => (
          <button
            key={tile.key}
            type="button"
            className="scene-tile"
            disabled={disabled}
            aria-label={t('scenes.addTile', { word: tile.t })}
            onClick={() => take(tile)}
          >
            <Word t={tile.t} r={tile.r} />
          </button>
        ))}
      </div>
      {!disabled && (
        <div className="scene-task__actions">
          <Button variant="primary" block disabled={chosen.length === 0} onClick={() => onCheck(tilesText(chosen))}>
            {t('scenes.check')}
          </Button>
          <button type="button" className="link-action" onClick={() => onCheck('')}>
            {t('scenes.dontKnow')}
          </button>
        </div>
      )}
    </div>
  )
}

// Typed in kana: romaji turns into hiragana as it is typed (WanaKana), like the reading cards.
function Typing({ task, onCheck, disabled }) {
  const t = useT()
  const ref = useRef(null)
  useEffect(() => {
    const input = ref.current
    if (!input) return undefined
    bind(input, { IMEMode: 'toHiragana' })
    return () => unbind(input)
  }, [])
  const submit = (event) => {
    event.preventDefault()
    const value = ref.current?.value.trim() ?? ''
    if (value) onCheck(value)
  }
  return (
    <form className="scene-typing" onSubmit={submit}>
      <label className="scene-typing__label" htmlFor={`type-${task.id}`}>
        {t('scenes.typeLabel')}
      </label>
      <input
        ref={ref}
        id={`type-${task.id}`}
        className="scene-typing__input"
        type="text"
        lang="ja"
        autoComplete="off"
        autoCapitalize="off"
        autoCorrect="off"
        spellCheck={false}
        enterKeyHint="done"
        maxLength={80}
        disabled={disabled}
      />
      {!disabled && (
        <div className="scene-task__actions">
          <Button type="submit" variant="primary" block>
            {t('scenes.check')}
          </Button>
          <button type="button" className="link-action" onClick={() => onCheck('')}>
            {t('scenes.dontKnow')}
          </button>
        </div>
      )}
    </form>
  )
}

export function Feedback({ task, result }) {
  const t = useT()
  const ok = result.verdict !== 'wrong'
  const model = task.answers[result.index >= 0 ? result.index : 0]
  const others = task.answers.filter((a) => a !== model)
  return (
    <section
      className={`scene-feedback scene-feedback--${ok ? 'ok' : 'no'} choice-verdict choice-verdict--${ok ? 'ok' : 'ko'}`}
      aria-live="polite"
    >
      <p className="scene-feedback__verdict choice-verdict__line">
        <span className={`choice__mark choice__mark--${ok ? 'ok' : 'ko'}`} aria-hidden="true">
          <Icon name={ok ? 'check' : 'close'} size={15} strokeWidth={3.2} />
        </span>
        <span>{t(result.given ? `scenes.verdict.${result.verdict}` : 'scenes.verdict.shown')}</span>
      </p>
      {result.slip && <p className="scene-feedback__slip">{t(`scenes.slip.${result.slip}`)}</p>}
      <p className="scene-feedback__label">{t(ok ? 'scenes.yourAnswer' : 'scenes.model')}</p>
      <Kana segments={model} className="scene-feedback__answer" />
      {others.length > 0 && (
        <>
          <p className="scene-feedback__label">{t('scenes.otherWays')}</p>
          <ul className="scene-feedback__others">
            {others.map((a) => (
              <li key={answerText(a)}>
                <Kana segments={a} />
              </li>
            ))}
          </ul>
        </>
      )}
      {task.note && <p className="scene-feedback__note">{task.note}</p>}
    </section>
  )
}

// "Répète à voix haute": the whole sentence when its audio exists, else the key words one after the other.
function Shadowing({ scene, task }) {
  const t = useT()
  const url = sentenceUrl(scene, task.id)
  const [sentence, setSentence] = useState(() => !isMissing(url))
  useEffect(() => {
    let ignore = false
    probe(url).then((ok) => !ignore && setSentence(ok))
    return () => {
      ignore = true
    }
  }, [url])
  const playWords = () => {
    const urls = task.words.map((w) => wordUrl(w.slug))
    const next = (i) => {
      if (i < urls.length) play(urls[i], { onEnd: () => next(i + 1), onError: () => next(i + 1) })
    }
    track('audio_play', { feature: FEATURE, props: { what: 'scene_words' } })
    next(0)
  }
  return (
    <section className="scene-shadow" aria-labelledby={`shadow-${task.id}`}>
      <h3 id={`shadow-${task.id}`} className="scene-shadow__title">
        {t('scenes.shadowTitle')}
      </h3>
      <p className="scene-shadow__text">{t(sentence ? 'scenes.shadowSentence' : 'scenes.shadowWords')}</p>
      {sentence && <SpeakerButton url={url} label={t('scenes.listenSentence')} />}
      {task.words.length > 0 && (
        <>
          {!sentence && (
            <Button variant="paper" size="sm" onClick={playWords}>
              {t('scenes.listenWords')}
            </Button>
          )}
          <ul className="scene-shadow__words">
            {task.words.map((w) => (
              <li key={w.slug} className="scene-word">
                <ListenWord slug={w.slug} word={w.jp} />
                <span className="scene-word__line">
                  <span lang="ja" className="scene-word__jp">
                    {w.jp}
                  </span>
                  {w.reading !== w.jp && (
                    <span lang="ja" className="scene-word__reading">
                      {w.reading}
                    </span>
                  )}
                </span>
                <span className="scene-word__meaning">{w.meaning_fr}</span>
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  )
}

function Rate({ onRate, busy }) {
  const t = useT()
  return (
    <div className="scene-rate" role="group" aria-label={t('scenes.rateLabel')}>
      <p className="scene-rate__question">{t('scenes.rateQuestion')}</p>
      <div className="scene-rate__buttons">
        {['easy', 'hesitated', 'stuck'].map((r) => (
          <button key={r} type="button" className={`scene-rate__button scene-rate__button--${r}`} disabled={busy}
            onClick={() => onRate(r)}>
            {t(`scenes.rating.${r}`)}
          </button>
        ))}
      </div>
      <p className="scene-rate__note">{t('scenes.rateNote')}</p>
    </div>
  )
}

function TaskCard({ scene, task, mode, onMode, onRated, position, total }) {
  const t = useT()
  const [result, setResult] = useState(null)
  const [busy, setBusy] = useState(false)
  const check = (text) => {
    const verdict = { ...judge(text, task.answers), given: Boolean(text) }
    // A sound only for an answer given: "show me" is not a mistake.
    if (verdict.given) sfxVerdict(verdict.verdict !== 'wrong')
    setResult(verdict)
  }
  const rate = async (rating) => {
    setBusy(true)
    const correct = result.given ? result.verdict !== 'wrong' : false
    try {
      await rateSceneTask(scene, task.id, rating, correct, mode)
      onRated(task.id, rating, null)
    } catch (error) {
      onRated(task.id, rating, errorMessage(error))
    } finally {
      setBusy(false)
    }
  }
  return (
    <article className="card scene-task" aria-labelledby={`task-${task.id}`}>
      <p className="scene-task__count">{t('scenes.taskCount', { n: position, total })}</p>
      <h2 id={`task-${task.id}`} className="scene-task__prompt">
        {task.prompt}
      </h2>
      {task.cue && (
        <div className="scene-cue">
          <Kana segments={task.cue.segments} className="scene-cue__jp" />
          <p className="scene-cue__translation">{task.cue.translation}</p>
        </div>
      )}
      <div className="scene-mode" role="group" aria-label={t('scenes.modeLabel')}>
        {['tiles', 'typing'].map((m) => (
          <button key={m} type="button" className="scene-mode__button" aria-pressed={mode === m} disabled={Boolean(result)}
            onClick={() => onMode(m)}>
            {t(`scenes.mode.${m}`)}
          </button>
        ))}
      </div>
      {mode === 'tiles' ? (
        <Tiles task={task} onCheck={check} disabled={Boolean(result)} />
      ) : (
        <Typing task={task} onCheck={check} disabled={Boolean(result)} />
      )}
      {result && (
        <>
          <Feedback task={task} result={result} />
          <Shadowing scene={scene} task={task} />
          <Rate onRate={rate} busy={busy} />
        </>
      )}
    </article>
  )
}

// "Continuer avec Claude": the text is shown first, open, above the links; the app only opens a link in the
// learner's own Claude.
export function ClaudeLinks({ data, onSent = () => {} }) {
  const t = useT()
  const [status, setStatus] = useState('')
  const [open, setOpen] = useState(true)
  const openWeb = () => {
    onSent('web')
    window.open(data.web_url, '_blank', 'noopener,noreferrer')
  }
  const copy = async () => {
    const ok = await copyText(data.prompt)
    if (ok) onSent('copy')
    else setOpen(true)
    setStatus(t(ok ? 'scenes.claude.copied' : 'scenes.claude.copyFailed'))
  }
  return (
    <>
      <details className="scene-claude__prompt" open={open} onToggle={(e) => setOpen(e.currentTarget.open)}>
        <summary>{t('scenes.claude.show', { n: data.words })}</summary>
        <pre tabIndex={0}>{data.prompt}</pre>
      </details>
      <Button variant="indigo" block onClick={openWeb}>
        {t('scenes.claude.open')}
      </Button>
      <div className="scene-claude__more">
        <a className="link-action" href={data.app_url} onClick={() => onSent('app')}>
          {t('scenes.claude.app')}
        </a>
        <button type="button" className="link-action" onClick={copy}>
          {t('scenes.claude.copy')}
        </button>
      </div>
      <p className="scene-claude__status" role="status">
        {status}
      </p>
      <p className="scene-claude__privacy">{t('scenes.claude.privacy')}</p>
    </>
  )
}

export function ClaudeBlock({ slug }) {
  const t = useT()
  const [data, setData] = useState(null)
  const [failed, setFailed] = useState(false)
  useEffect(() => {
    let ignore = false
    getScenePrompt(slug)
      .then((d) => !ignore && setData(d))
      .catch(() => !ignore && setFailed(true))
    return () => {
      ignore = true
    }
  }, [slug])
  const sent = (via) => track('scene_claude', { feature: FEATURE, props: { scene: slug, via } })
  return (
    <section className="card scene-claude" aria-labelledby="claude-title">
      <h2 id="claude-title" className="scene-claude__title">
        {t('scenes.claude.title')}
      </h2>
      <p>{t('scenes.claude.text')}</p>
      {failed && <p className="muted">{t('scenes.claude.failed')}</p>}
      {data && <ClaudeLinks data={data} onSent={sent} />}
    </section>
  )
}

function Done({ scene, ratings, onAgain }) {
  const t = useT()
  return (
    <section className="card scene-done" aria-labelledby="scene-done-title">
      <span className="scene-done__hanko" lang="ja" aria-hidden="true">
        話
      </span>
      <h2 id="scene-done-title" className="scene-done__title" tabIndex={-1}>
        {t('scenes.doneTitle')}
      </h2>
      <ul className="scene-done__list">
        {scene.items.map((task) => (
          <li key={task.id}>
            <span>{task.prompt}</span>
            <span className={`scene-done__rating scene-done__rating--${ratings[task.id] ?? 'none'}`}>
              {ratings[task.id] ? t(`scenes.rating.${ratings[task.id]}`) : t('scenes.skipped')}
            </span>
          </li>
        ))}
      </ul>
      <p className="muted">{t('scenes.doneText')}</p>
      <Button variant="paper" block onClick={onAgain}>
        {t('scenes.again')}
      </Button>
    </section>
  )
}

export default function Scene({ slug }) {
  const t = useT()
  const [scene, setScene] = useState(null)
  const [error, setError] = useState('')
  const [missing, setMissing] = useState(false)
  const [index, setIndex] = useState(0)
  const [ratings, setRatings] = useState({})
  const [mode, setMode] = useState(readMode)
  const [round, setRound] = useState(0)
  const [note, setNote] = useState('')
  const top = useRef(null)

  useEffect(() => {
    let ignore = false
    getScene(slug)
      .then((data) => {
        if (ignore) return
        setScene(data)
        setIndex(0)
        setRatings({})
      })
      .catch((e) => {
        if (ignore) return
        if (e?.status === 404) setMissing(true)
        else setError(errorMessage(e))
      })
    return () => {
      ignore = true
    }
  }, [slug, round])

  const changeMode = (m) => {
    setMode(m)
    saveMode(m)
  }

  const rated = (taskId, rating, failure) => {
    setRatings((r) => ({ ...r, [taskId]: rating }))
    setNote(failure ? t('scenes.notSaved') : '')
    setIndex((i) => i + 1)
    top.current?.scrollIntoView?.({ behavior: 'smooth', block: 'start' })
  }

  if (missing) {
    return (
      <main className="scenes">
        <p>{t('scenes.missing')}</p>
        <a href="#/scenes" className="link-action">
          {t('scenes.back')}
        </a>
      </main>
    )
  }

  const items = scene?.items ?? []
  const task = items[index]
  return (
    <main className="scenes scene">
      <header className="scene-head" ref={top}>
        <a href="#/scenes" className="scene-head__back" aria-label={t('scenes.back')}>
          <Icon name="chevron-left" size={22} />
        </a>
        {scene && (
          <>
            <span className="scene-hanko" lang="ja" aria-hidden="true">
              {scene.icon}
            </span>
            <div className="scene-head__text">
              <p className="scene-head__jp" lang="ja">
                {scene.jp}
              </p>
              <h1 className="scene-head__title">{scene.title}</h1>
            </div>
          </>
        )}
      </header>
      <Banner>{error}</Banner>
      {scene && (
        <>
          <p className="scene-place">
            {scene.place} <span className="scene-place__role">{t('scenes.facing', { role: scene.role })}</span>
          </p>
          {!scene.on ? (
            <section className="card scenes-off">
              <p>{t('scenes.off')}</p>
              <a href="#/moi/experiences" className="link-action">
                {t('scenes.offLink')}
              </a>
            </section>
          ) : (
            <>
              <p className="scene-note" role="status">
                {note}
              </p>
              {task ? (
                <TaskCard
                  key={`${round}-${task.id}`}
                  scene={scene.slug}
                  task={task}
                  mode={mode}
                  onMode={changeMode}
                  onRated={rated}
                  position={index + 1}
                  total={items.length}
                />
              ) : (
                <Done scene={scene} ratings={ratings} onAgain={() => setRound((n) => n + 1)} />
              )}
              <details className="scene-tip">
                <summary>{t('scenes.tipTitle')}</summary>
                <p>{scene.tip}</p>
              </details>
              <ClaudeBlock slug={scene.slug} />
            </>
          )}
          {scene.stories.length > 0 && (
            <p className="scene-stories">
              {t('scenes.stories')}{' '}
              {scene.stories.map((s, i) => (
                <span key={s.slug}>
                  {i > 0 && ', '}
                  <a href={`#/story/${s.slug}`}>{s.title}</a>
                </span>
              ))}
            </p>
          )}
          <p className="scenes__credit">
            {t('common.voice')} VOICEVOX:<span lang="ja">四国めたん</span>
          </p>
        </>
      )}
    </main>
  )
}
