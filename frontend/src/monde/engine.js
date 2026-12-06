// Le monde: the PixiJS engine. The only module that imports pixi.js, so PixiJS lives in the world's own chunk.
// It draws the zone (ground, props sorted by depth, the avatar, Kon), lights it for the hour, moves the season's
// particles, and walks the avatar (A* in map.js, hops in motion.js). Every text, choice and button stays in React
// over the canvas (screens/Monde.jsx). WebGL2 first, the Canvas renderer when WebGL is not there.
// Design: docs/superpowers/specs/2026-12-05-monde.md, sections 4, 10 and 12.
import { Application, Assets, Container, Graphics, Sprite, Text, Texture, UPDATE_PRIORITY } from 'pixi.js'
import { avatarCanvases } from './avatar.js'
import { paintBackdrop } from './backdrop.js'
import { EMOTES, EMOTE_MS, emotePop, emoteUrl } from './emotes.js'
import { JUMP_TILES, catchUpSpeed, diffTravellers, tagSlots } from './presence.js'
import { BIRD_DAYPARTS, birdSpots, birdStep, peckTilt } from './birds.js'
import { TILE, approach, buildGrid, facingToward, findPath, isNextTo, isWalkable, nearestWalkable, smoothPath, tileAt } from './map.js'
import { check as checkLayout, tilesOf } from './house.js'
import { LISIERE_DIM, LISIERE_MARGIN, LISIERE_TILE, SPEED, TURN_MS, atlasScale, clampCamera, dimColor, follow, lisiereWanted, outsideZone, groundResolution, hop, light, makeFpsWatch, particles as particleSpec, roomCamera, roomLight, roomZoom, seeded, sky, steam as steamAt, zoomFor } from './motion.js'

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
  if (kind === 'rain')
    return canvasTexture(4, 24, (ctx) => {
      const g = ctx.createLinearGradient(0, 0, 0, 24)
      g.addColorStop(0, 'rgba(255,255,255,0)')
      g.addColorStop(1, 'rgba(255,255,255,.9)')
      ctx.fillStyle = g
      ctx.fillRect(1, 0, 2, 24)
    }, made)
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
  // PR 5: Kon as the retained words made him ({tails, bell, gold, shadow}) and the village's weather of the day.
  const konLook = options.kon ?? null
  const weather = options.weather ?? 'clair'
  const grid = buildGrid(zone)
  const baseWalk = grid.walk.slice() // the room's own walls and floor, before its furniture blocks tiles
  const zoneW = grid.w * TILE
  const zoneH = grid.h * TILE
  // A room (your house, PR 3): drawn from a WebP atlas, shown whole, lit more softly than outdoors.
  const isRoom = Boolean(zone.room && zone.atlas)
  const lit = isRoom ? roomLight(daypart) : light(daypart)
  const res = renderResolution()
  let zoomLevel = 'proche'
  let inset = 0 // px of the screen's bottom covered by a sheet
  const zoomNow = (w, h) => (isRoom ? roomZoom(w, h, inset, zoneW, zoneH) : zoomFor(zoomLevel, w, h, zoneW, zoneH))
  let zoom = zoomNow(host.clientWidth || 390, host.clientHeight || 700)
  const texRes = Math.min(3, Math.max(1, Math.ceil(res * zoom * 2) / 2))

  let destroyed = false
  const made = [] // textures this engine painted or generated, freed by destroy()
  const app = new Application()
  await app.init({
    resizeTo: host,
    preference: forceCanvas ? ['canvas'] : ['webgl', 'canvas'],
    background: zone.room ? sky(daypart).stops[1] : '#22352b',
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
  const atlasAlias = isRoom ? `atlas:${zone.atlas}@${atlasScale(texRes)}` : null
  const sources = isRoom
    ? [{ alias: atlasAlias, src: `${BASE}${zone.atlas}@${atlasScale(texRes)}x.json` }]
    : [{ alias: `ground:${zone.id}:${season}`, src: `${BASE}${zone.id}-sol-${season}.svg`, data: { resolution: groundRes } }]
  sources.push(...propArts.map((a) => ({ alias: `art:${a}`, src: artFile(a, art[a], season), data: { resolution: texRes } })))
  for (const id of npcArts) {
    const meta = art[id]
    if (!meta) continue
    sources.push({ alias: `npc:${id}`, src: `${BASE}${id}.svg`, data: { resolution: texRes * 1.5 } })
    if (meta.parts?.tail) sources.push({ alias: `npc:${id}:tail`, src: `${BASE}${meta.parts.tail}.svg`, data: { resolution: texRes * 1.5 } })
    if (meta.parts?.blink) sources.push({ alias: `npc:${id}:blink`, src: `${BASE}${meta.parts.blink}.svg`, data: { resolution: texRes * 1.5 } })
    if (meta.parts?.gold && id === 'kon' && konLook?.gold) sources.push({ alias: `npc:${id}:gold`, src: `${BASE}${meta.parts.gold}.svg`, data: { resolution: texRes * 1.5 } })
  }
  const [textures, avatar] = await Promise.all([
    Assets.load(sources),
    avatarCanvases(start.avatar ?? {}, (texRes * 1.5 * 40) / 200),
  ])
  const tex = (alias) => textures[alias] ?? Texture.EMPTY
  const sheet = atlasAlias ? textures[atlasAlias] : null
  const frame = (name) => sheet?.textures?.[name] ?? null

  // ---------------------------------------------------------------- scene
  const world = new Container()
  const behindLayer = new Container() // what the window shows, under the room's wall
  const groundLayer = new Container()
  const shadowLayer = new Container()
  const actors = new Container({ sortableChildren: true })
  const glowLayer = new Container()
  const fxLayer = new Container()
  const outsideLayer = new Container() // a room's surroundings: the garden, the neighbours, the season falling
  const lisiereLayer = new Container() // an outdoor zone's surroundings on a wide screen: the wood beyond the map
  world.addChild(lisiereLayer, outsideLayer, behindLayer, groundLayer, shadowLayer, actors, glowLayer, fxLayer)
  app.stage.addChild(world)

  // A room (your house) stands in the village: the sky of the hour fills the screen behind it (stars and the moon at
  // night), and around the diorama lie the garden, the neighbours' roofs and the shrine's hill (backdrop.js).
  let skyBack = null
  if (isRoom) {
    const s = sky(daypart)
    skyBack = new Sprite(canvasTexture(8, 256, (ctx, w, h) => {
      const g = ctx.createLinearGradient(0, 0, 0, h)
      g.addColorStop(0, s.stops[0])
      g.addColorStop(1, s.stops[1])
      ctx.fillStyle = g
      ctx.fillRect(0, 0, w, h)
    }, made))
    app.stage.addChildAt(skyBack, 0)
    if (s.stars) {
      const starTex = canvasTexture(256, 256, (ctx, w, h) => {
        const r = seeded(23)
        ctx.fillStyle = '#fff8dc'
        for (let i = 0; i < 46; i += 1) {
          const size = r() < 0.15 ? 2 : 1
          ctx.globalAlpha = 0.5 + r() * 0.5
          ctx.fillRect(Math.floor(r() * w), Math.floor(r() * h), size, size)
        }
      }, made)
      const stars = new Sprite(starTex)
      stars.label = 'stars'
      app.stage.addChildAt(stars, 1)
      skyBack.stars = stars
    }
    const back = paintBackdrop({ Container, Graphics }, { zoneW, zoneH, season, daypart, exitX: zone.exits?.[0]?.x ?? 1, tile: TILE })
    const outdoor = light(daypart)
    for (const child of back.container.children) child.tint = outdoor.scene
    outsideLayer.addChild(back.container)
    if (s.stars) {
      const moon = new Graphics().circle(0, 0, 13).fill({ color: 0xfff3c8 }).circle(6, -4, 11).fill({ color: s.stops[0] })
      moon.position.set(zoneW * 0.8, -150)
      outsideLayer.addChildAt(moon, 0)
    } else {
      for (const [cx, cy, w] of [[zoneW * 0.22, -150, 70], [zoneW * 0.78, -190, 54]]) {
        const cloud = new Graphics().ellipse(0, 0, w / 2, 9).fill({ color: 0xffffff, alpha: 0.85 }).ellipse(-w / 6, -7, w / 4, 9).ellipse(w / 7, -9, w / 5, 10).fill({ color: 0xffffff, alpha: 0.85 })
        cloud.position.set(cx, cy)
        cloud.tint = outdoor.scene
        outsideLayer.addChildAt(cloud, 0)
      }
    }
    outsideLayer.lights = back.lights
  }

  const ground = new Sprite(isRoom ? frame('room') ?? Texture.EMPTY : tex(`ground:${zone.id}:${season}`))
  ground.width = zoneW
  ground.height = zoneH
  ground.tint = lit.scene
  groundLayer.addChild(ground)

  // La lisière: on a screen in landscape the view is wider than the zone (or shows past its bottom under a sheet).
  // Around it lies the wood beyond the map (tools/art/monde/lisiere.py, one seamless tile per season), darker than
  // the zone and lit by the same hour, under the zone's paper shadow and ink rim: scenery, never walked (a touch there
  // goes nowhere). Its tiles are plain sprites laid on the world's grid of 256 px over the view (batched in one draw;
  // a TilingSprite would add 5 KB of shaders to the engine), loaded only when wanted: a phone in portrait never
  // fetches it.
  let lisiere = null // { texture, tiles: Container, tint }
  let lisiereAlias = null
  let lisiereAsked = false
  function wantLisiere() {
    if (lisiere || lisiereAsked || destroyed || !lisiereWanted(app.screen.width, app.screen.height, isRoom)) return
    lisiereAsked = true
    const alias = `lisiere:${season}`
    Assets.load({ alias, src: `${BASE}lisiere-${season}.svg`, data: { resolution: Math.min(2, texRes) } })
      .then((texture) => {
        if (destroyed) {
          Assets.unload(alias).catch(() => {}) // left while it loaded: nothing else holds it
          return
        }
        lisiereAlias = alias
        const tiles = new Container()
        // The zone lifted like a sheet of paper over the wood: a soft shadow falling down-right, then an ink rim.
        const edge = new Graphics()
        for (let i = 0; i < 4; i += 1) {
          const g = 4 + i * 7
          edge.roundRect(3 - g / 2, 5 - g / 2, zoneW + g, zoneH + g, 4 + g / 2).fill({ color: INK, alpha: 0.13 })
        }
        edge.rect(-1.5, -1.5, zoneW + 3, zoneH + 3).stroke({ width: 3, color: INK })
        lisiereLayer.addChild(tiles, edge)
        lisiere = { texture, tiles, tint: dimColor(lit.scene, LISIERE_DIM) }
        placeWorld()
        wake()
      })
      .catch(() => {}) // without it the sides keep the flat ground colour, as before
  }

  // The wood's tiles over the view: one sprite per grid cell it touches, outside the zone only, re-laid only when the
  // view enters other cells (four numbers compared: nothing allocated on a frame where the camera moves). Hidden while
  // the screen is in portrait (a tablet turned back): its sprites and texture wait for the next landscape.
  const laid = [NaN, NaN, NaN, NaN]
  function layLisiere() {
    const shown = lisiereWanted(app.screen.width, app.screen.height, isRoom)
    lisiereLayer.visible = shown
    if (!shown) return
    const vw = app.screen.width / zoom
    const vh = app.screen.height / zoom
    const m = LISIERE_MARGIN
    const x0 = Math.floor((cam.x - vw / 2 - m) / LISIERE_TILE)
    const y0 = Math.floor((cam.y - vh / 2 - m) / LISIERE_TILE)
    const x1 = Math.floor((cam.x + vw / 2 + m) / LISIERE_TILE)
    const y1 = Math.floor((cam.y + vh / 2 + m) / LISIERE_TILE)
    if (x0 === laid[0] && y0 === laid[1] && x1 === laid[2] && y1 === laid[3]) return
    laid[0] = x0
    laid[1] = y0
    laid[2] = x1
    laid[3] = y1
    const { tiles, texture, tint } = lisiere
    let n = 0
    for (let ty = y0; ty <= y1; ty += 1) {
      for (let tx = x0; tx <= x1; tx += 1) {
        const inside = tx * LISIERE_TILE >= 0 && ty * LISIERE_TILE >= 0 && (tx + 1) * LISIERE_TILE <= zoneW && (ty + 1) * LISIERE_TILE <= zoneH
        if (inside) continue // under the zone's ground: never seen
        let sprite = tiles.children[n]
        if (!sprite) {
          sprite = new Sprite(texture)
          sprite.tint = tint
          sprite.width = LISIERE_TILE
          sprite.height = LISIERE_TILE
          tiles.addChild(sprite)
        }
        sprite.visible = true
        sprite.position.set(tx * LISIERE_TILE, ty * LISIERE_TILE)
        n += 1
      }
    }
    for (let i = n; i < tiles.children.length; i += 1) tiles.children[i].visible = false
  }

  // A room is a cut-away paper diorama: the copper roof above it, the stone footing under it, on dark wood.
  if (isRoom) {
    const roof = new Graphics()
      .poly([-18, 2, zoneW / 2, -58, zoneW + 18, 2, zoneW + 18, 10, -18, 10])
      .fill({ color: 0x3f8f80 })
      .stroke({ width: 2.5, color: INK })
      .poly([-6, 0, zoneW / 2, -50, zoneW + 6, 0])
      .stroke({ width: 3, color: 0x6fb8a6, alpha: 0.8 })
      .rect(-10, zoneH, zoneW + 20, 14)
      .fill({ color: 0x8f877a })
      .stroke({ width: 2.5, color: INK })
      .rect(-6, -2, 6, zoneH + 4)
      .fill({ color: 0x3f281b })
      .rect(zoneW, -2, 6, zoneH + 4)
      .fill({ color: 0x3f281b })
    roof.tint = lit.scene
    for (let x = 8; x < zoneW; x += 22) roof.moveTo(x, zoneH + 2).lineTo(x + 6, zoneH + 12)
    roof.stroke({ width: 1, color: 0x6b645a })
    behindLayer.addChild(roof)
  }

  // The window: the sky of the hour (painted here: stars and a moon at night), the season's view, and the light it
  // lets fall on the floor (a warm shaft by day, a pale one at night).
  const roomMeta = isRoom ? art[`room:${zone.id}`] : null
  if (roomMeta?.window) {
    const [wx, wy, ww, wh] = roomMeta.window
    const s = sky(daypart)
    const skyTex = canvasTexture(64, 64, (ctx, w, h) => {
      const g = ctx.createLinearGradient(0, 0, 0, h)
      g.addColorStop(0, s.stops[0])
      g.addColorStop(1, s.stops[1])
      ctx.fillStyle = g
      ctx.fillRect(0, 0, w, h)
      if (s.stars) {
        const r = seeded(11)
        ctx.fillStyle = '#fff8dc'
        for (let i = 0; i < 14; i += 1) ctx.fillRect(Math.floor(r() * w), Math.floor(r() * h * 0.6), 1, 1)
        ctx.beginPath()
        ctx.arc(w * 0.72, h * 0.22, 6, 0, Math.PI * 2)
        ctx.fill()
        ctx.fillStyle = s.stops[0]
        ctx.beginPath()
        ctx.arc(w * 0.72 + 3, h * 0.22 - 2, 5, 0, Math.PI * 2)
        ctx.fill()
      }
    }, made)
    const skySprite = new Sprite(skyTex)
    skySprite.position.set(wx, wy)
    skySprite.width = ww
    skySprite.height = wh
    behindLayer.addChild(skySprite)
    const view = frame(`fenetre-${season}`)
    if (view) {
      const v = new Sprite(view)
      v.position.set(wx, wy)
      v.width = ww
      v.height = wh
      v.tint = lit.scene
      behindLayer.addChild(v)
    }
    const shaft = new Graphics()
      .poly([wx, wy + wh + 4, wx + ww, wy + wh + 4, wx + ww - 26, wy + wh + 104, wx - 62, wy + wh + 104])
      .fill({ color: lit.shaft, alpha: 1 })
    shaft.alpha = lit.shaftAlpha
    shaft.blendMode = 'add'
    groundLayer.addChild(shaft)
  }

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
  const outsideHalos = []
  for (const [lx, ly, r] of outsideLayer.lights ?? []) {
    const h = new Sprite(haloTex)
    h.anchor.set(0.5)
    h.blendMode = 'add'
    h.position.set(lx, ly)
    h.width = h.height = r * 2
    h.alpha = 0.75
    outsideLayer.addChild(h)
    outsideHalos.push({ h, phase: lx / 40, base: 0.75 })
  }
  const occluders = []
  const halos = []
  const propsById = new Map()
  const watchers = [] // the stone foxes that turn toward you at night (a secret)
  for (const p of zone.props) {
    const meta = art[p.art]
    if (!meta) continue
    const s = new Sprite(tex(`art:${p.art}`))
    s.width = meta.w * (p.scale ?? 1)
    s.height = meta.h * (p.scale ?? 1)
    s.anchor.set(meta.anchor[0] / meta.w, meta.anchor[1] / meta.h)
    const wx = p.x * TILE + TILE / 2
    const wy = p.y * TILE + TILE
    s.position.set(wx, wy)
    if (p.flip) s.scale.x *= -1
    s.zIndex = wy
    s.tint = lit.scene
    actors.addChild(s)
    const own = []
    propsById.set(p.id, { prop: p, sprite: s, halos: own })
    if (p.watch) watchers.push({ s, x: wx, sx: s.scale.x })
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
      // A district's garland stays dark until GET /api/map says how many of its lanterns are lit.
      const base = p.district ? 0 : lit.halo
      h.alpha = base
      h.visible = base > 0
      glowLayer.addChild(h)
      const halo = { h, phase: rnd() * 6, base }
      halos.push(halo)
      own.push(halo)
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
    // Kon's extra tails (250, 500, 1000 retained words): the same tail, fanned behind the first.
    const extraTails = []
    if (tail && n.npc === 'kon' && konLook?.tails > 1) {
      for (let k = 1; k < konLook.tails; k += 1) {
        const t2 = new Sprite(tail.texture)
        t2.width = meta.w
        t2.height = meta.h
        t2.anchor.copyFrom(tail.anchor)
        t2.position.copyFrom(tail.position)
        t2.tint = lit.actors
        const off = (k % 2 ? -1 : 1) * 0.36 * Math.ceil(k / 2)
        t2.rotation = off
        c.addChildAt(t2, 0)
        extraTails.push({ s: t2, off })
      }
    }
    const body = new Sprite(tex(`npc:${n.npc}`))
    body.width = meta.w
    body.height = meta.h
    body.anchor.set(meta.anchor[0] / meta.w, meta.anchor[1] / meta.h)
    body.tint = lit.actors
    c.addChild(body)
    if (n.npc === 'kon' && konLook) {
      if (konLook.gold && textures['npc:kon:gold']) {
        const gold = new Sprite(textures['npc:kon:gold'])
        gold.width = meta.w
        gold.height = meta.h
        gold.anchor.copyFrom(body.anchor)
        c.addChild(gold)
      }
      if (konLook.bell && meta.parts?.bell) {
        const b = new Sprite(haloTex)
        b.anchor.set(0.5)
        b.blendMode = 'add'
        b.width = b.height = 16
        b.alpha = 0.75
        b.position.set(meta.parts.bell[0] - meta.anchor[0], meta.parts.bell[1] - meta.anchor[1])
        c.addChild(b)
        halos.push({ h: b, phase: 1, base: 0.75 })
      }
      // His shadow with two tails (200): two tails' shadows lying on the ground behind him.
      if (konLook.shadow && tail) {
        for (const off of [-0.5, 0.35]) {
          const sh = new Sprite(tail.texture)
          sh.anchor.copyFrom(tail.anchor)
          sh.width = meta.w
          sh.height = meta.h * 0.42
          sh.scale.y *= -1
          sh.rotation = off
          sh.tint = INK
          sh.alpha = 0.16
          sh.position.set(wx + (n.facing === 'e' ? -1 : 1) * 2, wy - 1)
          if (n.facing === 'e') sh.scale.x *= -1
          shadowLayer.addChild(sh)
        }
      }
    }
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
    npcs.push({ ...n, c, body, tail, extraTails, baseSY: body.scale.y, open: body.texture, blink: textures[`npc:${n.npc}:blink`] ?? null, nextBlink: 1500 + rnd() * 3000, react: null, mark: null, bubble: null })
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
  // The mist (霧, PR 5) over the areas the retained words have not opened yet: a veil of paper white and soft
  // clouds drifting on it, above everything in the area (one sees the shapes, never the details), never a padlock.
  const fogAreas = zone.fog ?? []
  const fogClouds = []
  if (fogAreas.length) {
    const cloudTex = canvasTexture(128, 64, radial([[0, 'rgba(250,247,240,.95)'], [0.6, 'rgba(250,247,240,.7)'], [1, 'rgba(250,247,240,0)']]), made)
    const fr = seeded(31)
    for (const a of fogAreas) {
      const x0 = a.x * TILE
      const y0 = a.y * TILE
      const veil = new Graphics().roundRect(x0 - 6, y0 - 10, a.w * TILE + 12, a.h * TILE + 16, 22).fill({ color: 0xf6f1e6, alpha: 0.8 })
      veil.tint = lit.scene
      fxLayer.addChild(veil)
      const n = Math.min(22, Math.max(3, Math.round((a.w * a.h) / 10)))
      for (let i = 0; i < n; i += 1) {
        const c = new Sprite(cloudTex)
        c.anchor.set(0.5)
        c.width = 110 + fr() * 90
        c.height = 46 + fr() * 30
        c.position.set(x0 + fr() * a.w * TILE, y0 + fr() * a.h * TILE)
        c.alpha = 0.55 + fr() * 0.35
        c.tint = lit.scene
        fxLayer.addChild(c)
        fogClouds.push({ c, a, speed: (reduced ? 0 : 3 + fr() * 4) * (i % 2 ? 1 : -1) })
      }
    }
  }
  const fogAt = (x, y) => fogAreas.find((a) => x >= a.x && x < a.x + a.w && y >= a.y && y < a.y + a.h) ?? null

  const vignetteTex = canvasTexture(256, 256, radial([[0.45, 'rgba(15,24,48,0)'], [1, 'rgba(15,24,48,1)']]), made)
  const vignette = new Sprite(vignetteTex)
  vignette.alpha = lit.vignette
  app.stage.addChild(vignette)

  // The season's particles, in world space, kept around the view.
  let economy = false
  const parts = []
  const partLayer = new Container()
  // In a room the season falls outside only: behind the diorama, over the garden and the sky (half as many).
  if (isRoom) world.addChildAt(partLayer, 1)
  else fxLayer.addChild(partLayer)
  function buildParticles() {
    partLayer.removeChildren().forEach((c) => c.destroy())
    parts.length = 0
    if (zone.ambience?.particles === 'none' && !isRoom) return
    const spec = particleSpec(season, daypart, { reduced, economy: economy || isRoom, weather: isRoom ? 'clair' : weather })
    if (!spec.count) return
    const ptex = particleTexture(spec.kind, made)
    for (let i = 0; i < spec.count; i += 1) {
      const s = new Sprite(ptex)
      s.anchor.set(0.5)
      s.tint = spec.colors[i % spec.colors.length]
      if (spec.kind === 'rain') {
        s.width = 1.4
        s.height = 12 + rnd() * 8
        s.alpha = 0.55
        partLayer.addChild(s)
        parts.push({ s, kind: spec.kind, x: rnd(), y: rnd(), vy: spec.fall[0] + rnd() * (spec.fall[1] - spec.fall[0]), sway: 0, phase: rnd() * 6, spin: 0 })
        continue
      }
      const size = spec.kind === 'snow' ? 2 + rnd() * 3 : spec.kind === 'firefly' ? 7 + rnd() * 6 : spec.kind === 'mote' ? 4 + rnd() * 3 : 6 + rnd() * 3
      s.width = s.height = size
      if (spec.kind === 'firefly' || spec.kind === 'mote') s.blendMode = 'add'
      partLayer.addChild(s)
      parts.push({ s, kind: spec.kind, x: rnd(), y: rnd(), vy: spec.fall[0] + rnd() * (spec.fall[1] - spec.fall[0]), sway: spec.sway * (0.5 + rnd()), phase: rnd() * 6, spin: (rnd() - 0.5) * 2 })
    }
  }
  buildParticles()

  // ---------------------------------------------------------------- the house's pieces (PR 3)
  // The learner's furniture, drawn from the atlas: floor pieces block the tiles they stand on, table objects lie on
  // their table, a small piece tucked under a desk shows between its legs, wall objects hang behind everything.
  let pieces = [] // [{id, item, x, y, rot}] placed
  let catalogue = {} // items of the content
  const pieceViews = new Map() // id -> {sprite, rect, piece}
  const pieceFx = [] // halos and wisps of steam of the pieces, rebuilt with them
  const wispTex = isRoom ? canvasTexture(24, 24, radial([[0, 'rgba(255,255,255,.95)'], [0.5, 'rgba(255,255,255,.45)'], [1, 'rgba(255,255,255,0)']]), made) : null
  const pieceLayer = new Container({ sortableChildren: true })
  actors.addChild(pieceLayer)
  pieceLayer.zIndex = 0
  const markLayer = new Graphics() // the grid while editing, the footprint of the ghost, the chalk
  shadowLayer.addChild(markLayer)
  let ghostView = null
  let editing = false
  let chalkHint = null
  let ghostSpec = null
  let selectedId = null

  function pieceArt(item, rot) {
    const side = rot % 2 === 1 && art[`obj:${item.art}-cote`] ? `obj:${item.art}-cote` : `obj:${item.art}`
    const name = art[side] && frame(side) ? side : 'obj:furoshiki'
    return { name, meta: art[name] ?? { w: 24, h: 24, anchor: [12, 22], top: 0 }, flip: rot === 3 }
  }

  // Where a piece stands in the world: its anchor, its depth, and the rectangle a finger may touch.
  function placeOf(piece, item, layout) {
    const { name, meta, flip } = pieceArt(item, piece.rot ?? 0)
    const ts = tilesOf(piece, item)
    const xs = ts.map((t) => t[0])
    const ys = ts.map((t) => t[1])
    const cx = ((Math.min(...xs) + Math.max(...xs) + 1) / 2) * TILE
    const bottom = (Math.max(...ys) + 1) * TILE
    let x = cx
    let y = bottom - 3
    let z = bottom
    if (item.place === 'wall') {
      y = ((Math.min(...ys) + Math.max(...ys) + 1) / 2) * TILE
      z = -10000 + y
    } else if (item.place === 'table') {
      const host = layout?.support?.[piece.id]
      const hostPiece = pieces.find((p) => p.id === host)
      const hostItem = hostPiece ? catalogue[hostPiece.item] : null
      const top = hostItem ? pieceArt(hostItem, hostPiece.rot ?? 0).meta.top ?? 0 : 0
      const hb = hostPiece ? (Math.max(...tilesOf(hostPiece, hostItem).map((t) => t[1])) + 1) * TILE : bottom
      y = bottom - 10 - top
      z = hb + 1 + (ts[0][0] % 4) * 0.01
    } else if (layout?.tucked?.[piece.id]) {
      const hostPiece = pieces.find((p) => p.id === layout.tucked[piece.id])
      z = hostPiece ? (Math.max(...tilesOf(hostPiece, catalogue[hostPiece.item]).map((t) => t[1])) + 1) * TILE - 0.5 : bottom
      y = bottom - 7
    }
    const [ax, ay] = meta.anchor
    const left = flip ? x - (meta.w - ax) : x - ax
    return { name, meta, flip, x, y, z, rect: { x0: left, x1: left + meta.w, y0: y - ay, y1: y - ay + meta.h } }
  }

  function makeSprite(piece, item, at) {
    const s = new Sprite(frame(at.name) ?? Texture.EMPTY)
    s.width = at.meta.w
    s.height = at.meta.h
    s.anchor.set(at.meta.anchor[0] / at.meta.w, at.meta.anchor[1] / at.meta.h)
    if (at.flip) s.scale.x *= -1
    s.position.set(at.x, at.y)
    s.zIndex = at.z
    s.tint = lit.actors
    return s
  }

  function blockFurniture(layout) {
    grid.walk.set(baseWalk)
    for (const n of zone.npcs ?? []) if (n.x >= 0 && n.y >= 0) grid.walk[n.y * grid.w + n.x] = 0
    for (const p of pieces) {
      const item = catalogue[p.item]
      if (item?.place !== 'floor' || layout?.tucked?.[p.id]) continue
      for (const [x, y] of tilesOf(p, item)) if (x >= 0 && y >= 0 && x < grid.w && y < grid.h) grid.walk[y * grid.w + x] = 0
    }
  }

  function buildPieces() {
    for (const v of pieceViews.values()) v.sprite.destroy()
    pieceViews.clear()
    for (const f of pieceFx) {
      const at = halos.indexOf(f)
      if (at >= 0) halos.splice(at, 1)
      f.h.destroy()
    }
    pieceFx.length = 0
    const layout = checkLayout(zone, catalogue, pieces)
    for (const p of pieces) {
      const item = catalogue[p.item]
      if (!item) continue
      const at = placeOf(p, item, layout.ok ? layout : null)
      const sprite = makeSprite(p, item, at)
      if (p.id === selectedId && editing) sprite.alpha = 0.28
      pieceLayer.addChild(sprite)
      pieceViews.set(p.id, { sprite, rect: at.rect, piece: p, base: { x: at.x, y: at.y, sx: sprite.scale.x, sy: sprite.scale.y }, pop: 0 })
      const [ax, ay] = at.meta.anchor
      for (const [lx, ly, r] of at.meta.lights ?? []) {
        const h = new Sprite(haloTex)
        h.anchor.set(0.5)
        h.blendMode = 'add'
        h.position.set(at.x + (at.flip ? ax - lx : lx - ax), at.y - ay + ly)
        h.width = h.height = r * 2
        h.alpha = lit.halo
        h.visible = lit.halo > 0
        glowLayer.addChild(h)
        const f = { h, phase: rnd() * 6, base: lit.halo }
        halos.push(f)
        pieceFx.push(f)
      }
      if (at.meta.steam && wispTex && !reduced) {
        for (let i = 0; i < 3; i += 1) {
          const w = new Sprite(wispTex)
          w.anchor.set(0.5)
          w.width = w.height = 7
          w.alpha = 0
          glowLayer.addChild(w)
          const f = { h: w, wisp: true, x: at.x - ax + at.meta.steam[0], y: at.y - ay + at.meta.steam[1], phase: i / 3, base: 0 }
          pieceFx.push(f)
        }
      }
    }
    blockFurniture(layout.ok ? layout : null)
    if (!isWalkable(grid, tile[0], tile[1])) {
      const free = nearestWalkable(grid, tile[0], tile[1], 6) ?? spawnTile
      tile = free
      pos.x = free[0] * TILE + TILE / 2
      pos.y = free[1] * TILE + TILE / 2
      path = []
    }
    drawMarks()
    wake()
  }

  function pieceUnder(wx, wy) {
    const hits = [...pieceViews.values()].filter((v) => wx >= v.rect.x0 && wx <= v.rect.x1 && wy >= v.rect.y0 && wy <= v.rect.y1)
    hits.sort((a, b) => b.sprite.zIndex - a.sprite.zIndex)
    return hits[0]?.piece ?? null
  }

  // The grid while editing, the ghost's footprint (green where it fits, red where it does not), the chalk arrow.
  function drawMarks() {
    markLayer.clear()
    if (editing) {
      for (let y = 0; y < grid.h; y += 1) {
        for (let x = 0; x < grid.w; x += 1) {
          const m = zone.legend[zone.ground[y][x]]
          if (m === 'mur' || (zone.walkable ?? []).includes(m)) markLayer.rect(x * TILE + 1, y * TILE + 1, TILE - 2, TILE - 2)
        }
      }
      markLayer.stroke({ width: 1, color: 0xfffaf0, alpha: 0.35 })
    }
    if (ghostSpec) {
      const item = catalogue[ghostSpec.piece.item]
      if (item) {
        for (const [x, y] of tilesOf(ghostSpec.piece, item)) markLayer.roundRect(x * TILE + 2, y * TILE + 2, TILE - 4, TILE - 4, 5)
        markLayer.fill({ color: ghostSpec.ok ? 0x6fbf73 : 0xe0533d, alpha: 0.38 })
        for (const [x, y] of tilesOf(ghostSpec.piece, item)) markLayer.roundRect(x * TILE + 2, y * TILE + 2, TILE - 4, TILE - 4, 5)
        markLayer.stroke({ width: 2, color: ghostSpec.ok ? 0x2f7d3a : 0xb8301c, alpha: 0.9 })
      }
    }
    if (chalkHint?.tiles?.length) {
      const ref = pieces.find((p) => p.id === chalkHint.ref)
      for (const [x, y] of chalkHint.tiles) markLayer.rect(x * TILE + 4, y * TILE + 4, TILE - 8, TILE - 8)
      markLayer.stroke({ width: 2, color: 0xffffff, alpha: 0.85 })
      if (ref) {
        const rt = tilesOf(ref, catalogue[ref.item])
        const c = (ts) => [(ts.reduce((a, t) => a + t[0], 0) / ts.length + 0.5) * TILE, (ts.reduce((a, t) => a + t[1], 0) / ts.length + 0.5) * TILE]
        const [x0, y0] = c(rt)
        const [x1, y1] = c(chalkHint.tiles)
        const a = Math.atan2(y1 - y0, x1 - x0)
        const ex = x1 - Math.cos(a) * 8
        const ey = y1 - Math.sin(a) * 8
        markLayer.moveTo(x0 + Math.cos(a) * 10, y0 + Math.sin(a) * 10).lineTo(ex, ey)
        markLayer.moveTo(ex, ey).lineTo(ex - Math.cos(a - 0.5) * 8, ey - Math.sin(a - 0.5) * 8)
        markLayer.moveTo(ex, ey).lineTo(ex - Math.cos(a + 0.5) * 8, ey - Math.sin(a + 0.5) * 8)
        markLayer.stroke({ width: 3, color: 0xffffff, alpha: 0.92, cap: 'round' })
      }
    }
  }

  function setGhost(spec) {
    ghostView?.destroy()
    ghostView = null
    ghostSpec = spec
    if (spec) {
      const item = catalogue[spec.piece.item]
      if (item) {
        const layout = checkLayout(zone, catalogue, [...pieces.filter((p) => p.id !== spec.piece.id), spec.piece])
        const at = placeOf(spec.piece, item, layout.ok ? layout : { support: supportGuess(spec.piece, item), tucked: {} })
        ghostView = makeSprite(spec.piece, item, at)
        ghostView.alpha = 0.85
        ghostView.zIndex = 1e6
        if (!spec.ok) ghostView.tint = 0xffa898
        pieceLayer.addChild(ghostView)
      }
    }
    drawMarks()
    wake()
  }

  // For a red ghost of a table object, still lift it onto the piece under it, if there is one.
  function supportGuess(piece, item) {
    if (item.place !== 'table') return {}
    const ts = tilesOf(piece, item)
    const host = pieces.find((p) => p.id !== piece.id && (catalogue[p.item]?.top || catalogue[p.item]?.holds) && tilesOf(p, catalogue[p.item]).some((t) => t[0] === ts[0][0] && t[1] === ts[0][1]))
    return host ? { [piece.id]: host.id } : {}
  }

  // ---------------------------------------------------------------- the other travellers (PR 4)
  // Paper cut-outs like you: each with their profile's avatar, hopping along the path A* finds between their two
  // last tiles (faster to catch up, presence.js), turning like a card, breathing and blinking at rest, their public
  // name on a small paper tag at their feet; they drop in on arrival and fade away when they go home. Their emotes,
  // and yours, pop over the head for three seconds. They never block anyone's way.
  const others = new Map() // id -> view
  const looks = new Map() // "character|hex|accessory" -> Promise<{open, closed} | null>
  const emoteTex = new Map() // emote id -> Promise<Texture | null>
  const bubbles = [] // {owner: 'me' | view, sprite, t}
  const avatarScale = (texRes * 1.5 * 40) / 200
  function lookOf(a) {
    const key = `${a?.character ?? 'kon'}|${a?.hex ?? ''}|${a?.accessory ?? ''}`
    if (!looks.has(key)) {
      looks.set(key, avatarCanvases(a ?? {}, avatarScale).then((c) => {
        if (destroyed) return null
        const out = { open: Texture.from(c.open), closed: Texture.from(c.closed) }
        made.push(out.open, out.closed)
        return out
      }).catch(() => null))
    }
    return looks.get(key)
  }
  function emoteTexture(id) {
    if (!emoteTex.has(id)) {
      const url = emoteUrl(id)
      emoteTex.set(id, !url ? Promise.resolve(null) : new Promise((resolve) => {
        const img = new Image()
        img.onload = () => {
          if (destroyed) return resolve(null)
          const t = canvasTexture(96, 96, (ctx) => ctx.drawImage(img, 0, 0, 96, 96), made)
          resolve(t)
        }
        img.onerror = () => resolve(null)
        img.src = url
      }))
    }
    return emoteTex.get(id)
  }
  if (!isRoom) for (const id of EMOTES) emoteTexture(id) // ready before the first one pops

  function nameTag(text) {
    const g = new Container()
    const label = new Text({
      text,
      style: { fontFamily: '"Zen Kaku Gothic New", "Hiragino Sans", "Noto Sans JP", sans-serif', fontSize: 10.5, fontWeight: '700', fill: INK },
      resolution: Math.max(2, res * zoom),
    })
    label.anchor.set(0.5, 0)
    const w = Math.min(96, label.width + 12)
    if (label.width > 84) label.scale.set(84 / label.width)
    const bg = new Graphics().roundRect(-w / 2, -1, w, 16, 6).fill({ color: 0xfffaf0, alpha: 0.92 }).stroke({ width: 1.2, color: INK, alpha: 0.8 })
    g.addChild(bg, label)
    g.tagW = w
    return g
  }

  const tileCenter = ([x, y]) => ({ x: x * TILE + TILE / 2, y: y * TILE + TILE / 2 })
  const flipOf = (f, current) => (f === 'w' ? -1 : f === 'e' ? 1 : current)

  function makeOther(t, fallbackName) {
    const c = new Container()
    const sprite = new Sprite(Texture.EMPTY)
    sprite.anchor.set(0.5, 232 / 240)
    sprite.tint = lit.actors
    sprite.visible = false
    c.addChild(sprite)
    c.alpha = 0
    actors.addChild(c)
    const shadow = new Sprite(shadowTex)
    shadow.anchor.set(0.5)
    shadow.alpha = 0
    shadowLayer.addChild(shadow)
    const tag = nameTag(t.name || fallbackName)
    tag.alpha = 0
    fxLayer.addChild(tag)
    const flip = flipOf(t.facing, 1)
    const v = {
      id: t.id, c, sprite, shadow, tag, tile: [t.x, t.y], goal: [t.x, t.y], pos: tileCenter([t.x, t.y]), path: [], speed: SPEED,
      walked: 0, facing: t.facing ?? 's', flip, flipFrom: flip, flipTarget: flip, flipT: 1, appear: 0, leaving: null, jump: null,
      tex: null, nextBlink: 800 + Math.random() * 3000, blinking: 0, phase: Math.random() * 6, house: Boolean(t.house),
      name: t.name || fallbackName,
    }
    lookOf(t.avatar).then((tex) => {
      if (!tex || v.gone) return
      v.tex = tex
      sprite.texture = tex.open
      sprite.width = 40
      sprite.height = 48
      sprite.visible = true
      wake()
    })
    others.set(t.id, v)
    return v
  }

  function dropOther(v) {
    v.gone = true
    others.delete(v.id)
    v.c.destroy({ children: true })
    v.shadow.destroy()
    v.tag.destroy({ children: true })
    for (let i = bubbles.length - 1; i >= 0; i -= 1) {
      if (bubbles[i].owner === v) {
        bubbles[i].sprite.destroy()
        bubbles.splice(i, 1)
      }
    }
  }

  function setOtherFacing(v, f) {
    const target = flipOf(f, v.flipTarget)
    if (target !== v.flipTarget) {
      v.flipFrom = v.flip
      v.flipTarget = target
      v.flipT = 0
    }
  }

  // Where a neighbour goes next: hop along the way there, or, too far or no way (or under reduced motion), fade out
  // and in where they are now.
  function routeOther(v, t) {
    v.goal = [t.x, t.y]
    v.facing = t.facing ?? v.facing
    const from = tileAt(v.pos.x, v.pos.y)
    const tiles = reduced ? null : findPath(grid, from, v.goal)
    if (!tiles || tiles.length - 1 > JUMP_TILES) {
      v.path = []
      v.jump = { t: 0, to: v.goal }
      return
    }
    const smooth = smoothPath(grid, tiles)
    v.path = smooth.slice(1).map((tl) => ({ ...tileCenter(tl), tile: tl }))
    v.speed = catchUpSpeed(tiles.length - 1)
  }

  function setTravellers(list, fallbackName = '') {
    if (isRoom) return
    const known = new Map()
    for (const [id, v] of others) if (v.leaving === null) known.set(id, { x: v.goal[0], y: v.goal[1] })
    const d = diffTravellers(known, list)
    for (const t of d.arrive) {
      const back = others.get(t.id)
      if (back) {
        back.leaving = null // came back before fading away
        routeOther(back, t)
      } else makeOther(t, fallbackName)
    }
    for (const t of d.move) routeOther(others.get(t.id), t)
    for (const t of d.stay) {
      const v = others.get(t.id)
      v.house = Boolean(t.house)
      if (!v.path.length && !v.jump) setOtherFacing(v, t.facing)
    }
    for (const t of [...d.arrive, ...d.move]) {
      const v = others.get(t.id)
      if (v) v.house = Boolean(t.house)
    }
    for (const id of d.leave) {
      const v = others.get(id)
      if (v && v.leaving === null) v.leaving = 0
    }
    wake()
  }

  function popEmote(ownerId, kind) {
    const owner = ownerId === 'me' ? 'me' : others.get(ownerId)
    if (!owner) return
    emoteTexture(kind).then((tex) => {
      if (!tex || destroyed || (owner !== 'me' && owner.gone)) return
      for (let i = bubbles.length - 1; i >= 0; i -= 1) {
        if (bubbles[i].owner === owner) {
          bubbles[i].sprite.destroy()
          bubbles.splice(i, 1)
        }
      }
      const sprite = new Sprite(tex)
      sprite.anchor.set(0.5, 1)
      sprite.width = sprite.height = 34
      sprite.alpha = 0
      fxLayer.addChild(sprite)
      bubbles.push({ owner, sprite, t: 0, base: sprite.scale.x })
      wake()
    })
  }

  function updateOthers(dt) {
    let busy = false
    for (const v of [...others.values()]) {
      // Arriving: drops in like a paper figure set down; leaving: fades and rises a little, then is gone.
      let alpha = 1
      let lift = 0
      if (v.appear < 500) {
        v.appear += dt
        const k = Math.min(1, v.appear / 500)
        alpha = k
        lift = reduced ? 0 : -16 * (1 - k) * (1 - k)
        busy = true
      }
      if (v.leaving !== null) {
        v.leaving += dt
        const k = Math.min(1, v.leaving / 800)
        alpha = Math.min(alpha, 1 - k)
        lift = reduced ? 0 : -10 * k
        busy = true
        if (k >= 1) {
          dropOther(v)
          continue
        }
      }
      if (v.jump) {
        busy = true
        v.jump.t += dt
        if (v.jump.t < 180) alpha = Math.min(alpha, 1 - v.jump.t / 180)
        else {
          if (!v.jump.moved) {
            v.jump.moved = true
            v.pos = tileCenter(v.jump.to)
            setOtherFacing(v, v.facing)
          }
          alpha = Math.min(alpha, Math.min(1, (v.jump.t - 180) / 180))
          if (v.jump.t >= 360) v.jump = null
        }
      }
      const moving = v.path.length > 0
      if (moving) {
        busy = true
        let budget = (v.speed * TILE * dt) / 1000
        while (budget > 0 && v.path.length) {
          const next = v.path[0]
          const dx = next.x - v.pos.x
          const dy = next.y - v.pos.y
          const dist = Math.hypot(dx, dy)
          if (Math.abs(dx) > 0.5) setOtherFacing(v, dx > 0 ? 'e' : 'w')
          if (dist <= budget) {
            v.pos = { x: next.x, y: next.y }
            v.walked += dist
            budget -= dist
            v.path.shift()
            if (!v.path.length) setOtherFacing(v, v.facing)
          } else {
            v.pos = { x: v.pos.x + (dx / dist) * budget, y: v.pos.y + (dy / dist) * budget }
            v.walked += budget
            budget = 0
          }
        }
      } else v.walked = Math.round(v.walked / 32) * 32
      if (v.flipT < 1) {
        v.flipT = Math.min(1, v.flipT + dt / TURN_MS)
        v.flip = v.flipFrom + (v.flipTarget - v.flipFrom) * v.flipT
        busy = true
      }
      const h = moving && !reduced ? hop(v.walked) : { y: 0, sx: 1, sy: 1, shadow: 1 }
      const breathe = !moving && !reduced ? 1 + 0.018 * Math.sin((time / 3600) * Math.PI * 2 + v.phase) : 1
      const feet = v.pos.y + TILE / 2 - 2
      v.c.position.set(v.pos.x, feet + h.y + lift)
      v.c.scale.set(v.flip * h.sx, h.sy * breathe)
      v.c.zIndex = v.pos.y + TILE / 2
      v.c.alpha = alpha
      v.shadow.position.set(v.pos.x, feet)
      v.shadow.scale.set(h.shadow * (30 / 64), h.shadow * (9 / 24))
      v.shadow.alpha = alpha
      v.feet = feet
      v.tag.position.set(Math.round(v.pos.x), Math.round(feet + 5))
      v.tag.alpha = alpha
      if (v.tex && !reduced) {
        v.nextBlink -= dt
        if (v.nextBlink <= 0 && v.blinking <= 0) {
          v.blinking = 130
          v.sprite.texture = v.tex.closed
        }
        if (v.blinking > 0) {
          v.blinking -= dt
          if (v.blinking <= 0) {
            v.sprite.texture = v.tex.open
            v.nextBlink = 2600 + Math.random() * 4200
          }
        }
      }
    }
    // Name tags never cover another name nor a figure in front (presence.js tagSlots): one row lower, else hidden.
    if (others.size) {
      const figs = []
      for (const v of others.values()) figs.push({ id: v.id, x: v.pos.x, feet: v.feet ?? v.pos.y + TILE / 2 - 2, w: v.tag.tagW ?? 60 })
      const slots = tagSlots(figs, { x: pos.x, feet: me.position.y })
      for (const v of others.values()) {
        const dy = slots.get(v.id)
        v.tag.visible = dy != null
        if (dy) v.tag.y += dy
      }
    }
    // The emotes' paper tags, over their owner's head.
    for (let i = bubbles.length - 1; i >= 0; i -= 1) {
      const b = bubbles[i]
      b.t += dt
      busy = true
      const at = b.owner === 'me' ? { x: pos.x, y: me.position.y } : { x: b.owner.pos.x, y: b.owner.c.position.y }
      const k = emotePop(b.t, EMOTE_MS, reduced)
      if (k.alpha <= 0 && b.t >= EMOTE_MS) {
        b.sprite.destroy()
        bubbles.splice(i, 1)
        continue
      }
      b.sprite.position.set(at.x + 12, at.y - 50 + k.y)
      b.sprite.scale.set(b.base * k.scale)
      b.sprite.alpha = k.alpha
    }
    return busy
  }

  function otherAt(wx, wy) {
    for (const v of others.values()) {
      if (v.leaving !== null) continue
      const fx = v.pos.x
      const fy = v.pos.y + TILE / 2
      if (wx > fx - 20 && wx < fx + 20 && wy > fy - 52 && wy < fy + 18) return v
    }
    return null
  }

  // ---------------------------------------------------------------- camera
  const cam = { x: pos.x, y: pos.y }
  function cameraTarget() {
    const vw = app.screen.width / zoom
    const vh = app.screen.height / zoom
    // A room is shown whole, in the middle of what the header and the sheet leave free; under a tall sheet the
    // camera keeps in sight what matters: the ghost, else the chalk, else the avatar.
    if (isRoom) return { ...roomCamera(app.screen.width, app.screen.height, inset, zoom, zoneW, zoneH, roomFocusY()), vw, vh }
    const ty = pos.y + inset / 2 / zoom
    return { x: clampCamera(pos.x, vw, zoneW), y: clampCamera(ty, vh + inset / zoom, zoneH + inset / zoom), vw, vh }
  }
  function roomFocusY() {
    const mid = (ts) => (ts.reduce((a, t) => a + t[1], 0) / ts.length + 0.5) * TILE
    const ghostItem = ghostSpec ? catalogue[ghostSpec.piece.item] : null
    if (ghostItem) return mid(tilesOf(ghostSpec.piece, ghostItem))
    if (chalkHint?.tiles?.length) {
      const ref = pieces.find((p) => p.id === chalkHint.ref)
      const refItem = ref ? catalogue[ref.item] : null
      return mid([...chalkHint.tiles, ...(refItem ? tilesOf(ref, refItem) : [])])
    }
    return pos.y
  }
  function placeWorld() {
    world.scale.set(zoom)
    world.position.set(Math.round(app.screen.width / 2 - cam.x * zoom), Math.round(app.screen.height / 2 - cam.y * zoom))
    vignette.width = app.screen.width
    vignette.height = app.screen.height
    if (lisiere) layLisiere()
    if (skyBack) {
      skyBack.width = app.screen.width
      skyBack.height = app.screen.height
      if (skyBack.stars) {
        skyBack.stars.width = Math.max(app.screen.width, app.screen.height)
        skyBack.stars.height = skyBack.stars.width
      }
    }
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
    if (target.kind === 'npc' || target.kind === 'traveller') {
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
    return walk(tiles, target.kind === 'place' || target.kind === 'fog' ? { target } : null)
  }

  // Next to an inhabitant: talk to them (Enter or Space).
  function interactNearby() {
    if (!inputOn) return false
    const n = npcs.find((x) => isNextTo(tile, [x.x, x.y]))
    if (!n) {
      // Next to a named prop (the stall, the sign): open it.
      for (const { prop } of propsById.values()) {
        if (!prop.name_jp) continue
        const near = footprint(prop).find((t) => isNextTo(tile, t))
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
  const toWorld = (e) => {
    const rect = canvas.getBoundingClientRect()
    return [(e.clientX - rect.left - world.position.x) / zoom, (e.clientY - rect.top - world.position.y) / zoom]
  }
  // While editing, the finger moves pieces: down on one picks it up, a drag carries it tile by tile, up drops it.
  const editEvent = (e) => {
    const [wx, wy] = toWorld(e)
    return { tile: tileAt(wx, wy), piece: pieceUnder(wx, wy) }
  }
  const onDown = (e) => {
    down = { x: e.clientX, y: e.clientY, id: e.pointerId, tile: null }
    if (editing) {
      canvas.setPointerCapture?.(e.pointerId)
      const ev = editEvent(e)
      down.tile = ev.tile
      callbacks.onEditDown?.(ev)
    }
  }
  const onMove = (e) => {
    if (!editing || !down || down.id !== e.pointerId) return
    const ev = editEvent(e)
    if (ev.tile[0] !== down.tile?.[0] || ev.tile[1] !== down.tile?.[1]) {
      down.tile = ev.tile
      down.dragged = true
      callbacks.onEditMove?.(ev)
    }
  }
  const onUp = (e) => {
    if (!down || down.id !== e.pointerId) return
    const moved = Math.hypot(e.clientX - down.x, e.clientY - down.y)
    const dragged = down.dragged
    down = null
    if (editing) {
      callbacks.onEditUp?.({ ...editEvent(e), dragged: Boolean(dragged) || moved > 12 })
      return
    }
    if (moved > 12 || !inputOn) return
    const [wx, wy] = toWorld(e)
    tap(wx, wy)
  }
  // A named prop with no solid tile (the rain cat, Kero's boat) is touched on its own tile.
  const footprint = (prop) => (prop.solid?.length ? prop.solid : [[Math.floor(prop.x), Math.floor(prop.y)]])
  // The mist's sign of an area: touched on its tile, it says what lifts the mist.
  function fogSign(x, y) {
    for (const { prop } of propsById.values()) {
      if (prop.fog && Math.floor(prop.x) === x && Math.floor(prop.y) === y) return fogAreas.find((a) => a.id === prop.fog) ?? null
    }
    return null
  }
  function tap(wx, wy) {
    if (!isRoom && outsideZone(wx, wy, zoneW, zoneH)) return // the wood beyond the map: scenery only
    const other = isRoom ? null : otherAt(wx, wy)
    if (other) {
      callbacks.onTraveller?.(other.id)
      return
    }
    const hit = isRoom ? pieceUnder(wx, wy) : null
    if (hit) {
      const v = pieceViews.get(hit.id)
      if (v) v.pop = 1
      wake()
      callbacks.onPiece?.(hit)
      return
    }
    const [fx, fy] = tileAt(wx, wy)
    const fogged = fogAt(fx, fy) ?? fogSign(fx, fy)
    if (fogged) {
      callbacks.onFog?.(fogged)
      return
    }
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
      if (footprint(prop).some(([x, y]) => x === tx && y === ty)) {
        goTo({ kind: 'prop', ...prop })
        return
      }
    }
    goTo({ kind: 'tile', x: tx, y: ty })
  }
  canvas.addEventListener('pointerdown', onDown)
  canvas.addEventListener('pointermove', onMove)
  canvas.addEventListener('pointerup', onUp)
  canvas.addEventListener('pointercancel', onUp)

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
        for (const t2 of n.extraTails) t2.s.rotation = t2.off + 0.08 * Math.sin((time / 1900) * Math.PI * 2 + t2.off * 3)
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

    if (others.size || bubbles.length) busy = updateOthers(dt) || busy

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
      for (const f of fogClouds) {
        f.c.x += (f.speed * dt) / 1000
        if (f.c.x > (f.a.x + f.a.w) * TILE + 40) f.c.x = f.a.x * TILE - 40
        if (f.c.x < f.a.x * TILE - 40) f.c.x = (f.a.x + f.a.w) * TILE + 40
      }
      for (const m of mists) {
        m.m.x += (m.speed * dt) / 1000
        if (m.m.x > zoneW + 200) m.m.x = -200
        if (m.m.x < -200) m.m.x = zoneW + 200
      }
      for (const h of halos) h.h.alpha = h.base * (0.86 + 0.1 * Math.sin(time / 300 + h.phase) + 0.04 * Math.sin(time / 71 + h.phase))
      for (const h of outsideHalos) h.h.alpha = h.base * (0.88 + 0.12 * Math.sin(time / 900 + h.phase))
    }
    // The house: wisps of steam over a cup or a pot, a piece that hops a little when touched.
    for (const f of pieceFx) {
      if (!f.wisp) continue
      const w = steamAt(time, f.phase)
      f.h.position.set(f.x + w.x, f.y + w.y)
      f.h.alpha = w.alpha
      f.h.scale.set((w.scale * 7) / 24)
    }
    for (const v of pieceViews.values()) {
      if (v.pop <= 0) continue
      busy = true
      v.pop = Math.max(0, v.pop - dt / 260)
      const k = reduced ? 0 : Math.sin(Math.PI * v.pop)
      v.sprite.position.y = v.base.y - 5 * k
      v.sprite.scale.set(v.base.sx * (1 + 0.06 * k), v.base.sy * (1 - 0.03 * k))
    }
    if (beacon.visible) {
      if (!reduced) beacon.scale.set(1 + 0.1 * Math.sin(time / 300))
      busy = busy || !reduced
    }
    // The stone foxes look your way at night (a secret of the bible).
    if (daypart === 'nuit') {
      for (const w of watchers) {
        const toward = Math.abs(pos.x - w.x) < TILE * 5 ? Math.sign(pos.x - w.x) || 1 : Math.sign(w.sx)
        const want = Math.abs(w.sx) * toward
        if (w.s.scale.x !== want) w.s.scale.x = want
      }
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
    zoom = zoomNow(app.screen.width, app.screen.height)
    wantLisiere()
    placeWorld()
    wake()
  })
  wantLisiere()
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
      zoom = zoomNow(app.screen.width, app.screen.height)
      wake()
      return zoom
    },
    setInput(on) {
      inputOn = on
      if (!on) held = null
    },
    setInset(px) {
      inset = px
      if (isRoom) zoom = zoomNow(app.screen.width, app.screen.height)
      wake()
    },
    // The house (PR 3): the pieces placed (and the items they are), editing on or off, the ghost of the piece one
    // moves ({piece, ok} or null), which piece is lifted, Gen-san's chalk arrow ({ref, tiles} or null).
    setPieces(list, items) {
      pieces = list.filter((p) => p.x !== null && p.x !== undefined)
      catalogue = items ?? catalogue
      buildPieces()
    },
    setEditing(on, selected = null) {
      editing = on
      selectedId = selected
      if (on) {
        held = null
        path = []
      }
      buildPieces()
    },
    ghost: setGhost,
    chalk(hint) {
      chalkHint = hint
      drawMarks()
      wake()
    },
    isRoom,
    // The other travellers of this zone as GET /api/monde/presence gives them; the name for one with none.
    setTravellers,
    // A paper emote over a head: 'me' or a traveller's id.
    emote: popEmote,
    traveller: (id) => {
      const v = others.get(id)
      return v ? { id: v.id, name: v.name, house: v.house, tile: tileAt(v.pos.x, v.pos.y) } : null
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
    // The garlands of the districts (PR 5): {prop id: lanterns lit}, from GET /api/map. Lit ones glow (softly by
    // day, fully in the evening), the others stay dark: one lantern per share of the district's retained words.
    setGarlands(lanterns) {
      for (const [id, n] of Object.entries(lanterns ?? {})) {
        const found = propsById.get(id)
        if (!found) continue
        found.halos.forEach((halo, i) => {
          const on = i < n
          halo.base = on ? Math.max(lit.halo, 0.32) : 0
          halo.h.visible = on
          halo.h.alpha = halo.base
        })
      }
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
      canvas.removeEventListener('pointermove', onMove)
      canvas.removeEventListener('pointercancel', onUp)
      app.ticker.stop()
      app.destroy({ removeView: true, releaseGlobalResources: true }, { children: true })
      Assets.unload([...sources.map((s) => s.alias), ...(lisiereAlias ? [lisiereAlias] : [])]).catch(() => {})
      playerOpen.destroy(true)
      playerClosed.destroy(true)
      for (const texture of made) if (!texture.destroyed) texture.destroy(true)
      made.length = 0
    },
  }
}
