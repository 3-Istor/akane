// Le monde (#/monde, Labo flag `monde`): the shrine and the village in paper cut-outs, open once the day's session
// is done. The canvas (monde/engine.js, PixiJS in its own chunk) draws and walks; everything one reads or answers is
// here, in the DOM over it: the inhabitants' lines with furigana and glosses, the steps of their quests (choose,
// read a sign, pick from a stall, give from the bag, listen to Suzu, build a sentence, go somewhere), all judged by
// the server, the bag, "Aller à…", the lock and the switch; in your house (PR 3) the decoration editor and the card
// of each object, loaded only there (components/monde/House.jsx); and the neighbours (PR 4): the other travellers
// polled every 4 s while the world is on screen (monde/presence.js), their card, the six emotes, "Voyager
// discrètement", the house open to visits and the read-only visit of a neighbour's house.
// Design: docs/superpowers/specs/2026-12-05-monde.md.
import { Suspense, lazy, useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { ApiError, getMap } from '../api.js'
import Art from '../components/Art.jsx'
import Button from '../components/Button.jsx'
import { ChoiceMark, ChoiceVerdict, choiceClass } from '../components/Choice.jsx'
import Icon from '../components/Icon.jsx'
import Kana from '../components/Kana.jsx'
import MondeLine, { lineText, segsWithName, withName } from '../components/monde/MondeLine.jsx'
import { Bag, BuildBody, EndBody, GiveBody, Lines, ListenBody, PickBody, ReadBody } from '../components/monde/Steps.jsx'
import { useMondeT as useT } from '../monde/strings.js'
import { sfx } from '../lib/sfx.js'
import { daypart as daypartOf, season as seasonOf } from '../lib/universe.js'
import { debugItem, getHouseVisit, getMonde, getMondeContent, getPresence, loadVoiceIndex, patchWorldSettings, postEmote, postSecret, postStep, postWords, putHouse, putPosition } from '../monde/api.js'
import { HEARTBEAT_MS, createPoller, freshEmotes, travellerName } from '../monde/presence.js'
import { keyStep } from '../monde/map.js'
import { arrived, goTarget, idleLine, marks, opensAtOnce, presentNpcs, soonFor, stepForTarget } from '../monde/quest.js'
import { dailyOpen, emoteSecretsNear, garlands, placeSecretsNear, secretsOf, zoneNow } from '../monde/village.js'
import { go } from '../router.js'
import './Monde.css'

export { idleLine }

const SAVE_EVERY_MS = 2000
// The house's inhabitants whose tile no piece may take: one who lives there, and one who came for a quest until it
// is done (the server's monde.house_npcs: Gen-san's tile is free after chapter 3).
export function houseNpcs(npcs, quests = {}) {
  return (npcs ?? []).filter((n) => !n.during || quests[n.during]?.status !== 'done')
}

// The neighbours' sheets come with their own chunk, the first time one opens them.
const NeighboursSheet = lazy(() => import('../components/monde/Neighbours.jsx').then((m) => ({ default: m.NeighboursSheet })))
const TravellerSheet = lazy(() => import('../components/monde/Neighbours.jsx').then((m) => ({ default: m.TravellerSheet })))
const HouseEditor = lazy(() => import('../components/monde/House.jsx'))
const PieceSheet = lazy(() => import('../components/monde/House.jsx').then((m) => ({ default: m.PieceSheet })))


const reducedMotion = () => globalThis.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false
const hashParam = (name) => new RegExp(`[?&]${name}=([^&]*)`).exec(globalThis.location?.hash ?? '')?.[1] ?? null
const forceCanvas = () => hashParam('canvas') === '1'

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

// A judged step as the sheet keeps it: the tries, the right answer once found, the reply of the last answer.
const judged = (kind, quest, step, extra = {}) => ({ kind, npc: step.npc, quest, step, tried: 0, wrong: [], right: null, revealed: null, reply: null, busy: false, ...extra })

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

function GoTo({ t, targets, onPick, onClose, credits, ambience }) {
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
              {target.mark && <span className="monde-goto__mark" aria-label={t('monde.waiting')}>!</span>}
            </button>
          </li>
        ))}
      </ul>
      {ambience && (
        <button type="button" className="monde-goto__ambience" aria-pressed={ambience.on} onClick={ambience.onToggle}>
          <WindGlyph off={!ambience.on} />
          <span>{t(ambience.on ? 'monde.ambienceOff' : 'monde.ambienceOn')}</span>
        </button>
      )}
      {credits?.length > 0 && <p className="monde-goto__credits">{t('monde.credits', { voices: credits.join(', VOICEVOX:') })}</p>}
    </div>
  )
}

// Two paper figures side by side, for the neighbours' button.
function VoisinsGlyph() {
  return (
    <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true">
      <circle cx="8.5" cy="8" r="3.2" fill="#f3c9a8" stroke="currentColor" strokeWidth="1.7" />
      <path d="M3.5 19c0-3.6 2.2-6 5-6s5 2.4 5 6z" fill="#c63a22" stroke="currentColor" strokeWidth="1.7" strokeLinejoin="round" />
      <circle cx="16" cy="9.5" r="2.8" fill="#f3c9a8" stroke="currentColor" strokeWidth="1.7" />
      <path d="M11.8 19.5c.3-3.2 2-5.2 4.2-5.2 2.5 0 4.4 2.2 4.4 5.2z" fill="#3d5a8a" stroke="currentColor" strokeWidth="1.7" strokeLinejoin="round" />
    </svg>
  )
}

// Three lines of wind, for the ambience's switch (crossed out when it is off).
function WindGlyph({ off }) {
  return (
    <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true">
      <path d="M3 9h11a3 3 0 1 0-3-3M3 14h15a3 3 0 1 1-3 3M3 19h7" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
      {off && <path d="M4 4l16 16" stroke="#c63a22" strokeWidth="2" strokeLinecap="round" />}
    </svg>
  )
}

// A little cloth bag, for the header's button (drawn here: Icon.jsx lives in the main chunk).
function BagGlyph() {
  return (
    <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true">
      <path d="M5 10c0-3 3-4 7-4s7 1 7 4l-1 9c0 1-1 2-2 2H8c-1 0-2-1-2-2z" fill="#6f9a4a" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round" />
      <path d="M9 6c0-2 1-3 3-3s3 1 3 3" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
      <circle cx="10" cy="13" r="1.2" fill="#d9e8c4" />
      <circle cx="14.5" cy="15.5" r="1.2" fill="#d9e8c4" />
    </svg>
  )
}

export default function Monde() {
  const t = useT()
  const [phase, setPhase] = useState('loading') // loading | off | locked | error | ready
  const [state, setState] = useState(null)
  const [content, setContent] = useState(null)
  const [dialog, setDialog] = useState(null)
  const [goToOpen, setGoToOpen] = useState(false)
  const [bagOpen, setBagOpen] = useState(false)
  const [zoomLevel, setZoomLevel] = useState('proche')
  const [said, setSaid] = useState('')
  const [hint, setHint] = useState(false)
  const [showTr, setShowTr] = useState(false)
  const [engineReady, setEngineReady] = useState(false)
  const [opening, setOpening] = useState(true)
  const [voices, setVoices] = useState(null)
  const [busyWords, setBusyWords] = useState(false)
  const [editor, setEditor] = useState(null) // the house's editor: {} or {quest, step} for a `place` step
  const [pieceOpen, setPieceOpen] = useState(null) // an object of the house one touched
  const [giftNote, setGiftNote] = useState(null)
  const [lazyReady, setLazyReady] = useState(0) // the house's sheets mounted (their chunk came)
  const [visit, setVisit] = useState(null) // a neighbour's house, read only: {owner, room, pieces}
  const [travellers, setTravellers] = useState([]) // the others here now (GET /api/monde/presence)
  const [neighboursOpen, setNeighboursOpen] = useState(false)
  const [travellerOpen, setTravellerOpen] = useState(null) // the id of a traveller one touched
  const [busyN, setBusyN] = useState('') // emote | hidden | house_public | visit
  const [ambienceOn, setAmbienceOn] = useState(false) // PR 5: the village's sounds (monde/ambience.js)
  const ambienceRef = useRef(null)
  const tried = useRef(new Map()) // secret id -> when it was last asked for (places: once in a while)
  const visitRef = useRef(null)
  visitRef.current = visit
  const pollerRef = useRef(null)
  const tRef = useRef(t)
  tRef.current = t
  const editRef = useRef(null)
  const stateRef = useRef(null)
  const hostRef = useRef(null)
  const hintRef = useRef(null)
  const mainRef = useRef(null)
  const sheetRef = useRef(null)
  const engineRef = useRef(null)
  const talks = useRef({})
  const saver = useRef({ last: 0, timer: null, pending: null })
  const posting = useRef(false)
  const [daypart] = useState(() => daypartOf())
  const [season] = useState(() => seasonOf())

  // The state (or the lock), then the content; the voices' index on the side (absent: no ▶ anywhere).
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
        if (data.gifts?.length) setGiftNote(data.gifts)
        return getMondeContent().then((c) => {
          if (ignore) return
          setContent(c)
          setHint(data.quests?.prologue?.step === 'bonjour')
          setPhase('ready')
          const give = hashParam('give')
          if (give && data.debug) debugItem(give).then((r) => setState((s) => ({ ...s, inventory: r.inventory }))).catch(() => {})
        })
      })
      .catch((error) => {
        if (ignore) return
        if (error instanceof ApiError && error.status === 403) setPhase('off')
        else if (error instanceof ApiError && error.status === 409) setPhase('locked')
        else setPhase('error')
      })
    loadVoiceIndex().then((index) => !ignore && setVoices(index))
    return () => {
      ignore = true
    }
  }, [])

  const zoneId = state?.zone
  stateRef.current = state
  // The zone as the engine draws it: who stands there is read when one enters it (a quest ending does not make an
  // inhabitant vanish under one's eyes; the next visit shows the change).
  // Visiting a neighbour: their house (the zone `maison`) with nobody in it but you, drawn with their pieces.
  const zone = useMemo(() => {
    if (visit && content?.zones?.[visit.room]) return { ...content.zones[visit.room], npcs: [], visit: visit.owner.id }
    const raw = content && zoneId ? content.zones[zoneId] : null
    if (!raw) return null
    // PR 5: the inhabitants at their hours, the props of the season and the weather, and the mist over the places
    // the retained words have not opened yet (monde/village.js; the server decides, this only draws it).
    const s = stateRef.current
    const sky = { now: new Date(), weather: s?.weather, fullMoon: s?.full_moon }
    return zoneNow({ ...raw, npcs: presentNpcs(raw.npcs, s?.quests) }, raw.room ? {} : (s?.areas?.[raw.id] ?? {}), sky)
  }, [content, zoneId, visit])
  // The house as the editor checks it: the server's rule for inhabitants' tiles (houseNpcs).
  const houseZone = zone?.room && !visit && content ? { ...zone, npcs: houseNpcs(content.zones[zone.id]?.npcs, state?.quests) } : zone
  const playerName = state?.player?.name ?? ''
  const items = content?.items ?? {}
  const go_ = state && content ? goTarget(state, content) : null

  const refresh = useCallback(() => {
    getMonde()
      .then((data) => !data.locked && setState((s) => ({ ...data, zone: s.zone, player: { ...data.player, x: s.player.x, y: s.player.y } })))
      .catch(() => {})
  }, [])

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
        putPosition(zoneId, x, y, facing).catch(() => {}) // at worst one starts a few steps back next time
      }
      const wait = SAVE_EVERY_MS - (Date.now() - s.last)
      if (wait <= 0) send()
      else if (!s.timer) s.timer = setTimeout(send, wait)
    },
    [zoneId],
  )

  // ---------------------------------------------------------------- steps
  const openStep = useCallback(
    (questId, stepId) => {
      const quest = content.quests[questId]
      const step = quest?.steps.find((s) => s.id === stepId)
      if (!step || step.type === 'go') return
      if (step.type === 'talk') setDialog({ kind: 'talk', npc: step.npc, quest, step, i: 0 })
      else if (step.type === 'choose') setDialog(judged('choose', quest, step, { options: shuffled(step.options) }))
      else if (step.type === 'read') setDialog(judged('read', quest, step))
      else if (step.type === 'pick') setDialog(judged('pick', quest, step, { chosen: [] }))
      else if (step.type === 'give') setDialog(judged('give', quest, step, { counts: {} }))
      else if (step.type === 'listen') setDialog(judged('listen', quest, step))
      else if (step.type === 'build') setDialog(judged('build', quest, step, { chosen: [] }))
      else if (step.type === 'place') {
        setDialog(null)
        setEditor({ quest, step })
      }
    },
    [content],
  )

  // The server's answer to a step: the quest's progress, the bag and the flags as they are now.
  const apply = (questId, res) => {
    setState((s) => ({
      ...s,
      quests: { ...s.quests, [questId]: { ...s.quests[questId], step: res.next, done: res.done, status: res.done ? 'done' : 'active' } },
      inventory: res.inventory ?? s.inventory,
      flags: res.flags ?? s.flags,
      house: res.house ?? s.house,
    }))
    if (res.done) refresh() // the next quests may open now
  }

  // After a right step: the quest's end, the next step at once when its speaker is right here, or nothing (walk).
  const continueQuest = (d, res) => {
    const quest = d.quest
    if (res.done) {
      sfx('done')
      setDialog({ kind: 'end', npc: d.npc ?? quest.giver, quest, rewards: res.rewards, offer: res.offer, added: 0, busy: false })
      return
    }
    const next = quest.steps.find((s) => s.id === res.next)
    const tile = engineRef.current?.tile() ?? [state.player.x, state.player.y]
    if (next && opensAtOnce(next, d.step, zone, tile)) openStep(quest.id, next.id)
    else setDialog(null)
  }

  const fail = () => {
    setDialog((d) => (d ? { ...d, busy: false } : d))
    setSaid(t('monde.error'))
  }

  const nextTalk = async () => {
    const d = dialog
    const lines = d.step.lines ?? d.step.after ?? []
    if (d.i < lines.length - 1) {
      setDialog({ ...d, i: d.i + 1 })
      return
    }
    if (d.kind === 'after') {
      continueQuest(d, d.res)
      return
    }
    try {
      const res = await postStep(d.quest.id, d.step.id)
      apply(d.quest.id, res)
      continueQuest(d, res)
    } catch {
      fail()
    }
  }

  const SOUND = { pick: 'ok', give: 'ok' }
  const answer = async (value) => {
    const d = dialog
    if (!d || d.busy || d.right) return
    setDialog({ ...d, busy: true })
    try {
      const res = await postStep(d.quest.id, d.step.id, value)
      if (res.ok) {
        sfx(SOUND[d.kind] ?? 'ok')
        if (d.npc) engineRef.current?.react(d.npc, 'happy')
        apply(d.quest.id, res)
        setDialog({ ...d, busy: false, right: typeof value === 'object' ? 'ok' : value, reply: res.reply, revealed: null, res })
      } else {
        sfx('ko')
        if (d.npc) engineRef.current?.react(d.npc, 'again')
        setDialog({ ...d, busy: false, tried: d.tried + 1, wrong: typeof value === 'string' ? [...d.wrong, value] : d.wrong, reply: res.reply, revealed: res.answer })
      }
    } catch {
      fail()
    }
  }

  const afterRight = () => continueQuest(dialog, dialog.res)

  // A secret (PR 5): asked to the server where one stands; found, its card; not there, null (nothing said).
  const askSecret = useCallback(
    async (list) => {
      const engine = engineRef.current
      if (!engine || !list.length) return null
      const [x, y] = engine.tile()
      for (const s of list) {
        tried.current.set(s.id, Date.now())
        try {
          const res = await postSecret(s.id, { zone: zoneId, x, y })
          if (res.found) {
            sfx(res.first ? 'seal' : 'ok')
            if (res.first) setState((st) => ({ ...st, secrets: [{ ...res.secret }, ...(st.secrets ?? []).filter((f) => f.id !== res.secret.id)] }))
            setDialog({ kind: 'secret', npc: res.secret.line?.who, secret: res.secret, first: res.first })
            return res.secret
          }
        } catch {
          // a secret never gets in the way: the usual line follows
        }
      }
      return null
    },
    [zoneId],
  )

  // The step (or the idle line) a touched inhabitant or prop opens.
  const talkTo = useCallback(
    (target) => {
      setHint(false)
      if (target.kind === 'traveller') return // walked over to a neighbour: a sign is in "Les voisins"
      if (target.kind === 'fog') {
        setDialog({ kind: 'fog', area: target.area })
        return
      }
      if (target.kind === 'npc' || target.kind === 'prop') {
        const found = stepForTarget(state, content, target)
        if (found) {
          openStep(found.quest.id, found.step.id)
          return
        }
        // A secret hidden there (the tanuki teapot winks at the third touch): asked first, the usual line when it is
        // not there now. One already found comes back less often (every third time it would), so the inhabitant's
        // own lines still come.
        const known = new Set((state?.secrets ?? []).map((f) => f.id))
        const hidden = target.secretsAsked ? [] : secretsOf(content, zoneId, target).filter((s) => {
          const key = `tap:${s.id}`
          talks.current[key] = (talks.current[key] ?? 0) + 1
          return talks.current[key] % (s.taps * (known.has(s.id) ? 3 : 1)) === 0
        })
        if (hidden.length) {
          askSecret(hidden).then((found) => !found && talkRef.current({ ...target, secretsAsked: true }))
          return
        }
      }
      if (target.kind === 'npc') {
        const soon = soonFor(state, content, target.npc)
        const count = talks.current[target.npc] ?? 0
        const line = idleLine(content.npcs[target.npc], daypart, count)
        talks.current[target.npc] = count + 1
        if (line) setDialog({ kind: 'idle', npc: target.npc, line, soon: soon && count > 0 ? content.vocab?.[soon.word]?.jp ?? null : null })
        return
      }
      if (target.kind === 'prop' && target.door) {
        engineRef.current?.goTo({ kind: 'tile', x: target.door[0], y: target.door[1] }) // in through its door
        return
      }
      if (target.kind === 'prop') {
        setDialog({ kind: 'place', name_jp: target.name_jp, name_fr: target.name_fr })
        return
      }
      if (target.name_fr) setSaid(t('monde.arrived', { name: target.name_fr }))
    },
    [content, daypart, openStep, state, t, zoneId, askSecret],
  )

  // A `go` step: posted on arrival (in its zone, near its place), then what is said there.
  const checkGo = useCallback(
    async (zoneNow, tile, facing = 's') => {
      const target = goTarget(state, content)
      if (visitRef.current || !target || posting.current || !arrived(target, zoneNow, tile)) return false
      posting.current = true
      try {
        // The server judges where one last stood: the arrival is saved first (once more after a second if a move
        // was saved just before, the one-a-second rule).
        clearTimeout(saver.current.timer)
        saver.current.pending = null
        saver.current.last = Date.now()
        await putPosition(zoneNow, tile[0], tile[1], facing).catch((error) =>
          error instanceof ApiError && error.status === 429 ? new Promise((done) => setTimeout(done, 1100)).then(() => putPosition(zoneNow, tile[0], tile[1], facing)) : null,
        )
        // Where one stands goes with the step too: the server takes it when reachable, whatever was saved before.
        const res = await postStep(target.quest.id, target.step.id, { zone: zoneNow, x: tile[0], y: tile[1] })
        if (!res.ok) return
        sfx('ok')
        apply(target.quest.id, res)
        if (res.reply?.length) setDialog({ kind: 'after', npc: res.reply[0].who, quest: target.quest, step: { ...target.step, after: res.reply }, i: 0, res })
        else continueQuest({ quest: target.quest, step: target.step }, res)
      } catch {
        setSaid(t('monde.error'))
      } finally {
        posting.current = false
      }
      return true
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [state, content, zone],
  )

  // Taking an exit: the position in the next zone is saved at once, then the zone changes (a new engine).
  const takeExit = useCallback(
    async (exit) => {
      clearTimeout(saver.current.timer)
      saver.current.pending = null
      setDialog(null)
      try {
        await putPosition(exit.to.zone, exit.to.x, exit.to.y, exit.to.facing ?? 's')
      } catch {
        setSaid(t('monde.error'))
        return
      }
      sfx('flip')
      setEngineReady(false)
      setOpening(true)
      setState((s) => ({ ...s, zone: exit.to.zone, player: { ...s.player, x: exit.to.x, y: exit.to.y, facing: exit.to.facing ?? 's' } }))
    },
    [t],
  )

  const addWords = async (slugs) => {
    setBusyWords(true)
    setDialog((d) => (d?.kind === 'end' ? { ...d, busy: true } : d))
    try {
      const res = await postWords(slugs)
      setState((s) => ({ ...s, words: res.words }))
      setDialog((d) => (d?.kind === 'end' ? { ...d, busy: false, added: res.added || slugs.length } : d))
      sfx('seal')
    } catch {
      fail()
    } finally {
      setBusyWords(false)
    }
  }

  // Arriving somewhere: the ambience hears the river or not, and a secret of the place may be there (asked once in
  // ten minutes at most, so a walk along the river is not a stream of requests).
  const onPlace = (tile) => {
    if (!zone || zone.room) return
    ambienceRef.current?.near(zone, tile)
    const near = placeSecretsNear(content, zone, tile).filter((s) => Date.now() - (tried.current.get(s.id) ?? 0) > 600_000)
    if (near.length && !posting.current) askSecret(near)
  }
  const placeRef = useRef(onPlace)
  placeRef.current = onPlace

  // ---------------------------------------------------------------- the engine
  // The engine keeps the callbacks it was made with: they call the fresh ones through refs.
  const talkRef = useRef(talkTo)
  talkRef.current = talkTo
  const saveRef = useRef(savePosition)
  saveRef.current = savePosition
  const goRef = useRef(checkGo)
  goRef.current = checkGo
  const exitRef = useRef(takeExit)
  exitRef.current = takeExit
  useEffect(() => {
    if (phase !== 'ready' || !zone || !hostRef.current) return undefined
    let engine = null
    let cancelled = false
    const reduced = reducedMotion()
    const here = zone.id
    import('../monde/engine.js')
      .then(({ createEngine }) =>
        createEngine(hostRef.current, {
          zone,
          art: content.art,
          season,
          daypart,
          reduced,
          forceCanvas: forceCanvas(),
          kon: stateRef.current?.kon,
          weather: stateRef.current?.weather,
          // In a neighbour's house one comes in by the genkan.
          player: visitRef.current ? { ...state.player, x: zone.spawn.x, y: zone.spawn.y, facing: zone.spawn.facing ?? 'n' } : state.player,
          callbacks: {
            onArrive: (target) => talkRef.current(target),
            onMoveStart: () => setHint(false),
            onFog: (area) => {
              sfx('tap')
              setDialog({ kind: 'fog', area })
            },
            onMoveEnd: (p) => {
              if (visitRef.current) return // a visit is not where one stands: nothing saved
              placeRef.current([p.x, p.y])
              // A `go` step reached saves the position itself (the server judges it from there).
              Promise.resolve(goRef.current(here, [p.x, p.y], p.facing)).then((handled) => !handled && saveRef.current(p))
            },
            onExit: (exit) => (visitRef.current ? leaveRef.current() : exitRef.current(exit)),
            onTraveller: (id) => {
              sfx('tap')
              setTravellerOpen(id)
            },
            onPiece: (piece) => {
              sfx('tap')
              setPieceOpen(piece)
            },
            onEditDown: (ev) => editRef.current?.down(ev),
            onEditMove: (ev) => editRef.current?.move(ev),
            onEditUp: (ev) => editRef.current?.up(ev),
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
        if (made.isRoom) made.setPieces(visitRef.current ? visitRef.current.pieces : (stateRef.current?.house?.pieces ?? []), content.items)
        setEngineReady(true)
        if (mainRef.current) mainRef.current.dataset.renderer = made.renderer
        const kon = content.npcs.kon
        const greet = zone.npcs.some((n) => n.npc === 'kon') ? idleLine(kon, daypart, 0) : null
        if (greet && !talks.current.greeted) {
          talks.current.greeted = true
          const text = lineText(greet)
          window.setTimeout(() => {
            made.say('kon', text)
            setSaid(`${kon.name_fr} : ${text} (${greet.fr})`)
          }, reduced ? 0 : 900)
        }
        if (!visitRef.current) goRef.current(here, made.tile()) // a `go` step whose place is where one arrives
        // The garlands of the districts, lit by the retained words of each (GET /api/map, kept a while by api.js).
        if (!zone.room && zone.props.some((p) => p.district)) {
          getMap()
            .then((map) => !cancelled && made.setGarlands(garlands(zone, map, (p) => content.art[p.art]?.lights?.length ?? 0)))
            .catch(() => {})
        }
      })
      .catch(() => !cancelled && setPhase('error'))
    return () => {
      cancelled = true
      engine?.destroy()
      engineRef.current = null
      clearTimeout(saver.current.timer)
    }
    // The engine is made once per zone.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [phase, zone])

  // The "!" over whoever has something to ask, and the ring where a `go` step leads (or the way out toward it).
  useEffect(() => {
    const engine = engineRef.current
    if (!engine || !zone || !state || !content) return
    if (visit) {
      engine.beacon(null)
      return
    }
    const m = marks(state, content, zone)
    for (const n of zone.npcs) engine.mark(n.npc, m.npcs.has(n.npc))
    for (const p of zone.props) if (p.name_jp) engine.markProp(p.id, m.props.has(p.id))
    const target = goTarget(state, content)
    if (!target) engine.beacon(null)
    else if (target.zone === zone.id) engine.beacon(target.at ?? null)
    else engine.beacon(zone.exits.find((e) => e.to.zone === target.zone) ?? null)
  }, [state, content, zone, engineReady, visit])

  // The house's objects as saved (the editor draws its own layout while it is open).
  useEffect(() => {
    const engine = engineRef.current
    if (engine?.isRoom && !editor && !visit) engine.setPieces(state?.house?.pieces ?? [], content?.items)
  }, [state?.house, content, editor, engineReady, visit])

  // ---------------------------------------------------------------- the neighbours (PR 4)
  // While the world is on screen in an outdoor zone: the others polled every 4 s (never while the page is hidden,
  // never in a house), drawn by the engine; their emotes and comings and goings said for a screen reader; and a "je
  // suis là" every 30 s while one stands still, so the others keep seeing you.
  useEffect(() => {
    if (!engineReady || !zone || zone.room || visit) {
      setTravellers([])
      return undefined
    }
    const shown = new Set()
    let before = null
    const name = (tr) => travellerName(tr, tRef.current('monde.traveller'))
    const poller = createPoller({
      load: () => getPresence(zone.id),
      onData: (data) => {
        const list = data?.travellers ?? []
        const engine = engineRef.current
        engine?.setTravellers(list, tRef.current('monde.traveller'))
        const news = []
        if (before) {
          const now = new Set(list.map((tr) => tr.id))
          for (const tr of list) if (!before.has(tr.id)) news.push(tRef.current('monde.arrivedNeighbour', { name: name(tr) }))
          for (const [id, tr] of before) if (!now.has(id)) news.push(tRef.current('monde.leftNeighbour', { name: name(tr) }))
        }
        for (const e of freshEmotes(list, shown)) {
          engine?.emote(e.id, e.emote)
          const tr = list.find((x) => x.id === e.id)
          news.push(tRef.current('monde.emoteFrom', { name: name(tr), emote: tRef.current(`monde.emote.${e.emote}`) }))
        }
        before = new Map(list.map((tr) => [tr.id, tr]))
        if (news.length) setSaid(news.join(' '))
        setTravellers(list)
      },
    })
    poller.start()
    pollerRef.current = poller
    const beat = window.setInterval(() => {
      const s = saver.current
      const engine = engineRef.current
      if (!engine || document.visibilityState === 'hidden' || s.timer || Date.now() - s.last < HEARTBEAT_MS - 2000) return
      const [x, y] = engine.tile()
      s.last = Date.now()
      putPosition(zone.id, x, y, engine.facing()).catch(() => {})
    }, HEARTBEAT_MS / 3)
    return () => {
      poller.stop()
      pollerRef.current = null
      clearInterval(beat)
    }
  }, [engineReady, zone, visit])

  const sendEmote = async (kind) => {
    if (busyN) return
    setBusyN('emote')
    try {
      await postEmote(kind)
      sfx('tap')
      engineRef.current?.emote('me', kind)
      const near = engineRef.current && zone ? emoteSecretsNear(content, zone, kind, engineRef.current.tile()) : []
      if (near.length) window.setTimeout(() => askSecret(near), 600) // Shika answers a bow with his own
      setSaid(t('monde.emoteSent', { name: t(`monde.emote.${kind}`) }))
      setNeighboursOpen(false)
      setTravellerOpen(null)
    } catch (error) {
      setSaid(error instanceof ApiError && error.status === 429 ? t('monde.emoteTooMany') : t('monde.error'))
    } finally {
      setBusyN('')
    }
  }

  const changeSetting = async (body) => {
    const key = Object.keys(body)[0]
    setBusyN(key)
    try {
      const saved = await patchWorldSettings(body)
      setState((s) => ({ ...s, settings: saved }))
      sfx('tap')
    } catch {
      setSaid(t('monde.error'))
    } finally {
      setBusyN('')
    }
  }

  const joinTraveller = (tr) => {
    const at = engineRef.current?.traveller(tr.id)?.tile ?? [tr.x, tr.y]
    setNeighboursOpen(false)
    setTravellerOpen(null)
    engineRef.current?.setInput(true)
    engineRef.current?.goTo({ kind: 'traveller', id: tr.id, x: at[0], y: at[1] })
  }

  const visitHouse = async (tr) => {
    if (busyN) return
    setBusyN('visit')
    try {
      const data = await getHouseVisit(tr.id)
      // Back where one stood when one leaves.
      const engine = engineRef.current
      if (engine) {
        const [x, y] = engine.tile()
        setState((s) => ({ ...s, player: { ...s.player, x, y, facing: engine.facing() } }))
      }
      clearTimeout(saver.current.timer)
      saver.current.pending = null
      setNeighboursOpen(false)
      setTravellerOpen(null)
      setDialog(null)
      sfx('flip')
      setEngineReady(false)
      setOpening(true)
      setVisit(data)
    } catch (error) {
      setSaid(error instanceof ApiError && error.status === 404 ? t('monde.visitClosed') : t('monde.error'))
    } finally {
      setBusyN('')
    }
  }

  const leaveVisit = useCallback(() => {
    sfx('flip')
    setPieceOpen(null)
    setEngineReady(false)
    setOpening(true)
    setVisit(null)
  }, [])
  const leaveRef = useRef(leaveVisit)
  leaveRef.current = leaveVisit

  // The ambience (PR 5): made once the world is there, started by the first touch (iOS), following the zone and the
  // hour; gone with the screen.
  // Its module comes in its own chunk, once the world is drawn.
  const [ambienceReady, setAmbienceReady] = useState(0)
  useEffect(() => {
    if (phase !== 'ready' || !engineReady || ambienceRef.current) return undefined
    let amb = null
    let cancelled = false
    const host = mainRef.current
    const first = () => amb?.start()
    import('../monde/ambience.js')
      .then(({ createAmbience }) => {
        if (cancelled) return
        amb = createAmbience()
        ambienceRef.current = amb
        setAmbienceOn(amb.wanted())
        setAmbienceReady((n) => n + 1)
        host?.addEventListener('pointerdown', first, { once: true })
        host?.addEventListener('keydown', first, { once: true })
      })
      .catch(() => {})
    return () => {
      cancelled = true
      host?.removeEventListener('pointerdown', first)
      host?.removeEventListener('keydown', first)
    }
  }, [phase, engineReady])
  useEffect(() => () => {
    ambienceRef.current?.stop()
    ambienceRef.current = null
  }, [])
  useEffect(() => {
    if (!zone || !ambienceRef.current) return
    const tile = engineRef.current?.tile() ?? [state?.player?.x ?? 0, state?.player?.y ?? 0]
    ambienceRef.current.set({ daypart, season, weather: state?.weather, wind: zone.ambience?.wind ?? 0.4, indoor: Boolean(zone.room) })
    ambienceRef.current.near(zone, zone.room ? null : tile)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [zone, engineReady, ambienceReady, state?.weather])

  // The gifts of the seals, said once when one arrives, then gone.
  useEffect(() => {
    if (!giftNote) return undefined
    const id = window.setTimeout(() => setGiftNote(null), 7000)
    return () => clearTimeout(id)
  }, [giftNote])

  const saveHouse = async (layout) => {
    const house = await putHouse(layout)
    setState((s) => ({ ...s, house }))
    return house
  }

  // A `place` step: the layout and the piece put, judged by the server; right, the editor closes on the reply.
  const submitPlace = async ({ layout, piece }) => {
    const { quest, step } = editor
    const res = await postStep(quest.id, step.id, { layout, piece })
    if (res.ok) {
      sfx('ok')
      engineRef.current?.react(step.npc, 'happy')
      apply(quest.id, res)
      setEditor(null)
      if (res.reply?.length) setDialog({ kind: 'after', npc: step.npc, quest, step: { ...step, after: res.reply }, i: 0, res })
      else continueQuest({ quest, step, npc: step.npc }, res)
    } else {
      sfx('ko')
      engineRef.current?.react(step.npc, 'again')
    }
    return res
  }

  // While a sheet is open the canvas takes no taps and keeps the avatar above the sheet.
  // The first hint, too, keeps the avatar above it (at the foot of the path it would stand under the card).
  const sheetOpen = Boolean(dialog) || goToOpen || bagOpen || Boolean(editor) || Boolean(pieceOpen) || neighboursOpen || travellerOpen !== null
  const hintShown = (hint && engineReady && !sheetOpen && !zone?.room) || (Boolean(visit) && engineReady && !sheetOpen)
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
    // The sheet itself (a wrapper holds an absolutely placed sheet, the house's comes from its own chunk).
    const box = sheetRef.current
    const el = box?.classList.contains('monde-sheet') ? box : (box?.querySelector('.monde-sheet') ?? box)
    if (!el || typeof ResizeObserver === 'undefined') return undefined
    const ro = new ResizeObserver(() => engine.setInset(el.offsetHeight))
    ro.observe(el)
    return () => ro.disconnect()
  }, [sheetOpen, engineReady, hintShown, lazyReady])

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
      if (e.key === 'Escape' && sheetOpen) {
        setDialog(null)
        setGoToOpen(false)
        setBagOpen(false)
        setEditor(null)
        setPieceOpen(null)
        setNeighboursOpen(false)
        setTravellerOpen(null)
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
  }, [engineReady, sheetOpen])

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

  const m = zone && state && content ? marks(state, content, zone) : { npcs: new Set(), props: new Set() }
  const targets = zone
    ? [
        ...zone.npcs.map((n) => ({ key: `npc-${n.npc}`, kind: 'npc', npc: n.npc, x: n.x, y: n.y, name_jp: content.npcs[n.npc]?.name_jp, name_fr: content.npcs[n.npc]?.name_fr, mark: m.npcs.has(n.npc) })),
        ...zone.props.filter((p) => p.name_jp).map((p) => ({ key: `prop-${p.id}`, kind: 'prop', ...p, mark: m.props.has(p.id) })),
        ...zone.places.filter((p) => !(zone.fog ?? []).some((a) => p.x >= a.x && p.x < a.x + a.w && p.y >= a.y && p.y < a.y + a.h)).map((p) => ({ key: `place-${p.id}`, kind: 'place', ...p })),
        ...zone.props
          .filter((p) => p.fog)
          .map((p) => {
            const area = (zone.fog ?? []).find((a) => a.id === p.fog)
            return area ? { key: `fog-${area.id}`, kind: 'fog', area, x: p.x, y: p.y, name_jp: 'もう すこし', name_fr: t('monde.fogTarget', { name: area.name_fr }) } : null
          })
          .filter(Boolean),
        ...[...new Map(zone.exits.map((e) => [e.to.zone, e])).values()].map((e) => ({
          key: `exit-${e.to.zone}`,
          kind: 'exit',
          x: e.x,
          y: e.y,
          name_jp: content.zones[e.to.zone]?.name_jp,
          name_fr: t('monde.toward', { name: content.zones[e.to.zone]?.name_fr ?? '' }),
        })),
      ].sort((a, b) => Number(Boolean(b.mark)) - Number(Boolean(a.mark)))
    : []

  const npcOf = (id) => content?.npcs[id]
  const talkLine = dialog?.kind === 'talk' || dialog?.kind === 'after' ? (dialog.step.lines ?? dialog.step.after)[dialog.i] : null
  const speaker = talkLine?.who ?? dialog?.step?.prompt?.[0]?.who ?? dialog?.npc
  const inventory = state?.inventory ?? []
  const waitingWords = (state?.words ?? []).filter((w) => !w.in_reviews).length
  const visitName = visit ? travellerName(visit.owner, t('monde.traveller')) : ''
  const openTraveller = travellerOpen !== null ? travellers.find((tr) => tr.id === travellerOpen) : null
  const daily = state && content ? dailyOpen(state, content) : null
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
        {visit ? (
          <button type="button" className="monde__btn" aria-label={t('monde.visitLeave', { name: visitName })} onClick={leaveVisit}>
            <Icon name="chevron-left" size={22} />
          </button>
        ) : (
          <a href="#/" className="monde__btn" aria-label={t('monde.back')}>
            <Icon name="chevron-left" size={22} />
          </a>
        )}
        <h1 className="monde__title">
          <span lang="ja">{zone?.name_jp ?? 'じんじゃ'}</span>
          <span className="monde__title-fr">{visit ? t('monde.visitTitle', { name: visitName }) : (zone?.name_fr ?? t('monde.title'))}</span>
        </h1>
        {visit ? null : zone?.room ? (
          <button type="button" className="monde__btn monde__btn--text" onClick={() => setEditor({})} disabled={!engineReady || Boolean(editor)}>
            {t('monde.arrange')}
          </button>
        ) : (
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
        )}
        {!zone?.room && !visit && (
          <button
            type="button"
            className={`monde__btn monde__voisins${state?.settings?.hidden ? ' is-discreet' : ''}`}
            aria-label={t('monde.neighboursOpen', { n: travellers.length })}
            onClick={() => setNeighboursOpen(true)}
            disabled={!engineReady}
          >
            <VoisinsGlyph />
            {travellers.length > 0 && (
              <span className="monde__voisins-n" aria-hidden="true">
                {travellers.length}
              </span>
            )}
          </button>
        )}
        <button type="button" className="monde__btn monde__bag" aria-label={t('monde.bagOpen', { n: inventory.reduce((a, i) => a + i.n, 0) })} onClick={() => setBagOpen(true)} disabled={!engineReady}>
          <BagGlyph />
          {(inventory.length > 0 || waitingWords > 0) && <span className="monde__bag-dot" aria-hidden="true" />}
        </button>
        <button type="button" className="monde__btn monde__btn--text" onClick={() => setGoToOpen(true)} disabled={!engineReady}>
          {t('monde.goTo')}
        </button>
      </header>

      {go_ && engineReady && !sheetOpen && (
        <div className="monde-quest" role="status">
          {go_.step.prompt?.[0] && <Kana segments={segsWithName(go_.step.prompt[0].seg, playerName)} className="monde-quest__jp" />}
          <span className="monde-quest__fr">
            {go_.zone === zoneId
              ? t('monde.goHere', { name: go_.at?.name_fr ?? go_.zoneName?.name_fr ?? '' })
              : t('monde.goThere', { name: go_.zoneName?.name_fr ?? '' })}
          </span>
          <button
            type="button"
            className="monde-quest__go"
            onClick={() => {
              const engine = engineRef.current
              if (!engine) return
              if (go_.zone === zoneId) engine.goTo({ kind: 'place', ...(go_.at ?? zone.spawn) })
              else {
                const exit = zone.exits.find((e) => e.to.zone === go_.zone)
                if (exit) engine.goTo({ kind: 'tile', x: exit.x, y: exit.y })
              }
            }}
          >
            {t('monde.goButton')}
          </button>
        </div>
      )}

      {!go_ && daily && engineReady && !sheetOpen && !zone?.room && !visit && (
        <button
          type="button"
          className="monde-daily"
          onClick={() => {
            const n = zone?.npcs.find((x) => x.npc === daily.quest.giver)
            if (n) engineRef.current?.goTo({ kind: 'npc', npc: n.npc, x: n.x, y: n.y })
            else setSaid(t('monde.daily', { name: daily.npc?.name_fr ?? '' }))
          }}
        >
          <span className="monde-daily__mark" aria-hidden="true">
            !
          </span>
          <span lang="ja" className="monde-daily__jp">
            {daily.quest.title_jp}
          </span>
          <span className="monde-daily__fr">{t('monde.daily', { name: daily.npc?.name_fr ?? '' })}</span>
        </button>
      )}

      {hintShown && (
        <p ref={hintRef} className="monde__hint">
          {visit ? (
            t('monde.visitNote', { name: visitName })
          ) : (
            <>
              {t('monde.hint')}
              <span className="monde__hint-keys">{t('monde.hintKeys')}</span>
            </>
          )}
        </p>
      )}

      <p className="visually-hidden" role="status" aria-live="polite">
        {said}
      </p>

      {giftNote && engineReady && !sheetOpen && (
        <div className="monde-gift" role="status">
          {giftNote.map((g) => (
            <p key={g.seal} className="monde-gift__line">
              <span className="monde-gift__seal" aria-hidden="true">
                {g.kanji}
              </span>
              <Kana segments={items[g.item]?.seg ?? []} className="monde-gift__jp" />
              <span>{t('monde.sealGift', { kanji: g.kanji, name: items[g.item]?.fr ?? '' })}</span>
            </p>
          ))}
        </div>
      )}

      {(editor || pieceOpen) && (
        <div ref={sheetRef}>
          <Suspense fallback={null}>
            {editor ? (
              <HouseEditor
                engineRef={engineRef}
                editRef={editRef}
                zone={houseZone}
                items={items}
                pieces={state?.house?.pieces ?? []}
                quest={editor.quest ? { ...editor, npcJp: npcOf(editor.step.npc)?.name_jp, npcName: npcOf(editor.step.npc)?.name_fr } : null}
                name={playerName}
                showTr={showTr}
                audioIndex={voices}
                onSave={saveHouse}
                onSubmit={submitPlace}
                onClose={() => setEditor(null)}
                onReady={() => setLazyReady((n) => n + 1)}
              />
            ) : (
              <PieceSheet
                piece={pieceOpen}
                items={items}
                onClose={() => setPieceOpen(null)}
                onReady={() => setLazyReady((n) => n + 1)}
                onMove={
                  visit
                    ? null
                    : () => {
                        setPieceOpen(null)
                        setEditor({})
                      }
                }
              />
            )}
          </Suspense>
        </div>
      )}

      {goToOpen && (
        <div ref={sheetRef}>
          <GoTo
            t={t}
            targets={targets}
            credits={voices?.credits}
            ambience={visit || !ambienceRef.current ? null : { on: ambienceOn, onToggle: () => setAmbienceOn(Boolean(ambienceRef.current?.toggle())) }}
            onClose={() => setGoToOpen(false)}
            onPick={(target) => {
              setGoToOpen(false)
              engineRef.current?.setInput(true)
              engineRef.current?.goTo(target.kind === 'exit' ? { kind: 'tile', x: target.x, y: target.y } : target)
            }}
          />
        </div>
      )}

      {neighboursOpen && (
        <div ref={sheetRef}>
          <Suspense fallback={null}>
          <NeighboursSheet
            travellers={travellers}
            settings={state?.settings}
            busy={busyN}
            onEmote={sendEmote}
            onJoin={joinTraveller}
            onVisit={visitHouse}
            onSetting={changeSetting}
            onClose={() => setNeighboursOpen(false)}
            onReady={() => setLazyReady((n) => n + 1)}
          />
          </Suspense>
        </div>
      )}

      {travellerOpen !== null && openTraveller && (
        <div ref={sheetRef}>
          <Suspense fallback={null}>
            <TravellerSheet traveller={openTraveller} busy={busyN} onEmote={sendEmote} onJoin={joinTraveller} onVisit={visitHouse} onClose={() => setTravellerOpen(null)} onReady={() => setLazyReady((n) => n + 1)} />
          </Suspense>
        </div>
      )}

      {bagOpen && (
        <div ref={sheetRef}>
          <Bag inventory={inventory} items={items} words={state?.words} secrets={state?.secrets} busy={busyWords} onAddWords={addWords} onClose={() => setBagOpen(false)} />
        </div>
      )}

      {dialog && (
        <section ref={sheetRef} className={`monde-sheet monde-sheet--${dialog.kind}`} aria-labelledby="monde-speaker">
          <div className="monde-sheet__head">
            <h2 id="monde-speaker" className="monde-sheet__title">
              {dialog.kind === 'place' ? (
                <span lang="ja">{dialog.name_jp}</span>
              ) : dialog.kind === 'fog' ? (
                <>
                  <span lang="ja">もう すこし</span>
                  <span className="monde-sheet__who">{t('monde.fogTitle')}</span>
                </>
              ) : dialog.kind === 'secret' ? (
                <>
                  <span lang="ja">{dialog.secret.title_jp}</span>
                  <span className="monde-sheet__who">{dialog.secret.title_fr}</span>
                </>
              ) : (
                <>
                  <span lang="ja">{npcOf(speaker)?.name_jp}</span>
                  <span className="monde-sheet__who">{npcOf(speaker)?.name_fr}</span>
                </>
              )}
            </h2>
            {dialog.kind !== 'place' && dialog.kind !== 'end' && dialog.kind !== 'fog' && (
              <button type="button" className="monde-sheet__tr" aria-pressed={showTr} onClick={() => setShowTr((v) => !v)}>
                <Icon name="translate" size={16} />
                <span>{t(showTr ? 'monde.translateHide' : 'monde.translate')}</span>
              </button>
            )}
            <button type="button" className="monde-sheet__close" aria-label={t('monde.close')} onClick={() => setDialog(null)}>
              <Icon name="close" size={20} />
            </button>
          </div>

          {(dialog.kind === 'talk' || dialog.kind === 'after') && (
            <>
              <MondeLine key={`${dialog.step.id}-${dialog.i}`} id={`l-${dialog.step.id}-${dialog.i}`} line={talkLine} name={playerName} showTr={showTr} audioIndex={voices} />
              <div className="monde-sheet__actions">
                <Button variant="primary" onClick={nextTalk} autoFocus>
                  {t('monde.next')}
                </Button>
              </div>
            </>
          )}

          {dialog.kind === 'idle' && (
            <>
              <MondeLine id="l-idle" line={dialog.line} name={playerName} showTr={showTr} audioIndex={voices} />
              {dialog.soon && <p className="monde-sheet__note monde-sheet__note--soft">{t('monde.soon', { word: dialog.soon })}</p>}
              <div className="monde-sheet__actions">
                <Button variant="paper" onClick={() => setDialog(null)} autoFocus>
                  {t('monde.done')}
                </Button>
              </div>
            </>
          )}

          {dialog.kind === 'choose' && (
            <>
              <Lines lines={dialog.step.prompt} name={playerName} showTr={showTr} prefix={`p-${dialog.step.id}`} audioIndex={voices} />
              {/* The answer to what you said, right under the question. */}
              {dialog.reply && (
                <div className="monde-reply">
                  <Lines lines={dialog.reply} name={playerName} showTr={showTr} prefix={`r-${dialog.tried}`} audioIndex={voices} />
                </div>
              )}
              <p className="monde-sheet__ask" id="monde-ask">
                {t('monde.choose')}
              </p>
              <ul className="monde-choices" aria-labelledby="monde-ask">
                {dialog.options.map((o, i) => {
                  const st = optionState(o.id, { right: dialog.right, tried: dialog.wrong, revealed: dialog.revealed })
                  return (
                    <li key={o.id}>
                      <button
                        type="button"
                        className={`${choiceClass(st)} monde-choice`}
                        onClick={() => answer(o.id)}
                        autoFocus={i === 0}
                        disabled={dialog.busy || Boolean(dialog.right) || dialog.wrong.includes(o.id)}
                      >
                        <Kana segments={segsWithName(o.seg, playerName)} className="monde-choice__jp" />
                        {showTr && <span className="monde-choice__tr">{withName(o.fr, playerName)}</span>}
                        <ChoiceMark state={st} />
                      </button>
                    </li>
                  )
                })}
              </ul>
              {/* "Juste", or the right answer once shown after two misses; after one miss, only the tilt. */}
              {dialog.step.taste && dialog.right ? null : dialog.right || dialog.revealed ? (
                <ChoiceVerdict right={Boolean(dialog.right)} answer={lineText(dialog.step.options.find((o) => o.id === dialog.revealed), playerName)} />
              ) : (
                <p className="monde-sheet__again" role="status">
                  {dialog.tried > 0 ? t('monde.again') : ''}
                </p>
              )}
              {dialog.right && (
                <div className="monde-sheet__actions">
                  <Button variant="primary" onClick={afterRight} autoFocus>
                    {t('monde.next')}
                  </Button>
                </div>
              )}
            </>
          )}

          {dialog.kind === 'read' && content.signs[dialog.step.sign] && (
            <ReadBody d={dialog} sign={content.signs[dialog.step.sign]} name={playerName} showTr={showTr} onAnswer={answer} onNext={afterRight} audioIndex={voices} />
          )}
          {dialog.kind === 'pick' && (
            <PickBody
              d={dialog}
              items={items}
              name={playerName}
              showTr={showTr}
              audioIndex={voices}
              onToggle={(key) => {
                sfx('tap')
                setDialog((d) => ({ ...d, chosen: d.chosen.includes(key) ? d.chosen.filter((k) => k !== key) : [...d.chosen, key] }))
              }}
              onAnswer={answer}
              onNext={afterRight}
            />
          )}
          {dialog.kind === 'give' && (
            <GiveBody
              d={dialog}
              items={items}
              inventory={inventory}
              name={playerName}
              showTr={showTr}
              audioIndex={voices}
              onCount={(item, n) => setDialog((d) => ({ ...d, counts: { ...d.counts, [item]: n } }))}
              onAnswer={(counts) => answer(Object.fromEntries(Object.entries(counts).filter(([, n]) => n > 0)))}
              onNext={afterRight}
            />
          )}
          {dialog.kind === 'listen' && (
            <ListenBody d={dialog} items={items} name={playerName} showTr={showTr} onAnswer={answer} onNext={afterRight} audioIndex={voices} />
          )}
          {dialog.kind === 'build' && (
            <BuildBody
              d={dialog}
              name={playerName}
              showTr={showTr}
              audioIndex={voices}
              onTile={(i) => {
                sfx('tap')
                setDialog((d) => ({ ...d, chosen: [...d.chosen, i] }))
              }}
              onUndo={() => setDialog((d) => ({ ...d, chosen: d.chosen.slice(0, -1) }))}
              onAnswer={answer}
              onNext={afterRight}
            />
          )}

          {dialog.kind === 'end' && <EndBody d={dialog} items={items} onAddWords={addWords} onClose={() => setDialog(null)} />}

          {dialog.kind === 'fog' && (
            <>
              <p className="monde-sheet__note">
                {t(dialog.area.left === 1 ? 'monde.fogOne' : 'monde.fogLeft', { n: dialog.area.left, name: dialog.area.name_fr })}
              </p>
              <p className="monde-sheet__note monde-sheet__note--soft">{t('monde.fogWhy')}</p>
              <div className="monde-sheet__actions">
                <Button variant="paper" onClick={() => setDialog(null)} autoFocus>
                  {t('monde.done')}
                </Button>
              </div>
            </>
          )}

          {dialog.kind === 'secret' && (
            <>
              {dialog.secret.line && <MondeLine id={`l-secret-${dialog.secret.id}`} line={dialog.secret.line} name={playerName} showTr={showTr} audioIndex={voices} />}
              {dialog.secret.said !== undefined && (
                <p className="monde-sheet__note monde-secret__said">
                  {dialog.secret.said ? (
                    <>
                      <span lang="ja" className="monde-secret__jp">
                        {dialog.secret.said.jp}
                      </span>{' '}
                      {t('monde.secretSaid', { word: dialog.secret.said.reading, meaning: dialog.secret.said.meaning_fr })}
                    </>
                  ) : (
                    t('monde.secretSilent')
                  )}
                </p>
              )}
              {dialog.secret.word && (
                <p className="monde-secret__word">
                  <span className="monde-secret__label">{t('monde.secretWord')}</span>
                  <span lang="ja" className="monde-secret__jp">
                    {dialog.secret.word.jp}
                  </span>
                  {dialog.secret.word.reading !== dialog.secret.word.jp && (
                    <span lang="ja" className="monde-secret__reading">
                      {dialog.secret.word.reading}
                    </span>
                  )}
                  <span>{dialog.secret.word.meaning_fr}</span>
                </p>
              )}
              <p className="monde-sheet__note monde-sheet__note--soft">{dialog.secret.fact}</p>
              <p className="monde-sheet__note" role="status">
                {t(dialog.first ? 'monde.secretFound' : 'monde.secretAgain')}
              </p>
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
