// Le monde: what the quests ask now, read from GET /api/monde (each quest's status and step) and the content.
// Pure functions, tested in quest.test.js; the server judges every answer (POST .../steps/{step}).
// Design: docs/superpowers/specs/2026-12-05-monde.md, section 7.5.

const KIND_ORDER = { main: 0, side: 1, daily: 2 }

// The quests one can play now, the begun ones first: [{quest, step, status}] with the step one is at.
export function currentSteps(state, content) {
  const out = []
  for (const [id, mine] of Object.entries(state?.quests ?? {})) {
    if (mine.status !== 'active' && mine.status !== 'open') continue
    const quest = content?.quests?.[id]
    const step = quest?.steps.find((s) => s.id === mine.step)
    if (step) out.push({ quest, step, status: mine.status })
  }
  return out.sort(
    (a, b) => (a.status === 'active' ? 0 : 1) - (b.status === 'active' ? 0 : 1) || (KIND_ORDER[a.quest.kind] ?? 3) - (KIND_ORDER[b.quest.kind] ?? 3),
  )
}

// The step a touched inhabitant or prop opens: one whose `npc` is that inhabitant, or whose `prop` is that prop.
// A `go` step is never opened by a touch (one walks there).
export function stepForTarget(state, content, target) {
  for (const found of currentSteps(state, content)) {
    const { step } = found
    if (step.type === 'go') continue
    if (target?.kind === 'npc' && step.npc === target.npc) return found
    if (target?.kind === 'prop' && step.prop && step.prop === target.id) return found
  }
  return null
}

// Who wears the "!" in a zone: inhabitants and props that open a step now.
export function marks(state, content, zone) {
  const npcs = new Set()
  const props = new Set()
  if (!zone) return { npcs, props }
  const here = new Set(zone.npcs.map((n) => n.npc))
  const propsHere = new Set(zone.props.map((p) => p.id))
  for (const { step } of currentSteps(state, content)) {
    if (step.type === 'go') continue
    if (step.npc && here.has(step.npc)) npcs.add(step.npc)
    if (step.prop && propsHere.has(step.prop)) props.add(step.prop)
  }
  return { npcs, props }
}

// The `go` step one is at, with where it leads: {quest, step, zone, at: {x, y, name_jp, name_fr} | null}.
export function goTarget(state, content) {
  const found = currentSteps(state, content).find((c) => c.step.type === 'go' && c.status === 'active')
  if (!found) return null
  const zone = content.zones[found.step.zone]
  const place = found.step.place ? zone?.places.find((p) => p.id === found.step.place) : null
  return { ...found, zone: found.step.zone, at: place ?? null, zoneName: zone ? { name_jp: zone.name_jp, name_fr: zone.name_fr } : null }
}

// Arrived for a `go` step: in its zone, and within `radius` tiles of its place (when it names one).
export function arrived(go, zoneId, [x, y], radius = 2) {
  if (!go || go.zone !== zoneId) return false
  if (!go.at) return true
  return Math.max(Math.abs(go.at.x - x), Math.abs(go.at.y - y)) <= radius
}

// A quest of this inhabitant waiting for words the learner does not know yet (the 90 % rule): {quest, word}.
export function soonFor(state, content, npcId) {
  for (const [id, mine] of Object.entries(state?.quests ?? {})) {
    if (mine.status !== 'hidden' || mine.why !== 'words') continue
    const quest = content?.quests?.[id]
    if (quest?.giver === npcId) return { quest, word: mine.soon }
  }
  return null
}

// Should the next step open at once, without walking? When it is said by the same inhabitant, or by one standing
// within `near` tiles of the player in this zone (Rai at the stall next to Obaachan).
export function opensAtOnce(next, previous, zone, [x, y], near = 6) {
  if (!next || next.type === 'go') return false
  if (next.npc && next.npc === previous?.npc) return true
  const npc = zone?.npcs.find((n) => n.npc === next.npc)
  return Boolean(npc && Math.max(Math.abs(npc.x - x), Math.abs(npc.y - y)) <= near)
}

// A stall's or a board's objects one by one, for tapping: [{key, obj}] (5 red apples are 5 keys).
export function units(board = []) {
  return board.flatMap(({ obj, n }) => Array.from({ length: n }, (_, i) => ({ key: `${obj}#${i}`, obj })))
}

// The chosen keys as {obj: count}.
export function countsOf(keys) {
  const out = {}
  for (const key of keys) {
    const obj = key.split('#')[0]
    out[obj] = (out[obj] ?? 0) + 1
  }
  return out
}

// The inventory [{item, n}] as {item: n}, and how many of one object there are.
export const inventoryMap = (inventory = []) => Object.fromEntries(inventory.map(({ item, n }) => [item, n]))

// The text of a sentence built from tiles (the server judges it: lib/scenes.js's rules, server side).
export const builtText = (tiles, chosen) => chosen.map((i) => tiles[i]).join('')

// An object's drawing, or the furoshiki bundle: never a broken image.
export const objectSrc = (item) => `/monde/objets/${item?.art ?? 'furoshiki'}.svg`

// The audio of a line, when tools/voice/monde_voices.py made it (audio/monde/index.json lists it), else null.
export function lineAudio(line, index) {
  if (!line?.audio || !index?.has?.(line.audio)) return null
  return `/audio/monde/${line.audio}.m4a`
}

// The idle line of an inhabitant for this moment: the greeting of the hour the first time, then the others in turn.
export function idleLine(npc, daypart, count) {
  const idle = npc?.idle ?? []
  const greeting = idle.find((i) => i.when?.daypart_in?.includes(daypart))
  const others = idle.filter((i) => !i.when?.daypart_in && !i.when?.season_in)
  if (count === 0 && greeting) return greeting.line
  if (!others.length) return greeting?.line ?? null
  return others[(count - (greeting ? 1 : 0) + others.length) % others.length].line
}

// The inhabitants standing in a zone now: one who comes only during a quest (Gen-san at your house) while it is
// offered or begun, one who is away during a quest (Gen-san's own spot then) only while it is not begun.
export function presentNpcs(npcs, quests = {}) {
  return (npcs ?? []).filter((n) => {
    if (n.during) {
      const q = quests[n.during]
      return q && (q.status === 'open' || q.status === 'active')
    }
    if (n.away_during) return quests[n.away_during]?.status !== 'active'
    return true
  })
}
