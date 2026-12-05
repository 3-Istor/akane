// Le monde (#/monde, Labo flag `monde`): the shrine in paper cut-outs, open once the day's session is done.
// The canvas (monde/engine.js, PixiJS in its own chunk) draws and walks; everything one reads or answers is here,
// in the DOM over it: Kon's lines with furigana and glosses, the choices (judged by the server), "Aller à…",
// the lock and the switch. Design: docs/superpowers/specs/2026-12-05-monde.md.
import { useCallback, useEffect, useRef, useState } from 'react'
import { ApiError } from '../api.js'
import Art from '../components/Art.jsx'
import Button from '../components/Button.jsx'
import { ChoiceMark, ChoiceVerdict, choiceClass } from '../components/Choice.jsx'
import Icon from '../components/Icon.jsx'
import Kana from '../components/Kana.jsx'
import MondeLine, { lineText, segsWithName, withName } from '../components/monde/MondeLine.jsx'
import { useT } from '../i18n/index.js'
import { sfx } from '../lib/sfx.js'
import { daypart as daypartOf, season as seasonOf } from '../lib/universe.js'
import { getMonde, getMondeContent, postStep, putPosition } from '../monde/api.js'
import { keyStep } from '../monde/map.js'
import { go } from '../router.js'
import './Monde.css'

const SAVE_EVERY_MS = 2000

const reducedMotion = () => globalThis.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false
const forceCanvas = () => /[?&]canvas=1/.test(globalThis.location?.hash ?? '')

// Kon's line for this moment: the greeting of the hour the first time, then his other little lines in turn.
export function idleLine(npc, daypart, count) {
  const idle = npc?.idle ?? []
  const greeting = idle.find((i) => i.when?.daypart_in?.includes(daypart))
  const others = idle.filter((i) => !i.when?.daypart_in && !i.when?.season_in)
  if (count === 0 && greeting) return greeting.line
  if (!others.length) return greeting?.line ?? null
  return others[(count - (greeting ? 1 : 0) + others.length) % others.length].line
}

// The options of a choice in a fresh order each time it opens: the content lists the right one first.
export function shuffled(list, random = Math.random) {
  const out = [...list]
  for (let i = out.length - 1; i > 0; i -= 1) {
    const j = Math.floor(random() * (i + 1))
    ;[out[i], out[j]] = [out[j], out[i]]
  }
  return out
}

// The state of one option of a choice (lib/choice.js's look): right found, a wrong try, or shown after two misses.
export function optionState(id, { right, tried, revealed }) {
  if (right) return id === right ? 'ok' : 'rest'
  if (tried.includes(id)) return 'ko'
  if (revealed === id) return 'answer'
  return null
}

function Locked({ t }) {
  return (
    <main className="monde-gate">
      <a href="#/" className="monde-gate__back" aria-label={t('monde.back')}>
        <Icon name="chevron-left" size={22} />
      </a>
      <Art name="kon-a" className="monde-gate__kon" decorative />
      <h1 className="monde-gate__title">{t('monde.lockedTitle')}</h1>
      <p className="monde-gate__text">{t('monde.lockedText')}</p>
      <Button variant="primary" onClick={() => go('/session')}>
        {t('monde.lockedGo')}
      </Button>
    </main>
  )
}

function Off({ t }) {
  return (
    <main className="monde-gate">
      <a href="#/" className="monde-gate__back" aria-label={t('monde.back')}>
        <Icon name="chevron-left" size={22} />
      </a>
      <Art name="kon-again" className="monde-gate__kon" decorative />
      <p className="monde-gate__text">{t('monde.off')}</p>
      <a href="#/moi/experiences" className="btn btn--paper btn--md">
        <span>{t('monde.offLink')}</span>
      </a>
    </main>
  )
}

function GoTo({ t, targets, onPick, onClose }) {
  const first = useRef(null)
  useEffect(() => first.current?.focus(), [])
  return (
    <div className="monde-sheet monde-goto" role="dialog" aria-modal="true" aria-labelledby="monde-goto-title">
      <div className="monde-sheet__head">
        <h2 id="monde-goto-title" className="monde-sheet__title">
          {t('monde.goToTitle')}
        </h2>
        <button type="button" className="monde-sheet__close" aria-label={t('monde.close')} onClick={onClose}>
          <Icon name="close" size={20} />
        </button>
      </div>
      <ul className="monde-goto__list">
        {targets.map((target, i) => (
          <li key={target.key}>
            <button type="button" ref={i === 0 ? first : undefined} className="monde-goto__item" onClick={() => onPick(target)}>
              <span lang="ja" className="monde-goto__jp">
                {target.name_jp}
              </span>
              <span>{target.name_fr}</span>
            </button>
          </li>
        ))}
      </ul>
    </div>
  )
}

export default function Monde() {
  const t = useT()
  const [phase, setPhase] = useState('loading') // loading | off | locked | error | ready
  const [state, setState] = useState(null)
  const [content, setContent] = useState(null)
  const [dialog, setDialog] = useState(null)
  const [goToOpen, setGoToOpen] = useState(false)
  const [zoomLevel, setZoomLevel] = useState('proche')
  const [said, setSaid] = useState('')
  const [hint, setHint] = useState(false)
  const [showTr, setShowTr] = useState(false)
  const [engineReady, setEngineReady] = useState(false)
  const [opening, setOpening] = useState(true)
  const hostRef = useRef(null)
  const hintRef = useRef(null)
  const mainRef = useRef(null)
  const sheetRef = useRef(null)
  const engineRef = useRef(null)
  const talks = useRef(0)
  const saver = useRef({ last: 0, timer: null, pending: null })
  const [daypart] = useState(() => daypartOf())
  const [season] = useState(() => seasonOf())

  // The state (or the lock), then the zone.
  useEffect(() => {
    let ignore = false
    getMonde()
      .then((data) => {
        if (ignore) return null
        if (data.locked) {
          setPhase('locked')
          return null
        }
        setState(data)
        return getMondeContent().then((c) => {
          if (ignore) return
          setContent(c)
          setHint(data.quests?.prologue?.step === 'bonjour')
          setPhase('ready')
        })
      })
      .catch((error) => {
        if (ignore) return
        if (error instanceof ApiError && error.status === 403) setPhase('off')
        else if (error instanceof ApiError && error.status === 409) setPhase('locked')
        else setPhase('error')
      })
    return () => {
      ignore = true
    }
  }, [])

  const zone = content && state ? content.zones[state.zone] : null
  const playerName = state?.player?.name ?? ''

  const savePosition = useCallback(
    (p) => {
      const s = saver.current
      s.pending = p
      const send = () => {
        s.timer = null
        if (!s.pending) return
        const { x, y, facing } = s.pending
        s.pending = null
        s.last = Date.now()
        putPosition(state.zone, x, y, facing).catch(() => {}) // at worst one starts a few steps back next time
      }
      const wait = SAVE_EVERY_MS - (Date.now() - s.last)
      if (wait <= 0) send()
      else if (!s.timer) s.timer = setTimeout(send, wait)
    },
    [state?.zone],
  )

  // ---------------------------------------------------------------- conversations
  const openStep = useCallback(
    (questId, stepId) => {
      const quest = content.quests[questId]
      const step = quest?.steps.find((s) => s.id === stepId)
      if (!step) return
      if (step.type === 'talk') setDialog({ kind: 'talk', npc: step.npc, quest: questId, step, i: 0 })
      else setDialog({ kind: 'choose', npc: step.npc, quest: questId, step, options: shuffled(step.options), tried: [], right: null, revealed: null, reply: null, busy: false })
    },
    [content],
  )

  const talkTo = useCallback(
    (target) => {
      setHint(false)
      if (target.kind === 'npc') {
        const progress = target.quest ? state?.quests?.[target.quest] : null
        if (progress && !progress.done && progress.step) {
          openStep(target.quest, progress.step)
          return
        }
        const line = idleLine(content.npcs[target.npc], daypart, talks.current)
        talks.current += 1
        if (line) setDialog({ kind: 'idle', npc: target.npc, line })
        return
      }
      if (target.kind === 'prop') {
        setDialog({ kind: 'place', name_jp: target.name_jp, name_fr: target.name_fr, note: target.art === 'panneau' ? t('monde.villageSoon') : null })
        return
      }
      if (target.name_fr) setSaid(t('monde.arrived', { name: target.name_fr }))
    },
    [content, daypart, openStep, state, t],
  )

  const finishStep = (res, questId) => {
    setState((s) => ({ ...s, quests: { ...s.quests, [questId]: { ...s.quests[questId], step: res.next, done: res.done } } }))
    if (res.done) engineRef.current?.mark('kon', false)
  }

  const nextTalk = async () => {
    const d = dialog
    if (d.i < d.step.lines.length - 1) {
      setDialog({ ...d, i: d.i + 1 })
      return
    }
    try {
      const res = await postStep(d.quest, d.step.id)
      finishStep(res, d.quest)
      if (res.next) openStep(d.quest, res.next)
      else setDialog({ kind: 'end', npc: d.npc, text: t('monde.prologueEnd') })
    } catch {
      setDialog(null)
      setSaid(t('monde.error'))
    }
  }

  const choose = async (optionId) => {
    const d = dialog
    if (d.busy || d.right) return
    setDialog({ ...d, busy: true })
    try {
      const res = await postStep(d.quest, d.step.id, optionId)
      if (res.ok) {
        sfx('ok')
        engineRef.current?.react(d.npc, 'happy')
        finishStep(res, d.quest)
        setDialog({ ...d, busy: false, right: optionId, reply: res.reply, next: res.next, done: res.done })
      } else {
        sfx('ko')
        engineRef.current?.react(d.npc, 'again')
        setDialog({ ...d, busy: false, tried: [...d.tried, optionId], revealed: res.answer, reply: res.reply })
      }
    } catch {
      setDialog({ ...d, busy: false })
      setSaid(t('monde.error'))
    }
  }

  const afterChoice = () => {
    const d = dialog
    if (d.next) openStep(d.quest, d.next)
    else setDialog(d.done ? { kind: 'end', npc: d.npc, text: t('monde.prologueEnd') } : null)
  }

  // ---------------------------------------------------------------- the engine
  // The engine keeps the callbacks it was made with: they call the fresh ones through refs.
  const talkRef = useRef(talkTo)
  talkRef.current = talkTo
  const saveRef = useRef(savePosition)
  saveRef.current = savePosition
  useEffect(() => {
    if (phase !== 'ready' || !zone || !hostRef.current) return undefined
    let engine = null
    let cancelled = false
    const reduced = reducedMotion()
    import('../monde/engine.js')
      .then(({ createEngine }) =>
        createEngine(hostRef.current, {
          zone,
          art: content.art,
          season,
          daypart,
          reduced,
          forceCanvas: forceCanvas(),
          player: state.player,
          callbacks: {
            onArrive: (target) => talkRef.current(target),
            onMoveStart: () => setHint(false),
            onMoveEnd: (p) => saveRef.current(p),
          },
        }),
      )
      .then((made) => {
        if (cancelled) {
          made.destroy()
          return
        }
        engine = made
        engineRef.current = made
        setEngineReady(true)
        if (mainRef.current) mainRef.current.dataset.renderer = made.renderer
        const kon = content.npcs.kon
        const prologue = state.quests?.prologue
        if (prologue && !prologue.done) made.mark('kon', true)
        const greet = idleLine(kon, daypart, 0)
        if (greet) {
          const text = lineText(greet)
          window.setTimeout(() => {
            made.say('kon', text)
            setSaid(`${kon.name_fr} : ${text} (${greet.fr})`)
          }, reduced ? 0 : 900)
        }
      })
      .catch(() => !cancelled && setPhase('error'))
    return () => {
      cancelled = true
      engine?.destroy()
      engineRef.current = null
      clearTimeout(saver.current.timer)
    }
    // The engine is made once per visit.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [phase, zone])

  // While a sheet is open the canvas takes no taps and keeps the avatar above the sheet.
  // The first hint, too, keeps the avatar above it (at the foot of the path it would stand under the card).
  const sheetOpen = Boolean(dialog) || goToOpen
  const hintShown = hint && engineReady && !sheetOpen
  useEffect(() => {
    const engine = engineRef.current
    if (!engine) return undefined
    engine.setInput(!sheetOpen)
    if (!sheetOpen) {
      // The button that closed the sheet is gone: keyboard focus comes back to the world (Enter talks again).
      if (document.activeElement === document.body) hostRef.current?.focus({ preventScroll: true })
      engine.setInset(hintShown && hintRef.current ? hintRef.current.offsetHeight + 24 : 0)
      return undefined
    }
    const el = sheetRef.current
    if (!el || typeof ResizeObserver === 'undefined') return undefined
    const ro = new ResizeObserver(() => engine.setInset(el.offsetHeight))
    ro.observe(el)
    return () => ro.disconnect()
  }, [sheetOpen, engineReady, hintShown])

  // The noren opening, then the publication of the frame rate for the measures (data attributes only).
  useEffect(() => {
    if (!engineReady) return undefined
    const done = window.setTimeout(() => setOpening(false), reducedMotion() ? 0 : 950)
    const id = window.setInterval(() => {
      const s = engineRef.current?.stats()
      if (s && mainRef.current) {
        mainRef.current.dataset.fps = s.fps.toFixed(1)
        mainRef.current.dataset.p95 = s.p95Ms.toFixed(1)
        mainRef.current.dataset.frame = s.avgMs.toFixed(1)
        mainRef.current.dataset.work = s.workMs.toFixed(2)
        mainRef.current.dataset.economy = String(s.economy)
      }
    }, 1000)
    return () => {
      clearTimeout(done)
      clearInterval(id)
    }
  }, [engineReady])

  // Keyboard: arrows, WASD or ZQSD walk (held, they keep walking); Enter or Space talks to whoever is next to you.
  useEffect(() => {
    if (!engineReady) return undefined
    const held = new Set()
    const inField = (el) => el && (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA' || el.tagName === 'SELECT')
    const onKey = (e) => {
      const engine = engineRef.current
      if (!engine) return
      if (e.key === 'Escape' && (dialog || goToOpen)) {
        setDialog(null)
        setGoToOpen(false)
        return
      }
      if (sheetOpen || inField(document.activeElement) || e.altKey || e.ctrlKey || e.metaKey) return
      const dir = keyStep(e.key)
      if (dir) {
        e.preventDefault()
        if (!e.repeat) {
          held.add(e.key)
          engine.hold(dir)
        }
        return
      }
      const onPage = document.activeElement === document.body || document.activeElement === hostRef.current
      if ((e.key === 'Enter' || e.key === ' ') && onPage) {
        e.preventDefault()
        engine.interactNearby()
      }
    }
    const onUp = (e) => {
      if (!held.has(e.key)) return
      held.delete(e.key)
      if (held.size === 0) engineRef.current?.hold(null)
    }
    window.addEventListener('keydown', onKey)
    window.addEventListener('keyup', onUp)
    return () => {
      window.removeEventListener('keydown', onKey)
      window.removeEventListener('keyup', onUp)
    }
  }, [engineReady, sheetOpen, dialog, goToOpen])

  // ---------------------------------------------------------------- render
  if (phase === 'off') return <Off t={t} />
  if (phase === 'locked') return <Locked t={t} />
  if (phase === 'error')
    return (
      <main className="monde-gate">
        <Art name="kon-again" className="monde-gate__kon" decorative />
        <p className="monde-gate__text">{t('monde.error')}</p>
        <a href="#/" className="btn btn--paper btn--md">
          <span>{t('monde.back')}</span>
        </a>
      </main>
    )

  const targets = zone
    ? [
        ...zone.npcs.map((n) => ({ key: `npc-${n.npc}`, kind: 'npc', npc: n.npc, x: n.x, y: n.y, quest: n.quest, name_jp: content.npcs[n.npc]?.name_jp, name_fr: content.npcs[n.npc]?.name_fr })),
        ...zone.props.filter((p) => p.name_jp).map((p) => ({ key: `prop-${p.id}`, kind: 'prop', ...p })),
        ...zone.places.map((p) => ({ key: `place-${p.id}`, kind: 'place', ...p })),
      ]
    : []

  const npcName = (id) => content?.npcs[id]?.name_jp
  return (
    <main ref={mainRef} className={`monde monde--${daypart} monde--${season}`} aria-busy={!engineReady}>
      <div ref={hostRef} className="monde__canvas" tabIndex={-1} role="img" aria-label={t('monde.canvas')} />
      {!engineReady && (
        <div className="monde__loading" role="status">
          <span className="monde__loading-lantern" aria-hidden="true" />
          {t('monde.loading')}
        </div>
      )}
      {opening && engineReady && (
        <div className="monde__noren" aria-hidden="true">
          <span className="monde__noren-left" />
          <span className="monde__noren-right" />
        </div>
      )}

      <header className="monde__bar">
        <a href="#/" className="monde__btn" aria-label={t('monde.back')}>
          <Icon name="chevron-left" size={22} />
        </a>
        <h1 className="monde__title">
          <span lang="ja">{zone?.name_jp ?? 'じんじゃ'}</span>
          <span className="monde__title-fr">{zone?.name_fr ?? t('monde.title')}</span>
        </h1>
        <button
          type="button"
          className="monde__btn"
          aria-label={t(zoomLevel === 'proche' ? 'monde.zoomOut' : 'monde.zoomIn')}
          onClick={() => {
            const next = zoomLevel === 'proche' ? 'large' : 'proche'
            setZoomLevel(next)
            engineRef.current?.setZoom(next)
          }}
          disabled={!engineReady}
        >
          <span aria-hidden="true" className="monde__zoom">
            {zoomLevel === 'proche' ? '－' : '＋'}
          </span>
        </button>
        <button type="button" className="monde__btn monde__btn--text" onClick={() => setGoToOpen(true)} disabled={!engineReady}>
          {t('monde.goTo')}
        </button>
      </header>

      {hintShown && (
        <p ref={hintRef} className="monde__hint">
          {t('monde.hint')}
          <span className="monde__hint-keys">{t('monde.hintKeys')}</span>
        </p>
      )}

      <p className="visually-hidden" role="status" aria-live="polite">
        {said}
      </p>

      {goToOpen && (
        <div ref={sheetRef}>
          <GoTo
            t={t}
            targets={targets}
            onClose={() => setGoToOpen(false)}
            onPick={(target) => {
              setGoToOpen(false)
              engineRef.current?.setInput(true)
              engineRef.current?.goTo(target)
            }}
          />
        </div>
      )}

      {dialog && (
        <section ref={sheetRef} className="monde-sheet" aria-labelledby="monde-speaker">
          <div className="monde-sheet__head">
            <h2 id="monde-speaker" className="monde-sheet__title">
              {dialog.kind === 'place' ? (
                <span lang="ja">{dialog.name_jp}</span>
              ) : (
                <>
                  <span lang="ja">{npcName(dialog.npc)}</span>
                  <span className="monde-sheet__who">{content.npcs[dialog.npc]?.name_fr}</span>
                </>
              )}
            </h2>
            {dialog.kind !== 'place' && dialog.kind !== 'end' && (
              <button type="button" className="monde-sheet__tr" aria-pressed={showTr} onClick={() => setShowTr((v) => !v)}>
                <Icon name="translate" size={16} />
                <span>{t(showTr ? 'monde.translateHide' : 'monde.translate')}</span>
              </button>
            )}
            <button type="button" className="monde-sheet__close" aria-label={t('monde.close')} onClick={() => setDialog(null)}>
              <Icon name="close" size={20} />
            </button>
          </div>

          {dialog.kind === 'talk' && (
            <>
              <MondeLine key={`${dialog.step.id}-${dialog.i}`} id={`l-${dialog.step.id}-${dialog.i}`} line={dialog.step.lines[dialog.i]} name={playerName} showTr={showTr} />
              <div className="monde-sheet__actions">
                <Button variant="primary" onClick={nextTalk} autoFocus>
                  {t('monde.next')}
                </Button>
              </div>
            </>
          )}

          {dialog.kind === 'idle' && (
            <>
              <MondeLine id="l-idle" line={dialog.line} name={playerName} showTr={showTr} />
              <div className="monde-sheet__actions">
                <Button variant="paper" onClick={() => setDialog(null)} autoFocus>
                  {t('monde.done')}
                </Button>
              </div>
            </>
          )}

          {dialog.kind === 'choose' && (
            <>
              {dialog.step.prompt.map((line, i) => (
                <MondeLine key={i} id={`p-${dialog.step.id}-${i}`} line={line} name={playerName} showTr={showTr} />
              ))}
              {/* Kon's answer to what you said, right under his question. */}
              {dialog.reply && (
                <div className="monde-reply">
                  {dialog.reply.map((line, i) => (
                    <MondeLine key={`${dialog.tried.length}-${i}`} id={`r-${i}`} line={line} name={playerName} showTr={showTr} />
                  ))}
                </div>
              )}
              <p className="monde-sheet__ask" id="monde-ask">
                {t('monde.choose')}
              </p>
              <ul className="monde-choices" aria-labelledby="monde-ask">
                {dialog.options.map((o, i) => {
                  const st = optionState(o.id, dialog)
                  return (
                    <li key={o.id}>
                      <button
                        type="button"
                        className={`${choiceClass(st)} monde-choice`}
                        onClick={() => choose(o.id)}
                        autoFocus={i === 0}
                        disabled={dialog.busy || Boolean(dialog.right) || dialog.tried.includes(o.id)}
                      >
                        <Kana segments={segsWithName(o.seg, playerName)} className="monde-choice__jp" />
                        {showTr && <span className="monde-choice__tr">{withName(o.fr, playerName)}</span>}
                        <ChoiceMark state={st} />
                      </button>
                    </li>
                  )
                })}
              </ul>
              {/* "Juste", or the right answer once shown after two misses; after one miss, only Kon's tilt. */}
              {dialog.right || dialog.revealed ? (
                <ChoiceVerdict right={Boolean(dialog.right)} answer={lineText(dialog.step.options.find((o) => o.id === dialog.revealed), playerName)} />
              ) : (
                <p className="monde-sheet__again" role="status">
                  {dialog.tried.length > 0 ? t('monde.again') : ''}
                </p>
              )}
              {dialog.right && (
                <div className="monde-sheet__actions">
                  <Button variant="primary" onClick={afterChoice} autoFocus>
                    {t('monde.next')}
                  </Button>
                </div>
              )}
            </>
          )}

          {dialog.kind === 'end' && (
            <>
              <p className="monde-sheet__note">{dialog.text}</p>
              <div className="monde-sheet__actions">
                <Button variant="paper" onClick={() => setDialog(null)} autoFocus>
                  {t('monde.done')}
                </Button>
              </div>
            </>
          )}

          {dialog.kind === 'place' && (
            <>
              <p className="monde-sheet__note">{dialog.name_fr}</p>
              {dialog.note && <p className="monde-sheet__note monde-sheet__note--soft">{dialog.note}</p>}
              <div className="monde-sheet__actions">
                <Button variant="paper" onClick={() => setDialog(null)} autoFocus>
                  {t('monde.done')}
                </Button>
              </div>
            </>
          )}
        </section>
      )}
    </main>
  )
}
