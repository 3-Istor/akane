import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { chooseInEpisode, finishEpisode, getEpisode, startEpisode } from '../api.js'
import { ChoiceVerdict, choiceClass, choiceState } from '../components/Choice.jsx'
import Icon from '../components/Icon.jsx'
import Kana from '../components/Kana.jsx'
import { Romaji as RomajiHint } from '../components/debut/Lazy.jsx'
import ListenWord from '../components/ListenWord.jsx'
import SoundToggle from '../components/SoundToggle.jsx'
import SpeakerButton from '../components/SpeakerButton.jsx'
import episodesTexts from '../i18n/episodes.js'
import { addTexts, getLanguage, useT } from '../i18n/index.js'
import { playSpoken, readAutoListen, stop } from '../lib/audio.js'
import {
  actorBox, fadeOf, flakes, keepPunctuation, formatDay, lightsShow, lineAudio, OFFSTAGE, plain, propBox, speakerOf, stageAt, steps,
  waitWords,
} from '../lib/episode.js'
import { errorMessage } from '../lib/errors.js'
import { useKept } from '../lib/kept.js'
import { liftLoops, reducedMotion } from '../lib/motion.js'
import { readFurigana, saveFurigana } from '../lib/reader.js'
import { sfx } from '../lib/sfx.js'
import './Episode.css'

addTexts(episodesTexts)

// Le lecteur d'épisodes (docs/superpowers/specs/2026-12-06-episodes-design.md): a paper theatre on top (the decor
// of the world's drawings, the inhabitants breathing, blinking and bouncing as they speak), the speech bubble below
// (Japanese with furigana, a gloss per word, the line's voice when it exists, French on demand). One tap a beat.
// Only transform and opacity move; every endless loop is a Web Animation held still out of sight (liftLoops).

let audioIndex = null
function loadAudioIndex() {
  if (!audioIndex) {
    audioIndex = fetch('/audio/monde/index.json', { cache: 'no-cache' })
      .then((r) => (r.ok ? r.json() : { lines: [] }))
      .then((d) => {
        // The lines voiced, and the credits of the world's voices (tools/voice/monde_voices.py writes both).
        const set = new Set(Array.isArray(d?.lines) ? d.lines : [])
        set.credits = Array.isArray(d?.credits) ? d.credits.filter((c) => typeof c === 'string') : []
        return set
      })
      .catch(() => new Set())
  }
  return audioIndex
}

const artSrc = (art, seasonal, season) => `/monde/${art}${seasonal ? `-${season}` : ''}.svg`

function Prop({ prop, season, lit, time, onLook, looking }) {
  const box = propBox(prop)
  const style = { left: `${box.left}%`, top: `${box.top}%`, width: `${box.width}%`, height: `${box.height}%` }
  const img = (
    <img
      src={artSrc(prop.art, prop.seasonal, season)}
      alt=""
      draggable="false"
      className={`ep-prop__img${prop.flip ? ' ep-prop__img--flip' : ''}`}
    />
  )
  const halos = lit && lightsShow(time)
    ? box.halos.map((h, i) => (
        <span key={i} className="ep-halo" style={{ left: `${h.x}%`, top: `${h.y}%`, width: `${h.r * 2}%` }} aria-hidden="true" />
      ))
    : null
  if (!prop.name) {
    return (
      <div className={`ep-prop ep-prop--z${prop.z}`} style={style} aria-hidden="true">
        {img}
        {halos}
      </div>
    )
  }
  return (
    <button
      type="button"
      className={`ep-prop ep-prop--z${prop.z} ep-prop--named${looking ? ' is-looking' : ''}`}
      style={style}
      aria-label={`${plain(prop.name.seg)}, ${prop.name.fr}`}
      aria-expanded={looking}
      onClick={(e) => {
        e.stopPropagation()
        onLook(looking ? null : prop.id)
      }}
    >
      {img}
      {halos}
    </button>
  )
}

function Actor({ actor, cast, talking, pose, still, index }) {
  const box = actorBox(cast)
  const enter = actor.motion?.startsWith('enter-') ? actor.motion.slice(6) : null
  const from = enter ? ((OFFSTAGE[enter] - actor.x) / box.width) * 100 : 0
  const parts = cast.parts ?? {}
  const pivot = parts.pivot ?? [cast.w / 2, cast.h]
  return (
    <div className="ep-slot" style={{ transform: `translateX(${actor.x}%)` }} data-who={actor.who}>
      <div
        className={[
          'ep-actor',
          enter && !still && 'ep-actor--enter',
          enter && still && 'ep-actor--fade-in',
          actor.motion?.startsWith('exit-') && 'ep-actor--exit',
          talking && 'is-talking',
          talking && pose && `ep-pose--${pose}`,
        ].filter(Boolean).join(' ')}
        style={{ left: `${box.left}%`, top: `${box.top}%`, width: `${box.width}%`, height: `${box.height}%`, '--from': `${from}%` }}
      >
        <div className="ep-figure">
          <div className={`ep-turn${actor.facing === 'w' ? ' ep-turn--west' : ''}`}>
            <div className="ep-body" style={{ animationDelay: `${-index * 0.9}s` }}>
              {parts.tail && (
                <img
                  src={`/monde/${parts.tail}.svg`}
                  alt=""
                  className="ep-tail"
                  style={{ transformOrigin: `${(pivot[0] / cast.w) * 100}% ${(pivot[1] / cast.h) * 100}%` }}
                  draggable="false"
                />
              )}
              <img src={`/monde/${cast.art}.svg`} alt="" className="ep-sprite" draggable="false" />
              {parts.blink && (
                <img
                  src={`/monde/${parts.blink}.svg`}
                  alt=""
                  className="ep-blink"
                  style={{ animationDelay: `${-index * 1.7 - 0.4}s` }}
                  draggable="false"
                />
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

export function Stage({ scene, upto, cast, speaker, pose, look, onLook, still }) {
  const root = useRef(null)
  useEffect(() => liftLoops(root.current), [])
  const { decor } = scene
  const { actors, lit } = stageAt(scene, upto)
  const back = decor.props.filter((p) => p.z < 2)
  const front = decor.props.filter((p) => p.z === 2)
  const looked = decor.props.find((p) => p.id === look)
  return (
    <div
      ref={root}
      className={`ep-stage ep-stage--${decor.time} ep-stage--${decor.ground}`}
      role="img"
      aria-label={scene.caption}
    >
      <div className="ep-sky" />
      <div className="ep-hill ep-hill--far" />
      <div className="ep-hill ep-hill--near" />
      <div className="ep-ground" />
      {back.map((p) => (
        <Prop key={p.id} prop={p} season={decor.season} lit={lit[p.id]} time={decor.time} onLook={onLook} looking={look === p.id} />
      ))}
      {actors.map((a, i) =>
        cast[a.who] ? (
          <Actor key={a.who} actor={a} cast={cast[a.who]} talking={speaker === a.who} pose={pose} still={still} index={i} />
        ) : null,
      )}
      {front.map((p) => (
        <Prop key={p.id} prop={p} season={decor.season} lit={lit[p.id]} time={decor.time} onLook={onLook} looking={look === p.id} />
      ))}
      <div className="ep-tint" />
      {decor.weather === 'neige' && !still && (
        <div className="ep-snow" aria-hidden="true">
          {flakes().map((f, i) => (
            <span
              key={i}
              className="ep-flake"
              style={{
                left: `${f.x}%`,
                '--drift': `${f.drift}px`,
                '--size': `${f.size}px`,
                animationDuration: `${f.duration}s`,
                animationDelay: `${f.delay}s`,
              }}
            />
          ))}
        </div>
      )}
      {looked && (
        <div className="ep-look" role="note" onClick={(e) => e.stopPropagation()}>
          <Kana segments={looked.name.seg} showFurigana className="ep-look__jp" />
          <span className="ep-look__fr">{looked.name.fr}</span>
          {looked.name.seg.find((s) => s.s) && (
            <ListenWord slug={looked.name.seg.find((s) => s.s).s} word={plain(looked.name.seg)} />
          )}
        </div>
      )}
    </div>
  )
}

// One line: the Japanese (furigana as the learner set them, those read well fading), each word a button opening its
// gloss under the line, the voice when made, the translation on demand.
export function Line({ line, fade, furigana, showTr, audioSet, t, id }) {
  const [open, setOpen] = useState(-1)
  useEffect(() => setOpen(-1), [line])
  const segs = useMemo(() => keepPunctuation(line.seg), [line])
  const gloss = open >= 0 ? segs[open] : null
  const audio = lineAudio(line, audioSet)
  return (
    <div className="ep-line">
      <div className="ep-line__row">
        <Kana
          segments={segs}
          showFurigana={furigana}
          revealed={open >= 0 ? new Set([open]) : undefined}
          className="ep-line__jp"
          fade={fadeOf(segs, fade)}
          on={{
            onClick: (segment, event, i) => {
              event?.stopPropagation?.()
              setOpen((cur) => (cur === i ? -1 : i))
            },
          }}
          activeIndex={open}
          popupId={`${id}-gloss`}
        />
        {audio && <SpeakerButton url={audio} size="sm" label={t('episode.listenLine')} className="ep-line__voice" />}
      </div>
      {gloss && (
        <div className="ep-gloss" id={`${id}-gloss`} role="note" onClick={(e) => e.stopPropagation()}>
          <p className="ep-gloss__head">
            <span lang="ja" className="ep-gloss__word">{gloss.t}</span>
            {gloss.r && <span lang="ja" className="ep-gloss__reading">{gloss.r}</span>}
            {gloss.s && <ListenWord slug={gloss.s} word={gloss.t} />}
          </p>
          <RomajiHint text={gloss.r || gloss.t} className="ep-gloss__romaji" />
          <p className="ep-gloss__meaning">{gloss.g}</p>
          <button type="button" className="ep-gloss__close" aria-label={t('episode.glossClose')} onClick={() => setOpen(-1)}>
            ×
          </button>
        </div>
      )}
      {showTr && <p className="ep-line__tr">{line.fr}</p>}
    </div>
  )
}

export function Choice({ episodeId, beat, answer, setAnswer, furigana, showTr, t }) {
  const [busy, setBusy] = useState(false)
  const opts = beat.choose.options
  const right = answer.ok ? answer.chosen : answer.answer ?? null
  const done = Boolean(right)
  const pick = async (o) => {
    if (busy || done) return
    setBusy(true)
    const tries = (answer.tries ?? 0) + 1
    try {
      const r = await chooseInEpisode(episodeId, beat.id, o.id, tries)
      sfx(r.ok ? 'ok' : 'ko')
      setAnswer({ chosen: o.id, ok: r.ok, answer: r.answer, reply: r.reply, tries, wrong: [...(answer.wrong ?? []), ...(r.ok ? [] : [o.id])] })
    } catch {
      // The network failed: the options stay, one taps again.
    } finally {
      setBusy(false)
    }
  }
  const rightOpt = opts.find((o) => o.id === right)
  return (
    <div className="ep-choice">
      <p className="ep-choice__ask">{t('episode.choose')}</p>
      <ul className="ep-choice__list">
        {opts.map((o) => {
          const state = done
            ? choiceState({ answered: true, chosen: o.id === answer.chosen, right: o.id === right })
            : (answer.wrong ?? []).includes(o.id) ? 'ko' : null
          return (
            <li key={o.id}>
              <button
                type="button"
                className={`${choiceClass(state)} ep-choice__opt`}
                disabled={busy || done || (answer.wrong ?? []).includes(o.id)}
                onClick={(e) => {
                  e.stopPropagation()
                  pick(o)
                }}
              >
                <span lang="ja" className="ep-choice__jp">
                  <Kana segments={o.seg} showFurigana={furigana} />
                </span>
                {showTr && <span className="ep-choice__tr">{o.fr}</span>}
              </button>
            </li>
          )
        })}
      </ul>
      {/* A first miss is answered by the inhabitant (the reply above); the verdict once it is settled. */}
      <ChoiceVerdict right={done ? answer.ok : null} answer={rightOpt ? plain(rightOpt.seg) : ''} />
    </div>
  )
}

export default function Episode({ id }) {
  const t = useT()
  const [ep, setEp] = useState(null)
  const [error, setError] = useState('')
  const [phase, setPhase] = useState('intro') // intro | play | end
  const [pos, setPos] = useState(0)
  const [showTr, setShowTr] = useState(false)
  const [furigana, setFurigana] = useState(readFurigana)
  const [answers, setAnswers] = useState({})
  const [look, setLook] = useState(null)
  const [audioSet, setAudioSet] = useState(null)
  const [next, setNext] = useState(null)
  const still = useMemo(() => reducedMotion(), [])
  const bubble = useRef(null)
  const account = useKept('/me')
  const monde = account.data?.flags?.monde !== false

  useEffect(() => {
    let ignore = false
    getEpisode(id)
      .then((d) => {
        if (ignore) return
        setEp(d)
        setNext(d.next)
      })
      .catch((e) => !ignore && setError(e?.status === 409 ? t('episode.notYet') : e?.status === 403 ? t('episodes.off') : errorMessage(e)))
    loadAudioIndex().then((s) => !ignore && setAudioSet(s))
    return () => {
      ignore = true
      stop()
    }
  }, [id, t])

  const list = useMemo(() => steps(ep), [ep])
  const step = list[pos]
  const scene = step ? ep.scenes[step.scene] : null
  const beat = step?.kind === 'beat' ? step.beat : null
  const answer = (beat?.id && answers[beat.id]) || {}
  const choiceOpen = Boolean(beat?.choose) && !(answer.ok || answer.answer)
  // The line shown: the beat's own, or the reply to the last answer of a choice, or its prompt.
  const line = beat?.line ?? (beat?.choose ? (answer.reply?.[0] ?? beat.choose.prompt) : null)
  const speaker = line?.who ?? speakerOf(beat)

  // Each new line heard at once when "Écoute automatique" is on and its voice exists.
  useEffect(() => {
    if (phase !== 'play' || !line) return
    const url = lineAudio(line, audioSet)
    if (url && readAutoListen()) playSpoken(url)
  }, [line, phase, audioSet])

  useEffect(() => setLook(null), [pos])

  const begin = async () => {
    try {
      await startEpisode(id)
      setPhase('play')
      setPos(0)
      setAnswers({})
      sfx('tap')
    } catch (e) {
      setError(e?.status === 409 ? t('episode.beginLater') : errorMessage(e))
    }
  }

  const go = useCallback(
    async (delta) => {
      if (phase !== 'play') return
      if (delta > 0 && choiceOpen) return
      const to = pos + delta
      if (to < 0) return
      stop()
      if (to >= list.length) {
        setPhase('end')
        sfx('done')
        try {
          await finishEpisode(id)
          const fresh = await getEpisode(id)
          setNext(fresh.next)
        } catch {
          // The end is shown anyway; the next visit says what comes next.
        }
        return
      }
      if (list[to].scene !== list[pos].scene) sfx('flip')
      setPos(to)
    },
    [phase, choiceOpen, pos, list, id],
  )

  useEffect(() => {
    const onKey = (e) => {
      const tag = e.target?.tagName
      if (tag === 'BUTTON' || tag === 'INPUT' || tag === 'A' || tag === 'TEXTAREA') return
      if (e.key === 'ArrowRight' || e.key === 'Enter' || e.key === ' ') {
        e.preventDefault()
        go(1)
      } else if (e.key === 'ArrowLeft') {
        go(-1)
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [go])

  const toggleFurigana = () => {
    setFurigana((on) => {
      saveFurigana(!on)
      return !on
    })
  }

  if (error && !ep) {
    return (
      <main className="episode episode--message">
        <p className="episode__message">{error}</p>
        <a href="#/episodes" className="link-action">{t('episode.back')}</a>
      </main>
    )
  }
  if (!ep) return <main className="episode" aria-busy="true"><p className="episode__message">{t('episodes.loading')}</p></main>

  const castName = (who) => ep.cast[who]?.name_jp ?? who
  const sceneNo = step ? step.scene + 1 : 1
  // The world's voices' credits, when at least one line of this episode is voiced (they must stay visible then).
  const voiced = Boolean(audioSet) && list.some((x) => {
    const b = x.beat
    const lines = [b?.line, b?.choose?.prompt, ...(Object.values(answers).flatMap((a) => a.reply ?? []))]
    return lines.some((l) => lineAudio(l, audioSet))
  })
  const credits = voiced ? (audioSet.credits ?? []).map((c) => `VOICEVOX:${c}`) : []

  return (
    <main className={`episode${still ? ' episode--still' : ''}`}>
      <header className="episode__head">
        <a href="#/episodes" className="episode__back" aria-label={t('episode.back')}>
          <Icon name="close" size={22} />
        </a>
        <div className="episode__titles">
          <span className="episode__n">{t('episodes.episodeN', { n: ep.n })}</span>
          <h1 className="episode__title" lang="ja">{ep.title_jp}</h1>
        </div>
        <button
          type="button"
          className={`episode__tool${furigana ? ' is-on' : ''}`}
          aria-pressed={furigana}
          aria-label="Furigana"
          onClick={toggleFurigana}
          lang="ja"
        >
          ふ
        </button>
        <SoundToggle />
      </header>

      <Stage
        scene={scene ?? ep.scenes[0]}
        upto={phase === 'play' && step ? step.at : phase === 'end' ? (scene ?? ep.scenes[0]).beats.length - 1 : -1}
        cast={ep.cast}
        speaker={phase === 'play' ? speaker : null}
        pose={line?.pose}
        look={look}
        onLook={setLook}
        still={still}
      />

      {phase === 'intro' && (
        <section className="ep-bubble ep-bubble--intro">
          <p className="ep-intro__arc" lang="ja">{ep.arc.title_jp} · {ep.arc.title_fr}</p>
          <p className="ep-intro__fr">{ep.title_fr}</p>
          <p className="ep-intro__summary">{ep.summary_fr}</p>
          {ep.status === 'wait' ? (
            <>
              <p className="ep-intro__wait">{t('episode.beginLater')}</p>
              <a href="#/session" className="btn btn--primary btn--md btn--block">{t('episode.goSession')}</a>
            </>
          ) : (
            <button type="button" className="btn btn--primary btn--md btn--block" onClick={begin}>
              {t(ep.status === 'done' ? 'episodes.replay' : ep.status === 'seen' ? 'episodes.resume' : 'episode.begin')}
            </button>
          )}
          {error && <p className="ep-intro__wait" role="alert">{error}</p>}
          <p className="ep-intro__look">{t('episode.look')}</p>
        </section>
      )}

      {phase === 'play' && step && (
        <section
          ref={bubble}
          className={`ep-bubble${step.kind === 'caption' ? ' ep-bubble--caption' : ''}`}
          aria-live="polite"
          onClick={(e) => {
            if (e.target.closest('button, a, .ep-gloss')) return
            go(1)
          }}
        >
          {step.kind === 'caption' ? (
            <>
              <p className="ep-bubble__scene">{t('episode.scene', { n: sceneNo, total: ep.scenes.length })}</p>
              <p className="ep-caption">{scene.caption}</p>
            </>
          ) : (
            <>
              {line && (
                <>
                  <p className={`ep-name ep-name--${line.who}`}>
                    <span lang="ja">{castName(line.who)}</span>
                    <span className="ep-name__fr">{ep.cast[line.who]?.name_fr}</span>
                  </p>
                  <Line key={`${pos}-${answer.tries ?? 0}`} line={line} fade={ep.fade} furigana={furigana} showTr={showTr} audioSet={audioSet} t={t} id={`ep-${pos}`} />
                </>
              )}
              {beat?.choose && (
                <Choice
                  episodeId={id}
                  beat={beat}
                  answer={answer}
                  setAnswer={(a) => setAnswers((all) => ({ ...all, [beat.id]: a }))}
                  furigana={furigana}
                  showTr={showTr}
                  t={t}
                />
              )}
            </>
          )}
          <div className="ep-bubble__nav">
            <button type="button" className="ep-nav ep-nav--prev" onClick={() => go(-1)} disabled={pos === 0} aria-label={t('episode.prev')}>
              <Icon name="chevron-left" size={20} />
            </button>
            {step.kind === 'beat' && (
              <button type="button" className={`ep-nav ep-nav--tr${showTr ? ' is-on' : ''}`} aria-pressed={showTr} onClick={() => setShowTr((v) => !v)}>
                {t('episode.translate')}
              </button>
            )}
            <button type="button" className="ep-nav ep-nav--next" onClick={() => go(1)} disabled={choiceOpen}>
              {t('episode.next')} <Icon name="chevron-right" size={20} />
            </button>
          </div>
        </section>
      )}

      {phase === 'end' && (
        <section className="ep-bubble ep-bubble--end" aria-live="polite">
          <p className="ep-end__title">{t('episode.endTitle', { n: ep.n })}</p>
          <p className="ep-end__next">{t('episode.endNext')}</p>
          {next ? (
            next.status !== 'open' && next.wait && (
              <p className="ep-end__wait">{(({ key, vars }) => t(key, vars))(waitWords(next.wait, (iso) => formatDay(iso, getLanguage())))}</p>
            )
          ) : (
            <p className="ep-end__wait">{t('episode.endArc')}</p>
          )}
          {next?.status === 'open' && (
            <a href={`#/episodes/${encodeURIComponent(next.id)}`} className="btn btn--primary btn--md btn--block">
              {t('episodes.episodeN', { n: next.n })} · {t('episodes.play')}
            </a>
          )}
          {ep.quest && monde && (
            // The world's quest that carries this part of the arc on (its own screen says when it is closed or off).
            <a href="#/monde" className="btn btn--paper btn--md btn--block">{t('episode.toWorld')}</a>
          )}
          <button type="button" className="btn btn--paper btn--md btn--block" onClick={begin}>{t('episode.replay')}</button>
          <a href="#/episodes" className="btn btn--paper btn--md btn--block">{t('episode.toList')}</a>
          {credits.length > 0 && <p className="ep-end__credits">{t('episode.voices', { voices: credits.join(', ') })}</p>}
        </section>
      )}
    </main>
  )
}
