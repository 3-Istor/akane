// Le monde, les voisins: the other travellers, polled every 4 s like la place (GET /api/monde/presence), only while
// the world is on screen and the page visible; what changed between two answers (who arrived, who walked, who
// went home); the emotes not shown yet; and how fast a neighbour walks to catch up. Pure, tested in presence.test.js.
// The engine draws them (setTravellers): hopping along the path A* finds between their two last tiles, fading in
// on arrival and out after 90 s without news (the server stops giving them).
// motion.js's SPEED (4 tiles a second), written here so this module does not pull motion.js into the screen's chunk.
const SPEED = 4

export const POLL_MS = 4000
export const HEARTBEAT_MS = 30000 // "je suis là" while standing still, so others keep seeing you (seen within 90 s)

// A poller that asks `load()` now, then `interval` ms after each answer, and only while the page is visible: hidden,
// it stops (no request at all), visible again, it asks at once. stop() for good when the screen goes.
export function createPoller({ load, onData, onError = () => {}, interval = POLL_MS, doc = globalThis.document, timers = globalThis }) {
  let timer = null
  let running = false
  let inflight = false
  let generation = 0
  const visible = () => !doc || doc.visibilityState !== 'hidden'
  const schedule = () => {
    timers.clearTimeout(timer)
    timer = running && visible() ? timers.setTimeout(tick, interval) : null
  }
  async function tick() {
    timer = null
    if (!running || !visible() || inflight) return
    inflight = true
    const mine = generation
    try {
      const data = await load()
      if (running && mine === generation) onData(data)
    } catch (error) {
      if (running && mine === generation) onError(error)
    } finally {
      inflight = false
      if (mine === generation) schedule()
    }
  }
  const onVisibility = () => {
    if (!running) return
    if (visible()) {
      timers.clearTimeout(timer)
      tick()
    } else {
      timers.clearTimeout(timer)
      timer = null
    }
  }
  return {
    start() {
      if (running) return
      running = true
      generation += 1
      doc?.addEventListener?.('visibilitychange', onVisibility)
      tick()
    },
    stop() {
      running = false
      generation += 1
      timers.clearTimeout(timer)
      timer = null
      doc?.removeEventListener?.('visibilitychange', onVisibility)
    },
    // Ask again now (after one's own emote, a setting changed).
    now() {
      if (!running) return
      timers.clearTimeout(timer)
      tick()
    },
    get running() {
      return running
    },
  }
}

// What changed from the travellers drawn (`known`: Map id -> {x, y}) to the new answer:
// {arrive: [traveller], move: [traveller], stay: [traveller], leave: [id]}.
export function diffTravellers(known, list) {
  const out = { arrive: [], move: [], stay: [], leave: [] }
  const seen = new Set()
  for (const t of list ?? []) {
    if (t == null || seen.has(t.id)) continue
    seen.add(t.id)
    const was = known.get(t.id)
    if (!was) out.arrive.push(t)
    else if (was.x !== t.x || was.y !== t.y) out.move.push(t)
    else out.stay.push(t)
  }
  for (const id of known.keys()) if (!seen.has(id)) out.leave.push(id)
  return out
}

// The emotes of this answer not shown yet ([{id, emote}]); `shown` (a Set of "id@emote_at") remembers them.
export function freshEmotes(list, shown) {
  const out = []
  for (const t of list ?? []) {
    if (!t?.emote || !t.emote_at) continue
    const key = `${t.id}@${t.emote_at}`
    if (shown.has(key)) continue
    shown.add(key)
    out.push({ id: t.id, emote: t.emote })
  }
  if (shown.size > 200) for (const k of [...shown].slice(0, shown.size - 100)) shown.delete(k)
  return out
}

// A neighbour's pace on a path of `tiles` steps: their own walk (4 tiles a second), faster when the path is long so
// they are there before the next answer (about 3.2 s), never a dash (9 at most). Tiles a second.
export function catchUpSpeed(tiles) {
  return Math.min(9, Math.max(SPEED, tiles / 3.2))
}

// Over this many tiles (or with no way between), a neighbour does not walk: they fade out and in where they are now.
export const JUMP_TILES = 28

// The name under a neighbour, never empty (the server gives none when the account's name looks like an address).
export const travellerName = (t, fallback) => (t?.name && String(t.name).trim()) || fallback

// Name tags that never cover a name or a figure in front of them: each figure (`figures`: [{id, x, feet, w}], `w`
// its tag's width; `me`: {x, feet} or null, the player, who has no tag) from the front (lower on screen) to the
// back; a tag sits at the feet, else one row lower when that is free, else it is hidden (the one behind gives way;
// touching the figure still shows the name on its card). Map id -> offset in px, or null when hidden.
export const TAG_H = 16
export const TAG_GAP = 17
const BODY = { half: 15, up: 46 }
export function tagSlots(figures, me = null) {
  const out = new Map()
  const boxes = [] // [x0, y0, x1, y1] already taken: tags placed and bodies in front
  const hit = (a) => boxes.some((b) => a[0] < b[2] && a[2] > b[0] && a[1] < b[3] && a[3] > b[1])
  const body = (f) => [f.x - BODY.half, f.feet - BODY.up, f.x + BODY.half, f.feet]
  const all = [...figures].sort((a, b) => b.feet - a.feet || String(a.id).localeCompare(String(b.id)))
  let meDone = !me
  for (const f of all) {
    if (!meDone && me.feet > f.feet) {
      boxes.push(body(me))
      meDone = true
    }
    let slot = null
    for (const dy of [0, TAG_GAP]) {
      const y = f.feet + 5 + dy
      const box = [f.x - f.w / 2, y, f.x + f.w / 2, y + TAG_H]
      if (!hit(box)) {
        slot = dy
        boxes.push(box)
        break
      }
    }
    out.set(f.id, slot)
    boxes.push(body(f))
  }
  return out
}
