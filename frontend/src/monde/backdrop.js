// Le monde, ma maison: what lies around the house's diorama, so a tall phone is filled and cosy, never a dark void:
// the sky of the hour (painted by the engine), the shrine's hill far away with its little torii, the neighbours'
// roofs on the horizon (their windows lit at night), and the garden in front (stepping stones from the genkan,
// bushes, the season's flowers, a bamboo fence, the lane), with snow, petals, or leaves on the ground by season.
// In kit.py's line (ink #0f1830, 2.5 px). `palette` is pure (tested); `paintBackdrop` draws with the PixiJS classes
// the engine hands it (engine.js stays the only module importing pixi.js).

const INK = 0x0f1830
export const HORIZON = -26 // world y of the garden's far edge, behind the house (the eaves stand at about 2)

const PALETTES = {
  printemps: { grass: 0x9cc47c, grassDark: 0x7aa860, hill: 0xa9c79a, bush: 0x6f9e58, tree: 0xf4bfcf, treeDark: 0xe39bb3, flower: 0xf7c6d4, ground: 0xf9d9e2, fence: 0xc9a86b },
  ete: { grass: 0x7fae5a, grassDark: 0x5f8f44, hill: 0x8fb67e, bush: 0x4f8a42, tree: 0x5f9a4a, treeDark: 0x4a7f3a, flower: 0x7fa6e0, ground: 0x9ec0f0, fence: 0xc9a86b },
  automne: { grass: 0xb9b06a, grassDark: 0x9a8f4f, hill: 0xc6a873, bush: 0x8f7a3e, tree: 0xd9643a, treeDark: 0xb8482a, flower: 0xe2803f, ground: 0xd9643a, fence: 0xc09a5e },
  hiver: { grass: 0xe9eef3, grassDark: 0xcfd9e4, hill: 0xdfe6ee, bush: 0x7f9a86, tree: 0xe9eef3, treeDark: 0x8a7766, flower: 0xffffff, ground: 0xffffff, fence: 0xb79c70 },
}

// The colours of the season, and whether the neighbours' windows glow (evening and night).
export function palette(season, daypart) {
  const base = PALETTES[season] ?? PALETTES.printemps
  return { ...base, lit: daypart === 'soir' || daypart === 'nuit', snow: season === 'hiver' }
}

// A tiny seeded random, so the garden is the same at each visit.
function seeded(seed) {
  let s = seed >>> 0
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0
    return s / 4294967296
  }
}

// -> {container, lights: [[x, y, r]]} in world px around a room of zoneW x zoneH (0, 0 at its top left).
export function paintBackdrop({ Container, Graphics }, { zoneW, zoneH, season, daypart, exitX = 1, tile = 32 }) {
  const p = palette(season, daypart)
  const rnd = seeded(31 + zoneW)
  const c = new Container()
  const L = -420
  const R = zoneW + 420
  const foot = zoneH + 14 // under the stone footing

  // The shrine's hill far away, its torii on the top.
  const hill = new Graphics()
  hill.moveTo(L, HORIZON + 2)
  for (let x = L; x <= R; x += 40) hill.lineTo(x, HORIZON - 28 - 30 * Math.exp(-(((x - zoneW * 0.5) / 150) ** 2)) - 6 * Math.sin(x / 70))
  hill.lineTo(R, HORIZON + 2).closePath().fill({ color: p.hill }).stroke({ width: 2, color: INK, alpha: 0.55 })
  const tx = zoneW * 0.5 + 6
  const ty = HORIZON - 58
  hill.rect(tx - 9, ty - 13, 2.4, 13).rect(tx + 6.6, ty - 13, 2.4, 13).fill({ color: 0xc63a22 })
  hill.rect(tx - 12, ty - 16, 24, 3).rect(tx - 9, ty - 11, 18, 2).fill({ color: 0xc63a22 })
  c.addChild(hill)

  // The garden: from the horizon down past the lane.
  const ground = new Graphics().rect(L, HORIZON, R - L, foot + 520 - HORIZON).fill({ color: p.grass })
  // Tufts of grass (or snow ridges), seeded.
  for (let i = 0; i < 70; i += 1) {
    const x = L + rnd() * (R - L)
    const y = HORIZON + 6 + rnd() * (foot + 460 - HORIZON)
    if (x > -8 && x < zoneW + 8 && y < foot) continue // under the house
    ground.moveTo(x, y).lineTo(x + 3, y - 5).moveTo(x + 4, y).lineTo(x + 7, y - 6)
  }
  ground.stroke({ width: 1.6, color: p.grassDark, alpha: 0.9 })
  c.addChild(ground)

  // The neighbours: two houses on the horizon, one each side of yours, their roofs peeking over its eaves.
  const lights = []
  const house = (x0, w, h, roof, flip) => {
    const g = new Graphics()
    const base = HORIZON + 4
    g.rect(x0, base - h, w, h).fill({ color: 0xf3ead8 }).stroke({ width: 2.5, color: INK })
    g.rect(x0 + 4, base - h, 5, h).rect(x0 + w - 9, base - h, 5, h).fill({ color: 0x5a3a28 })
    const wx = flip ? x0 + 14 : x0 + w - 34
    g.rect(wx, base - h + 10, 20, 14).fill({ color: p.lit ? 0xffd88a : 0xd8e4ec }).stroke({ width: 2, color: INK })
    g.moveTo(wx + 10, base - h + 10).lineTo(wx + 10, base - h + 24).stroke({ width: 1.4, color: INK })
    if (p.lit) lights.push([wx + 10, base - h + 17, 26])
    const eave = base - h + 2
    g.poly([x0 - 12, eave, x0 + w / 2, eave - roof, x0 + w + 12, eave]).fill({ color: flip ? 0x5f6f8f : 0x8a4b3a }).stroke({ width: 2.5, color: INK })
    if (p.snow) g.poly([x0 - 6, eave - 3, x0 + w / 2, eave - roof + 2, x0 + w + 6, eave - 3, x0 + w / 2, eave - roof + 9]).fill({ color: 0xffffff })
    return g
  }
  c.addChild(house(-70, 130, 34, 44, false), house(zoneW - 58, 128, 30, 40, true))

  // A tree between the houses and the garden's near side (camphor, sakura, maple or bare by season).
  const tree = (x, y, r) => {
    const g = new Graphics()
    g.rect(x - 4, y - r * 0.9, 8, r * 0.9).fill({ color: 0x6b4a32 }).stroke({ width: 2, color: INK })
    if (p.snow) {
      g.moveTo(x, y - r * 0.8).lineTo(x - r * 0.6, y - r * 1.5).moveTo(x, y - r * 0.9).lineTo(x + r * 0.5, y - r * 1.6)
      g.stroke({ width: 3, color: p.treeDark })
      g.circle(x - r * 0.6, y - r * 1.5, 3).circle(x + r * 0.5, y - r * 1.6, 3).fill({ color: 0xffffff })
    } else {
      g.circle(x, y - r * 1.35, r).fill({ color: p.tree }).stroke({ width: 2.5, color: INK })
      g.circle(x - r * 0.45, y - r * 1.1, r * 0.55).circle(x + r * 0.5, y - r * 1.2, r * 0.5).fill({ color: p.treeDark, alpha: 0.55 })
    }
    return g
  }
  c.addChild(tree(-26, HORIZON + 20, 24), tree(zoneW + 34, HORIZON + 26, 22))

  // In front: stepping stones from the genkan, bushes, the season's flowers, the fence, the lane.
  const front = new Graphics()
  const door = exitX * tile + tile / 2
  for (let i = 0; i < 4; i += 1) {
    const sx = door + (i % 2 ? 10 : -6) + i * 6
    const sy = foot + 14 + i * 26
    front.ellipse(sx, sy, 15, 7).fill({ color: p.snow ? 0xd7dde6 : 0xb7b1a3 }).stroke({ width: 2, color: INK })
  }
  const bushes = [[zoneW - 40, foot + 30, 22], [zoneW - 82, foot + 46, 16], [150, foot + 40, 14], [-10, foot + 60, 18], [zoneW + 12, foot + 70, 20]]
  for (const [bx, by, r] of bushes) {
    front.circle(bx, by - r * 0.6, r).fill({ color: p.bush }).stroke({ width: 2.5, color: INK })
    if (p.snow) front.ellipse(bx, by - r * 1.25, r * 0.8, r * 0.35).fill({ color: 0xffffff })
    for (let k = 0; k < 4 && !p.snow; k += 1) front.circle(bx - r * 0.5 + rnd() * r, by - r * 1.1 + rnd() * r * 0.8, 2.6).fill({ color: p.flower })
  }
  // A stone lantern beside the path.
  const lx = door + 70
  const ly = foot + 62
  front.rect(lx - 4, ly - 22, 8, 22).fill({ color: 0xa8a294 }).stroke({ width: 2, color: INK })
  front.rect(lx - 11, ly - 34, 22, 12).fill({ color: 0xc2bcad }).stroke({ width: 2, color: INK })
  front.poly([lx - 15, ly - 34, lx, ly - 44, lx + 15, ly - 34]).fill({ color: 0x9a9486 }).stroke({ width: 2, color: INK })
  front.rect(lx - 5, ly - 31, 10, 6).fill({ color: p.lit ? 0xffd88a : 0x55524a })
  if (p.lit) lights.push([lx, ly - 28, 30])
  if (p.snow) front.ellipse(lx, ly - 42, 13, 3.5).fill({ color: 0xffffff })
  // Fallen petals, leaves or snow drifts on the grass.
  for (let i = 0; i < 26; i += 1) {
    const x = L + 200 + rnd() * (R - L - 400)
    const y = foot + 6 + rnd() * 150
    if (p.snow) front.ellipse(x, y, 7 + rnd() * 8, 2.4).fill({ color: 0xffffff, alpha: 0.9 })
    else front.ellipse(x, y, 2.6, 1.6).fill({ color: p.ground, alpha: 0.85 })
  }
  // The bamboo fence, then the lane.
  const fy = foot + 150
  front.rect(L, fy, R - L, 4).fill({ color: p.fence }).stroke({ width: 1.6, color: INK })
  for (let x = L + 8; x < R; x += 18) front.rect(x, fy - 22, 6, 34).fill({ color: p.fence }).stroke({ width: 1.6, color: INK })
  front.rect(L, fy - 14, R - L, 3).fill({ color: p.fence }).stroke({ width: 1.2, color: INK })
  front.rect(L, fy + 20, R - L, 600).fill({ color: p.snow ? 0xdde3ea : 0xcbb48a })
  front.moveTo(L, fy + 20).lineTo(R, fy + 20).stroke({ width: 2, color: INK, alpha: 0.6 })
  c.addChild(front)
  return { container: c, lights }
}
