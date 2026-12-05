// Le monde: the PixiJS engine. The only module that imports pixi.js, so PixiJS lives in the world's own chunk.
// It draws the zone (ground, props sorted by depth, the avatar, Kon), lights it for the hour, moves the season's
// particles, and walks the avatar (A* in map.js, hops in motion.js). Every text, choice and button stays in React
// over the canvas (screens/Monde.jsx). WebGL2 first, the Canvas renderer when WebGL is not there.
// Design: docs/superpowers/specs/2026-12-05-monde.md, sections 4, 10 and 12.
import { Application, Assets, Container, Graphics, Sprite, Text, Texture, UPDATE_PRIORITY } from 'pixi.js'
import { avatarCanvases } from './avatar.js'
import { BIRD_DAYPARTS, birdSpots, birdStep, peckTilt } from './birds.js'
import { TILE, approach, buildGrid, facingToward, findPath, isNextTo, isWalkable, nearestWalkable, smoothPath, tileAt } from './map.js'
import { SPEED, TURN_MS, clampCamera, follow, groundResolution, hop, light, makeFpsWatch, particles as particleSpec, seeded, zoomFor } from './motion.js'

const BASE = '/monde/'
const INK = 0x0f1830

// Textures painted here are cached by PixiJS under their canvas: `made` keeps them so destroy() frees them.
function canvasTexture(w, h, paint, made = null) {
  const canvas = document.createElement('canvas')
  canvas.width = w
  canvas.height = h
  paint(canvas.getContext('2d'), w, h)
  const texture = Texture.from(canvas)
  made?.push(texture)
  return texture
}

const radial = (stops) => (ctx, w, h) => {
  const g = ctx.createRadialGradient(w / 2, h / 2, 0, w / 2, h / 2, w / 2)
  for (const [at, color] of stops) g.addColorStop(at, color)
  ctx.fillStyle = g
  ctx.fillRect(0, 0, w, h)
}

function particleTexture(kind, made) {
  if (kind === 'snow') return canvasTexture(16, 16, radial([[0, 'rgba(255,255,255,1)'], [0.55, 'rgba(255,255,255,.95)'], [1, 'rgba(255,255,255,0)']]), made)
  if (kind === 'firefly' || kind === 'mote') return canvasTexture(24, 24, radial([[0, 'rgba(255,255,255,1)'], [0.25, 'rgba(255,255,255,.8)'], [1, 'rgba(255,255,255,0)']]), made)
  if (kind === 'petal')
    return canvasTexture(16, 16, (ctx) => {
      ctx.fillStyle = '#ffffff'
      ctx.beginPath()
      ctx.ellipse(8, 8, 6.5, 3.6, 0, 0, Math.PI * 2)
      ctx.fill()
      ctx.strokeStyle = 'rgba(15,24,48,.5)'
      ctx.lineWidth = 1
      ctx.stroke()
    }, made)
  return canvasTexture(20, 20, (ctx) => {
    ctx.fillStyle = '#ffffff'
    ctx.strokeStyle = 'rgba(15,24,48,.7)'
    ctx.lineWidth = 1.2
    ctx.beginPath()
    for (let i = 0; i < 10; i += 1) {
      const a = (-90 + i * 36) * (Math.PI / 180)
      const r = i % 2 === 0 ? 8.5 : 3.8
      ctx.lineTo(10 + r * Math.cos(a), 10 + r * Math.sin(a))
    }
    ctx.closePath()
    ctx.fill()
    ctx.stroke()
  }, made)
}

const artFile = (art, meta, season) => `${BASE}${art}${meta?.seasonal ? `-${season}` : ''}.svg`

// The device's pixel budget: never more than 2, 1.5 on a phone with 4 GB or less (monde.md 12.1).
export function renderResolution(nav = globalThis.navigator, dpr = globalThis.devicePixelRatio || 1) {
  const cap = nav?.deviceMemory && nav.deviceMemory <= 4 ? 1.5 : 2
  return Math.min(dpr, cap)
}

export async function createEngine(host, options) {
  const { zone, art, season, daypart, reduced = false, player: start, callbacks = {}, forceCanvas = false } = options
  const grid = buildGrid(zone)
  const zoneW = grid.w * TILE
  const zoneH = grid.h * TILE
  const lit = light(daypart)
  const res = renderResolution()
  let zoomLevel = 'proche'
  let zoom = zoomFor(zoomLevel, host.clientWidth || 390, host.clientHeight || 700, zoneW, zoneH)
  const texRes = Math.min(3, Math.max(1, Math.ceil(res * zoom * 2) / 2))

  let destroyed = false
  const made = [] // textures this engine painted or generated, freed by destroy()
  const app = new Application()
  await app.init({
    resizeTo: host,
    preference: forceCanvas ? ['canvas'] : ['webgl', 'canvas'],
    background: '#22352b',
    antialias: false,
    resolution: res,
    autoDensity: true,
    autoStart: false,
    powerPreference: 'low-power',
  })
  const canvas = app.canvas
  canvas.setAttribute('aria-hidden', 'true')
  canvas.style.display = 'block'
  host.appendChild(canvas)

  // ---------------------------------------------------------------- textures
  const propArts = [...new Set(zone.props.map((p) => p.art))]
  const npcArts = zone.npcs.map((n) => n.npc)
  // The ground of a big zone (the village is 1280 x 1792 world px) is one texture: its resolution is capped so it
  // stays under about 6 million pixels (24 MB of GPU memory) and 4096 px a side; on a phone with 4 GB or less, 3
  // million pixels and 2048 px a side (12 MB, the texture size every mobile GPU takes), a little softer up close.
  const groundRes = groundResolution(texRes, zoneW, zoneH)
  const sources = [
    { alias: `ground:${zone.id}:${season}`, src: `${BASE}${zone.id}-sol-${season}.svg`, data: { resolution: groundRes } },
    ...propArts.map((a) => ({ alias: `art:${a}`, src: artFile(a, art[a], season), data: { resolution: texRes } })),
  ]
  for (const id of npcArts) {
    const meta = art[id]
    if (!meta) continue
    sources.push({ alias: `npc:${id}`, src: `${BASE}${id}.svg`, data: { resolution: texRes * 1.5 } })
    if (meta.parts?.tail) sources.push({ alias: `npc:${id}:tail`, src: `${BASE}${meta.parts.tail}.svg`, data: { resolution: texRes * 1.5 } })
    if (meta.parts?.blink) sources.push({ alias: `npc:${id}:blink`, src: `${BASE}${meta.parts.blink}.svg`, data: { resolution: texRes * 1.5 } })
  }
  const [textures, avatar] = await Promise.all([
    Assets.load(sources),
    avatarCanvases(start.avatar ?? {}, (texRes * 1.5 * 40) / 200),
  ])
  const tex = (alias) => textures[alias] ?? Texture.EMPTY

  // ---------------------------------------------------------------- scene
  const world = new Container()
  const groundLayer = new Container()
  const shadowLayer = new Container()
  const actors = new Container({ sortableChildren: true })
  const glowLayer = new Container()
  const fxLayer = new Container()
  world.addChild(groundLayer, shadowLayer, actors, glowLayer, fxLayer)
  app.stage.addChild(world)

  const ground = new Sprite(tex(`ground:${zone.id}:${season}`))
  ground.width = zoneW
  ground.height = zoneH
  ground.tint = lit.scene
  groundLayer.addChild(ground)

  // The stream's light: small dashes drifting on the water.
  const shimmer = []
  const waterRows = []
  for (let y = 0; y < grid.h; y += 1) {
    const cols = [...zone.ground[y]].map((c, x) => (zone.legend[c] === 'eau' ? x : -1)).filter((x) => x >= 0)
    if (cols.length) waterRows.push({ y, from: Math.min(...cols), to: Math.max(...cols) + 1 })
  }
  const rnd = seeded(7)
  if (waterRows.length && !reduced) {
    const dash = new Graphics().roundRect(0, 0, 10, 2, 1).fill({ color: 0xffffff })
    const dashTex = app.renderer.generateTexture(dash)
    dash.destroy()
    made.push(dashTex)
    for (let i = 0; i < 14; i += 1) {
      const row = waterRows[i % waterRows.length]
      const s = new Sprite(dashTex)
      s.anchor.set(0.5)
      s.x = (row.from + rnd() * (row.to - row.from)) * TILE
      s.y = row.y * TILE + 6 + rnd() * 20
      s.alpha = 0
      s.tint = lit.scene
      groundLayer.addChild(s)
      shimmer.push({ s, row, speed: 6 + rnd() * 8, phase: rnd() * Math.PI * 2 })
    }
  }

  const shadowTex = canvasTexture(64, 24, (ctx) => {
    ctx.fillStyle = 'rgba(15,24,48,.24)'
    ctx.beginPath()
    ctx.ellipse(32, 12, 30, 10, 0, 0, Math.PI * 2)
    ctx.fill()
  }, made)
  const haloTex = canvasTexture(128, 128, radial([[0, 'rgba(255,214,140,.95)'], [0.35, 'rgba(255,190,110,.4)'], [1, 'rgba(255,170,90,0)']]), made)

  const swaying = []
  const propMarks = new Map()
  const occluders = []
  const halos = []
  const propsById = new Map()
  for (const p of zone.props) {
    const meta = art[p.art]
    if (!meta) continue
    const s = new Sprite(tex(`art:${p.art}`))
    s.width = meta.w
    s.height = meta.h
    s.anchor.set(meta.anchor[0] / meta.w, meta.anchor[1] / meta.h)
    const wx = p.x * TILE + TILE / 2
    const wy = p.y * TILE + TILE
    s.position.set(wx, wy)
    if (p.flip) s.scale.x *= -1
    s.zIndex = wy
    s.tint = lit.scene
    actors.addChild(s)
    propsById.set(p.id, { prop: p, sprite: s })
    // Tall drawings (torii, the hall, trees) turn see-through while the avatar is behind them.
    if (meta.h >= 60) {
      const left = wx - (p.flip ? meta.w - meta.anchor[0] : meta.anchor[0])
      occluders.push({ s, x0: left, x1: left + meta.w, y0: wy - meta.anchor[1], y1: wy - 6 })
    }
    if (meta.sway && !reduced) swaying.push({ s, amp: (meta.sway * Math.PI) / 180, phase: rnd() * 6, period: 3200 + rnd() * 2400 })
    for (const [lx, ly, r] of meta.lights ?? []) {
      const dx = p.flip ? meta.anchor[0] - lx : lx - meta.anchor[0]
      const h = new Sprite(haloTex)
      h.anchor.set(0.5)
      h.blendMode = 'add'
      h.position.set(wx + dx, wy - meta.anchor[1] + ly)
      h.width = h.height = r * 2
      h.alpha = lit.halo
      h.visible = lit.halo > 0
      glowLayer.addChild(h)
      halos.push({ h, phase: rnd() * 6, base: lit.halo })
    }
  }

  // Kon (and any inhabitant drawn in parts): body, tail that wags, eyes that blink.
  const npcs = []
  for (const n of zone.npcs) {
    const meta = art[n.npc]
    if (!meta) continue
    const c = new Container()
    const wx = n.x * TILE + TILE / 2
    const wy = n.y * TILE + TILE
    c.position.set(wx, wy)
    c.zIndex = wy
    const shadow = new Sprite(shadowTex)
    shadow.anchor.set(0.5)
    shadow.width = 34
    shadow.height = 10
    shadow.position.set(wx, wy - 1)
    shadowLayer.addChild(shadow)
    let tail = null
    if (meta.parts?.tail) {
      tail = new Sprite(tex(`npc:${n.npc}:tail`))
      tail.width = meta.w
      tail.height = meta.h
      const [px, py] = meta.parts.pivot
      tail.anchor.set(px / meta.w, py / meta.h)
      tail.position.set(px - meta.anchor[0], py - meta.anchor[1])
      tail.tint = lit.actors
      c.addChild(tail)
    }
    const body = new Sprite(tex(`npc:${n.npc}`))
    body.width = meta.w
    body.height = meta.h
    body.anchor.set(meta.anchor[0] / meta.w, meta.anchor[1] / meta.h)
    body.tint = lit.actors
    c.addChild(body)
    if (n.facing === 'e') c.scale.x = -1
    actors.addChild(c)
    for (const [lx, ly, r] of meta.lights ?? []) {
      const dx = (n.facing === 'e' ? -1 : 1) * (lx - meta.anchor[0])
      const h = new Sprite(haloTex)
      h.anchor.set(0.5)
      h.blendMode = 'add'
      h.position.set(wx + dx, wy - meta.anchor[1] + ly)
      h.width = h.height = r * 2
      h.alpha = lit.halo
      h.visible = lit.halo > 0
      glowLayer.addChild(h)
      halos.push({ h, phase: rnd() * 6, base: lit.halo })
    }
    npcs.push({ ...n, c, body, tail, baseSY: body.scale.y, open: body.texture, blink: textures[`npc:${n.npc}:blink`] ?? null, nextBlink: 1500 + rnd() * 3000, react: null, mark: null, bubble: null })
  }

  // A few sparrows on the grass by day (birds.js): decoration, never under reduced motion.
  const birds = []
  if (!reduced && BIRD_DAYPARTS.includes(daypart)) {
    const birdTex = canvasTexture(56, 44, (ctx) => {
      ctx.scale(2, 2)
      ctx.lineWidth = 1.4
      ctx.strokeStyle = '#0f1830'
      ctx.lineJoin = 'round'
      ctx.fillStyle = '#7a5236' // tail
      ctx.beginPath()
      ctx.moveTo(19, 12)
      ctx.lineTo(26, 9)
      ctx.lineTo(25, 14)
      ctx.closePath()
      ctx.fill()
      ctx.stroke()
      ctx.fillStyle = '#b98a5e' // body
      ctx.beginPath()
      ctx.ellipse(14, 14, 8, 5.6, -0.15, 0, Math.PI * 2)
      ctx.fill()
      ctx.stroke()
      ctx.fillStyle = '#8a5a3c' // wing
      ctx.beginPath()
      ctx.ellipse(16, 13, 5, 3, -0.3, 0, Math.PI * 2)
      ctx.fill()
      ctx.fillStyle = '#f3ead8' // head, paper cheek
      ctx.beginPath()
      ctx.arc(8, 9, 4.6, 0, Math.PI * 2)
      ctx.fill()
      ctx.stroke()
      ctx.fillStyle = '#7a4a2c' // chestnut cap
      ctx.beginPath()
      ctx.arc(8, 9, 4.6, Math.PI * 1.05, Math.PI * 1.95)
      ctx.fill()
      ctx.fillStyle = '#0f1830' // eye, cheek spot, beak
      ctx.beginPath()
      ctx.arc(6.6, 9, 0.9, 0, Math.PI * 2)
      ctx.arc(9.6, 11, 0.9, 0, Math.PI * 2)
      ctx.fill()
      ctx.beginPath()
      ctx.moveTo(3.8, 9.2)
      ctx.lineTo(1.6, 10)
      ctx.lineTo(3.8, 10.8)
      ctx.fill()
      ctx.strokeStyle = '#c63a22' // legs
      ctx.lineWidth = 1
      ctx.beginPath()
      ctx.moveTo(12, 19)
      ctx.lineTo(12, 21.5)
      ctx.moveTo(15, 19)
      ctx.lineTo(15, 21.5)
      ctx.stroke()
    }, made)
    for (const b of birdSpots(zone, grid, seeded(zone.id.length * 97 + 13))) {
      const s = new Sprite(birdTex)
      s.anchor.set(0.5, 21 / 22)
      s.width = 18
      s.height = 14
      s.tint = lit.actors
      actors.addChild(s)
      birds.push({ b, s, sx: s.scale.x })
    }
  }

  // The player.
  const playerOpen = Texture.from(avatar.open)
  const playerClosed = Texture.from(avatar.closed)
  const me = new Container()
  const meSprite = new Sprite(playerOpen)
  meSprite.anchor.set(0.5, 232 / 240)
  meSprite.width = 40
  meSprite.height = 48
  meSprite.tint = lit.actors
  me.addChild(meSprite)
  const meShadow = new Sprite(shadowTex)
  meShadow.anchor.set(0.5)
  meShadow.width = 30
  meShadow.height = 9
  shadowLayer.addChild(meShadow)
  // A learner whose avatar is Kon himself: a vermilion ring at the feet says which fox is "me".
  const meRing = (start.avatar?.character ?? 'kon') === 'kon'
    ? new Graphics().ellipse(0, 0, 15, 5.5).stroke({ width: 2, color: 0xc63a22, alpha: 0.9 })
    : null
  if (meRing) shadowLayer.addChild(meRing)
  actors.addChild(me)
  // Back where one left, unless that is next to an inhabitant: then one comes up the path again (the spawn), so
  // two figures never open the scene on top of each other.
  const nextToSomeone = (x, y) => zone.npcs.some((n) => isNextTo([x, y], [n.x, n.y]))
  const spawnTile = [zone.spawn.x, zone.spawn.y]
  let startTile = isWalkable(grid, start.x, start.y) ? [start.x, start.y] : (nearestWalkable(grid, start.x, start.y, 6) ?? spawnTile)
  if (nextToSomeone(...startTile)) startTile = spawnTile
  const pos = { x: startTile[0] * TILE + TILE / 2, y: startTile[1] * TILE + TILE / 2 }
  let tile = startTile
  let facing = start.facing ?? 's'
  let flip = facing === 'w' ? -1 : 1
  let flipFrom = flip
  let flipTarget = flip
  let flipT = 1
  let walked = 0
  let path = []
  let pending = null // what to do on arrival: {kind, ...}
  let nextBlink = 2000
  let blinking = 0
  let held = null
  let inputOn = true
  let fade = null // reduced motion: {phase: 'out' | 'in', t, to}

  // Where a `go` step leads: a ring of vermilion ink that breathes on the ground (none when the place is elsewhere).
  const beacon = new Graphics().circle(0, 0, 13).stroke({ width: 2.5, color: 0xc63a22, alpha: 0.9 }).circle(0, 0, 20).stroke({ width: 1.5, color: 0xc63a22, alpha: 0.5 })
  beacon.visible = false
  shadowLayer.addChild(beacon)

  // The ink circle where one is going.
  const marker = new Graphics().circle(0, 0, 9).stroke({ width: 2, color: INK, alpha: 0.85 }).circle(0, 0, 3).fill({ color: 0xc63a22, alpha: 0.9 })
  marker.visible = false
  fxLayer.addChild(marker)
  let markerT = 0

  // The light: halos (in the evening and at night), morning mist, the vignette.
  const mists = []
  if (lit.mist > 0) {
    const mistTex = canvasTexture(256, 64, radial([[0, 'rgba(255,250,240,.9)'], [1, 'rgba(255,250,240,0)']]), made)
    for (let i = 0; i < 4; i += 1) {
      const m = new Sprite(mistTex)
      m.anchor.set(0.5)
      m.width = 380
      m.height = 70
      m.position.set(rnd() * zoneW, 120 + i * (zoneH / 4))
      m.alpha = lit.mist * 0.8
      fxLayer.addChild(m)
      mists.push({ m, speed: (reduced ? 0 : 4 + rnd() * 5) * (i % 2 ? 1 : -1) })
    }
  }
  const vignetteTex = canvasTexture(256, 256, radial([[0.45, 'rgba(15,24,48,0)'], [1, 'rgba(15,24,48,1)']]), made)
  const vignette = new Sprite(vignetteTex)
  vignette.alpha = lit.vignette
  app.stage.addChild(vignette)

  // The season's particles, in world space, kept around the view.
  let economy = false
  const parts = []
  const partLayer = new Container()
  fxLayer.addChild(partLayer)
  function buildParticles() {
    partLayer.removeChildren().forEach((c) => c.destroy())
    parts.length = 0
    if (zone.ambience?.particles === 'none') return
    const spec = particleSpec(season, daypart, { reduced, economy })
    if (!spec.count) return
    const ptex = particleTexture(spec.kind, made)
    for (let i = 0; i < spec.count; i += 1) {
      const s = new Sprite(ptex)
      s.anchor.set(0.5)
      s.tint = spec.colors[i % spec.colors.length]
      const size = spec.kind === 'snow' ? 2 + rnd() * 3 : spec.kind === 'firefly' ? 7 + rnd() * 6 : spec.kind === 'mote' ? 4 + rnd() * 3 : 6 + rnd() * 3
      s.width = s.height = size
      if (spec.kind === 'firefly' || spec.kind === 'mote') s.blendMode = 'add'
      partLayer.addChild(s)
      parts.push({ s, kind: spec.kind, x: rnd(), y: rnd(), vy: spec.fall[0] + rnd() * (spec.fall[1] - spec.fall[0]), sway: spec.sway * (0.5 + rnd()), phase: rnd() * 6, spin: (rnd() - 0.5) * 2 })
    }
  }
  buildParticles()

  // ---------------------------------------------------------------- camera
  const cam = { x: pos.x, y: pos.y }
  let inset = 0 // px of the screen's bottom covered by a sheet
  function cameraTarget() {
    const vw = app.screen.width / zoom
    const vh = app.screen.height / zoom
    const ty = pos.y + inset / 2 / zoom
    return { x: clampCamera(pos.x, vw, zoneW), y: clampCamera(ty, vh + inset / zoom, zoneH + inset / zoom), vw, vh }
  }
  function placeWorld() {
    world.scale.set(zoom)
    world.position.set(Math.round(app.screen.width / 2 - cam.x * zoom), Math.round(app.screen.height / 2 - cam.y * zoom))
    vignette.width = app.screen.width
    vignette.height = app.screen.height
  }
  {
    const t = cameraTarget()
    cam.x = t.x
    cam.y = t.y
    placeWorld()
  }

  // ---------------------------------------------------------------- movement
  function setFacing(next) {
    facing = next
    const target = next === 'w' ? -1 : next === 'e' ? 1 : flipTarget
    if (target !== flipTarget) {
      flipFrom = flip
      flipTarget = target
      flipT = 0
    }
  }

  function walk(tiles, then = null) {
    if (!tiles || tiles.length === 0) return false
    const smooth = smoothPath(grid, tiles)
    path = smooth.slice(1).map(([x, y]) => ({ x: x * TILE + TILE / 2, y: y * TILE + TILE / 2, tile: [x, y] }))
    pending = then
    const end = tiles[tiles.length - 1]
    if (path.length === 0) {
      arrive()
      return true
    }
    marker.position.set(end[0] * TILE + TILE / 2, end[1] * TILE + TILE / 2)
    marker.visible = true
    marker.alpha = 1
    markerT = 0
    callbacks.onMoveStart?.()
    if (reduced) {
      const last = path[path.length - 1]
      if (Math.abs(last.x - pos.x) > 0.5) setFacing(last.x > pos.x ? 'e' : 'w')
      fade = { phase: 'out', t: 0 }
    }
    wake()
    return true
  }

  // An inhabitant one talks to turns toward the avatar (drawn facing west; scale -1 faces east).
  function turnNpc(n) {
    if (tile[0] !== n.x) n.c.scale.x = tile[0] > n.x ? -1 : 1
  }

  const exitAt = new Map((zone.exits ?? []).map((e) => [`${e.x},${e.y}`, e]))

  function arrive() {
    marker.visible = false
    const then = pending
    pending = null
    const exit = exitAt.get(`${tile[0]},${tile[1]}`)
    if (exit) {
      held = null
      callbacks.onMoveEnd?.({ x: tile[0], y: tile[1], facing })
      callbacks.onExit?.(exit)
      return
    }
    if (then?.face) setFacing(facingToward(tile, then.face))
    if (then?.target?.kind === 'npc') {
      const n = npcs.find((x) => x.npc === then.target.npc)
      if (n) turnNpc(n)
    }
    callbacks.onMoveEnd?.({ x: tile[0], y: tile[1], facing })
    if (then) callbacks.onArrive?.(then.target)
    if (held && !then) step(...held)
  }

  function step(dx, dy) {
    if (!inputOn || path.length || fade) return false
    const nx = tile[0] + dx
    const ny = tile[1] + dy
    if (dx) setFacing(dx > 0 ? 'e' : 'w')
    else setFacing(dy > 0 ? 's' : 'n')
    if (!isWalkable(grid, nx, ny)) {
      wake()
      return false
    }
    return walk([tile, [nx, ny]])
  }

  function goTo(target) {
    if (!inputOn) return false
    if (target.kind === 'npc') {
      const found = approach(grid, tile, [[target.x, target.y]], { side: 3 })
      if (!found) return false
      return walk(found.path, { face: found.face, target })
    }
    if (target.kind === 'prop') {
      const solid = target.solid?.length ? target.solid : [[Math.floor(target.x), Math.floor(target.y)]]
      const found = approach(grid, tile, solid)
      if (!found) return false
      return walk(found.path, { face: found.face, target })
    }
    const goal = nearestWalkable(grid, target.x, target.y, 3)
    if (!goal) return false
    const tiles = findPath(grid, tile, goal)
    return walk(tiles, target.kind === 'place' ? { target } : null)
  }

  // Next to an inhabitant: talk to them (Enter or Space).
  function interactNearby() {
    if (!inputOn) return false
    const n = npcs.find((x) => isNextTo(tile, [x.x, x.y]))
    if (!n) {
      // Next to a named prop (the stall, the sign): open it.
      for (const { prop } of propsById.values()) {
        if (!prop.name_jp) continue
        const near = prop.solid.find((t) => isNextTo(tile, t))
        if (near) {
          setFacing(facingToward(tile, near))
          wake()
          callbacks.onArrive?.({ kind: 'prop', ...prop })
          return true
        }
      }
      return false
    }
    setFacing(facingToward(tile, [n.x, n.y]))
    turnNpc(n)
    wake()
    callbacks.onArrive?.({ kind: 'npc', npc: n.npc, x: n.x, y: n.y, quest: n.quest })
    return true
  }

  // ---------------------------------------------------------------- input
  let down = null
  const onDown = (e) => {
    down = { x: e.clientX, y: e.clientY, id: e.pointerId }
  }
  const onUp = (e) => {
    if (!down || down.id !== e.pointerId) return
    const moved = Math.hypot(e.clientX - down.x, e.clientY - down.y)
    down = null
    if (moved > 12 || !inputOn) return
    const rect = canvas.getBoundingClientRect()
    const wx = (e.clientX - rect.left - world.position.x) / zoom
    const wy = (e.clientY - rect.top - world.position.y) / zoom
    tap(wx, wy)
  }
  function tap(wx, wy) {
    for (const n of npcs) {
      const cx = n.x * TILE + TILE / 2
      const by = n.y * TILE + TILE
      if (wx > cx - 24 && wx < cx + 24 && wy > by - 54 && wy < by + 6) {
        goTo({ kind: 'npc', npc: n.npc, x: n.x, y: n.y, quest: n.quest })
        return
      }
    }
    const [tx, ty] = tileAt(wx, wy)
    for (const { prop } of propsById.values()) {
      if (!prop.name_jp) continue
      if (prop.solid.some(([x, y]) => x === tx && y === ty)) {
        goTo({ kind: 'prop', ...prop })
        return
      }
    }
    goTo({ kind: 'tile', x: tx, y: ty })
  }
  canvas.addEventListener('pointerdown', onDown)
  canvas.addEventListener('pointerup', onUp)

  // ---------------------------------------------------------------- frame
  const watch = makeFpsWatch()
  let time = 0
  let restFor = 0
  let lastFrameAt = performance.now()
  const frameTimes = []

  function update(ticker) {
    const dt = Math.min(ticker.deltaMS, 100)
    time += dt
    const now = performance.now()
    frameTimes.push(now - lastFrameAt)
    lastFrameAt = now
    if (frameTimes.length > 240) frameTimes.shift()
    let busy = false

    // Walk along the path (or fade there, under reduced motion).
    if (fade) {
      busy = true
      fade.t += dt
      if (fade.phase === 'out') {
        me.alpha = Math.max(0, 1 - fade.t / 110)
        if (fade.t >= 110) {
          const last = path[path.length - 1]
          pos.x = last.x
          pos.y = last.y
          tile = last.tile
          path = []
          fade = { phase: 'in', t: 0 }
        }
      } else {
        me.alpha = Math.min(1, fade.t / 110)
        if (fade.t >= 110) {
          fade = null
          me.alpha = 1
          arrive()
        }
      }
    } else if (path.length) {
      busy = true
      let budget = (SPEED * TILE * dt) / 1000
      while (budget > 0 && path.length) {
        const next = path[0]
        const dx = next.x - pos.x
        const dy = next.y - pos.y
        const d = Math.hypot(dx, dy)
        if (Math.abs(dx) > 0.5) setFacing(dx > 0 ? 'e' : 'w')
        if (d <= budget) {
          pos.x = next.x
          pos.y = next.y
          walked += d
          budget -= d
          tile = next.tile
          path.shift()
          if (!path.length) arrive()
        } else {
          pos.x += (dx / d) * budget
          pos.y += (dy / d) * budget
          walked += budget
          budget = 0
        }
        tile = tileAt(pos.x, pos.y)
      }
    }

    // The avatar: hop while walking, breathe and blink at rest, turn like a paper card.
    const moving = path.length > 0 && !fade
    const h = moving && !reduced ? hop(walked) : { y: 0, sx: 1, sy: 1, shadow: 1 }
    if (!moving) walked = Math.round(walked / 32) * 32 // land on the next hop's start
    if (flipT < 1) {
      flipT = Math.min(1, flipT + dt / TURN_MS)
      flip = flipFrom + (flipTarget - flipFrom) * flipT
      busy = true
    }
    const breathe = !moving && !reduced ? 1 + 0.018 * Math.sin((time / 3800) * Math.PI * 2) : 1
    me.position.set(pos.x, pos.y + TILE / 2 - 2 + h.y)
    me.scale.set(flip * h.sx, h.sy * breathe)
    me.zIndex = pos.y + TILE / 2
    meShadow.position.set(pos.x, pos.y + TILE / 2 - 2)
    if (meRing) {
      meRing.position.set(pos.x, pos.y + TILE / 2 - 2)
      meRing.alpha = me.alpha
    }
    const feet = pos.y + TILE / 2
    for (const o of occluders) {
      const behind = feet < o.y1 && feet - 44 < o.y1 && feet > o.y0 + 10 && pos.x + 14 > o.x0 && pos.x - 14 < o.x1
      const goal = behind ? 0.42 : 1
      if (Math.abs(o.s.alpha - goal) > 0.01) {
        o.s.alpha = reduced ? goal : o.s.alpha + (goal - o.s.alpha) * Math.min(1, dt / 120)
        busy = true
      }
    }
    meShadow.scale.set(h.shadow * (30 / 64), h.shadow * (9 / 24))
    if (!reduced) {
      nextBlink -= dt
      if (nextBlink <= 0 && blinking <= 0) {
        blinking = 130
        meSprite.texture = playerClosed
      }
      if (blinking > 0) {
        blinking -= dt
        if (blinking <= 0) {
          meSprite.texture = playerOpen
          nextBlink = 2600 + Math.random() * 3600
        }
      }
    }

    // Kon: tail, breath, blink, reactions.
    for (const n of npcs) {
      if (!reduced) {
        if (n.tail) n.tail.rotation = 0.1 * Math.sin((time / 1700) * Math.PI * 2) + (n.react?.kind === 'happy' ? 0.18 * Math.sin(time / 60) : 0)
        n.body.scale.y = n.baseSY * (1 + 0.016 * Math.sin((time / 3400) * Math.PI * 2))
        n.nextBlink -= dt
        if (n.blink && n.nextBlink <= 0) {
          n.body.texture = n.blink
          if (n.nextBlink <= -140) {
            n.body.texture = n.open
            n.nextBlink = 2400 + Math.random() * 4200
          }
        }
      }
      if (n.react) {
        busy = true
        n.react.t += dt
        const k = n.react.t / n.react.ms
        if (n.react.kind === 'again') n.c.rotation = -0.2 * Math.sin(Math.PI * Math.min(1, k))
        if (n.react.kind === 'happy' && !reduced) n.c.position.y = n.y * TILE + TILE - Math.abs(Math.sin(Math.PI * 2 * Math.min(1, k))) * 6
        if (k >= 1) {
          n.c.rotation = 0
          n.c.position.y = n.y * TILE + TILE
          n.react = null
        }
      }
      if (n.mark) n.mark.position.y = n.y * TILE + TILE - 60 + (reduced ? 0 : Math.sin(time / 380) * 2.5)
      if (n.bubble) {
        busy = true
        const sy = world.position.y + (n.y * TILE + TILE - 72) * zoom
        const seen = sy > 96 && sy < app.screen.height - inset - 40
        if (n.bubble.t === 0 && !seen) {
          n.bubble.g.alpha = 0
          continue
        }
        n.bubble.t += dt
        const left = n.bubble.ms - n.bubble.t
        n.bubble.g.alpha = Math.min(1, n.bubble.t / 160, left / 300)
        if (left <= 0) {
          n.bubble.g.destroy({ children: true })
          n.bubble = null
        }
      }
    }

    for (const { b, s, sx } of birds) {
      if (birdStep(b, dt, { x: pos.x, y: pos.y + TILE / 2 }, Math.random)) busy = true
      s.visible = b.state !== 'away'
      s.position.set(b.x, b.y - b.lift)
      s.zIndex = b.state === 'fly' ? 1e6 : b.y
      s.scale.x = sx * -b.dir
      s.rotation = b.dir * peckTilt(b)
      s.alpha = b.alpha
    }
    if (!reduced) {
      for (const s of swaying) s.s.rotation = s.amp * Math.sin((time / s.period) * Math.PI * 2 + s.phase)
      for (const w of shimmer) {
        w.s.x += (w.speed * dt) / 1000
        if (w.s.x > w.row.to * TILE) w.s.x = w.row.from * TILE
        w.s.alpha = 0.5 * Math.max(0, Math.sin(time / 900 + w.phase))
      }
      for (const m of mists) {
        m.m.x += (m.speed * dt) / 1000
        if (m.m.x > zoneW + 200) m.m.x = -200
        if (m.m.x < -200) m.m.x = zoneW + 200
      }
      for (const h of halos) h.h.alpha = h.base * (0.86 + 0.1 * Math.sin(time / 300 + h.phase) + 0.04 * Math.sin(time / 71 + h.phase))
    }
    if (beacon.visible) {
      if (!reduced) beacon.scale.set(1 + 0.1 * Math.sin(time / 300))
      busy = busy || !reduced
    }
    for (const m of propMarks.values()) m.position.y = m.baseY + (reduced ? 0 : Math.sin(time / 380) * 2.5)
    if (marker.visible) {
      markerT += dt
      marker.scale.set(reduced ? 1 : 1 + 0.12 * Math.sin(markerT / 160))
    }

    // Camera.
    const target = cameraTarget()
    const jump = reduced
    cam.x = follow(cam.x, target.x, dt, jump)
    cam.y = follow(cam.y, target.y, dt, jump)
    if (Math.abs(cam.x - target.x) > 0.3 || Math.abs(cam.y - target.y) > 0.3) busy = true
    placeWorld()

    // Particles around the view.
    if (parts.length) {
      const vx = cam.x - target.vw / 2 - 20
      const vy = cam.y - target.vh / 2 - 20
      const vw = target.vw + 40
      const vh = target.vh + 40
      for (const p of parts) {
        p.y += (p.vy * dt) / 1000 / vh
        if (p.y > 1) p.y -= 1
        if (p.y < 0) p.y += 1
        const swayX = Math.sin(time / 1400 + p.phase) * p.sway
        p.s.x = vx + ((p.x * vw + swayX + 10 * vw) % vw)
        p.s.y = vy + p.y * vh
        if (p.kind === 'petal' || p.kind === 'leaf') p.s.rotation = time / 900 * p.spin + p.phase
        if (p.kind === 'firefly') p.s.alpha = 0.25 + 0.75 * Math.max(0, Math.sin(time / 700 + p.phase * 3))
        if (p.kind === 'mote') p.s.alpha = 0.5 + 0.3 * Math.sin(time / 1100 + p.phase)
      }
    }

    // At rest (nothing walks, turns, glides or reacts) only the slow ambience moves: 30 frames a second are
    // enough for it (20 in economy mode), and half the work on a phone. Any movement lifts the cap at once.
    const resting = !busy && !held && !moving
    restFor = resting ? restFor + dt : 0
    const cap = !reduced && restFor > 400 ? (economy ? 20 : 30) : 0
    if (app.ticker.maxFPS !== cap) app.ticker.maxFPS = cap

    // Economy mode, watched only after the first seconds (textures are still being uploaded then) and only while
    // the frame rate is not capped on purpose.
    if (cap === 0 && time > 2500 && watch.frame(dt) && !economy) {
      economy = true
      app.renderer.resize(app.screen.width, app.screen.height, 1)
      buildParticles()
      for (const h of halos) h.base = h.base * 0.9
    }
    if (reduced && !busy && !held) sleep()
  }
  app.ticker.add(update)
  // The main thread's work per frame (our update and PixiJS's render), for the measures.
  const work = []
  let workStart = 0
  app.ticker.add(() => (workStart = performance.now()), null, UPDATE_PRIORITY.HIGH)
  app.ticker.add(() => {
    work.push(performance.now() - workStart)
    if (work.length > 240) work.shift()
  }, null, UPDATE_PRIORITY.UTILITY)

  let awake = false
  function wake() {
    if (document.visibilityState === 'hidden' || destroyed) return
    restFor = 0
    app.ticker.maxFPS = 0
    if (!awake) {
      awake = true
      lastFrameAt = performance.now()
      app.ticker.start()
    }
  }
  function sleep() {
    if (awake) {
      awake = false
      app.ticker.stop()
      app.render()
    }
  }
  const onVisibility = () => (document.visibilityState === 'hidden' ? sleep() : wake())
  document.addEventListener('visibilitychange', onVisibility)
  app.renderer.on('resize', () => {
    zoom = zoomFor(zoomLevel, app.screen.width, app.screen.height, zoneW, zoneH)
    placeWorld()
    wake()
  })
  app.render()
  wake()

  // ---------------------------------------------------------------- what the screen can ask
  return {
    renderer: app.renderer.name,
    goTo,
    step,
    interactNearby,
    hold(dir) {
      held = dir
      if (dir) step(...dir)
    },
    setZoom(level) {
      zoomLevel = level
      zoom = zoomFor(level, app.screen.width, app.screen.height, zoneW, zoneH)
      wake()
      return zoom
    },
    setInput(on) {
      inputOn = on
      if (!on) held = null
    },
    setInset(px) {
      inset = px
      wake()
    },
    tile: () => [...tile],
    zoneId: zone.id,
    facing: () => facing,
    react(npcId, kind) {
      const n = npcs.find((x) => x.npc === npcId)
      if (!n) return
      n.react = { kind, t: 0, ms: kind === 'again' ? 900 : 700 }
      wake()
    },
    // The ring where a `go` step leads ({x, y} of the zone), or none.
    beacon(at) {
      beacon.visible = Boolean(at)
      if (at) beacon.position.set(at.x * TILE + TILE / 2, at.y * TILE + TILE / 2)
      wake()
    },
    // The "!" over a prop that opens a step (the stall, the sign).
    markProp(propId, on) {
      const found = propsById.get(propId)
      const had = propMarks.get(propId)
      if (on && !had && found) {
        const meta = art[found.prop.art]
        const g = new Graphics().roundRect(-7, -11, 14, 20, 7).fill({ color: 0xfffaf0 }).stroke({ width: 1.6, color: INK })
        g.rect(-1.5, -7, 3, 8).fill({ color: 0xc63a22 }).circle(0, 4.5, 1.8).fill({ color: 0xc63a22 })
        const baseY = found.prop.y * TILE + TILE - (meta?.anchor?.[1] ?? 40) - 12
        g.position.set(found.prop.x * TILE + TILE / 2, baseY)
        g.baseY = baseY
        fxLayer.addChild(g)
        propMarks.set(propId, g)
      } else if (!on && had) {
        had.destroy()
        propMarks.delete(propId)
      }
      wake()
    },
    // The "!" over an inhabitant who has something to say.
    mark(npcId, on) {
      const n = npcs.find((x) => x.npc === npcId)
      if (!n) return
      if (on && !n.mark) {
        const g = new Graphics().roundRect(-7, -11, 14, 20, 7).fill({ color: 0xfffaf0 }).stroke({ width: 1.6, color: INK })
        g.rect(-1.5, -7, 3, 8).fill({ color: 0xc63a22 }).circle(0, 4.5, 1.8).fill({ color: 0xc63a22 })
        g.position.set(n.x * TILE + TILE / 2 + 10, n.y * TILE + TILE - 60)
        fxLayer.addChild(g)
        n.mark = g
      } else if (!on && n.mark) {
        n.mark.destroy()
        n.mark = null
      }
      wake()
    },
    // A short speech bubble over an inhabitant (decorative: the same words are in the page for screen readers).
    say(npcId, text, ms = 4200) {
      const n = npcs.find((x) => x.npc === npcId)
      if (!n) return
      n.bubble?.g.destroy({ children: true })
      const g = new Container()
      const label = new Text({
        text,
        style: { fontFamily: '"Zen Kaku Gothic New", "Hiragino Sans", "Noto Sans JP", sans-serif', fontSize: 13, fontWeight: '700', fill: INK },
        resolution: Math.max(2, res * zoom),
      })
      label.anchor.set(0.5)
      const w = label.width + 16
      const bg = new Graphics()
        .roundRect(-w / 2, -13, w, 26, 10)
        .fill({ color: 0xfffaf0 })
        .stroke({ width: 1.6, color: INK })
        .poly([-5, 12, 5, 12, 0, 19])
        .fill({ color: 0xfffaf0 })
      g.addChild(bg, label)
      g.position.set(n.x * TILE + TILE / 2, n.y * TILE + TILE - 72)
      fxLayer.addChild(g)
      n.bubble = { g, t: 0, ms }
      wake()
    },
    stats() {
      const sorted = [...frameTimes].sort((a, b) => a - b)
      const avg = frameTimes.reduce((a, b) => a + b, 0) / Math.max(1, frameTimes.length)
      const workAvg = work.reduce((a, b) => a + b, 0) / Math.max(1, work.length)
      return { renderer: app.renderer.name, fps: watch.fps, avgMs: avg, workMs: workAvg, p95Ms: sorted[Math.floor(sorted.length * 0.95)] ?? 0, economy, resolution: app.renderer.resolution, texRes }
    },
    destroy() {
      destroyed = true
      document.removeEventListener('visibilitychange', onVisibility)
      canvas.removeEventListener('pointerdown', onDown)
      canvas.removeEventListener('pointerup', onUp)
      app.ticker.stop()
      app.destroy({ removeView: true, releaseGlobalResources: true }, { children: true })
      Assets.unload(sources.map((s) => s.alias)).catch(() => {})
      playerOpen.destroy(true)
      playerClosed.destroy(true)
      for (const texture of made) if (!texture.destroyed) texture.destroy(true)
      made.length = 0
    },
  }
}
