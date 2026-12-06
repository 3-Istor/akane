// Les épisodes (docs/superpowers/specs/2026-12-06-episodes-design.md): the pure part of the player, tested with
// vitest. An episode is scenes of beats; a beat is a line, a choice, and/or moves of the stage played before it.
// The stage is a box of 320 x 240 units (the world's drawings are in pixels at 1x): the props stand on three
// depths, the inhabitants in front of them, everything placed in per cent of the box so it scales with the screen.

export const STAGE_W = 320
export const STAGE_H = 240
export const Z_BASE = [172, 196, 232] // where a prop of depth 0, 1, 2 stands (its anchor)
export const Z_SCALE = [0.85, 1, 1.15]
export const ACTOR_BASE = 222 // where the inhabitants stand
export const ACTOR_SCALE = 2.1
export const OFFSTAGE = { w: -18, e: 118 } // x (per cent) of an inhabitant entering or leaving by a side

// Every beat in playing order: {scene, beat, at} with `at` the beat's index in its scene.
export function flatten(episode) {
  const out = []
  ;(episode?.scenes ?? []).forEach((scene, s) => {
    scene.beats.forEach((beat, at) => out.push({ scene: s, beat, at }))
  })
  return out
}

// What the player shows one tap at a time: each scene opens on its caption (the narrator, the stage as the scene
// begins), then its beats. {kind: 'caption' | 'beat', scene, at} with `at` -1 for a caption.
export function steps(episode) {
  const out = []
  ;(episode?.scenes ?? []).forEach((scene, s) => {
    out.push({ kind: 'caption', scene: s, at: -1 })
    scene.beats.forEach((beat, at) => out.push({ kind: 'beat', scene: s, beat, at }))
  })
  return out
}

// The voices' credits of an episode's cast (tools/voice/dojo_voices.py), shown when one of its lines has a voice.
export const VOICE_CREDITS = {
  metan: '四国めたん', zundamon: 'ずんだもん', tsumugi: '春日部つむぎ', takehiro: '玄野武宏', kotarou: '白上虎太郎', akashi: '雀松朱司',
}
export function voiceCredits(cast) {
  const names = new Set(Object.values(cast ?? {}).map((c) => VOICE_CREDITS[c.voice]).filter(Boolean))
  return [...names].map((n) => `VOICEVOX:${n}`)
}

// The stage of a scene once its beats up to `upto` (included) have played: who stands where, facing where, who just
// came in or is on the way out (`motion`: 'enter-w' | 'enter-e' | 'exit-w' | 'exit-e' | null, for the beat `upto`
// only), and which props are lit.
export function stageAt(scene, upto) {
  const actors = {}
  for (const a of scene?.cast ?? []) actors[a.who] = { who: a.who, x: a.x, facing: a.facing ?? 'e', on: true, motion: null }
  const lit = {}
  for (const p of scene?.decor?.props ?? []) lit[p.id] = p.lit !== false
  ;(scene?.beats ?? []).slice(0, Math.max(0, upto + 1)).forEach((beat, i) => {
    const now = i === upto
    for (const m of beat.stage ?? []) {
      if (m.prop) {
        lit[m.prop] = Boolean(m.lit)
        continue
      }
      const cur = actors[m.who] ?? { who: m.who, x: 50, facing: 'e', on: false, motion: null }
      if (m.enter) {
        actors[m.who] = { ...cur, on: true, x: m.x ?? cur.x, facing: m.facing ?? (m.enter === 'w' ? 'e' : 'w'), motion: now ? `enter-${m.enter}` : null }
      } else if (m.exit) {
        actors[m.who] = { ...cur, on: now, x: OFFSTAGE[m.exit], facing: m.exit === 'w' ? 'w' : 'e', motion: now ? `exit-${m.exit}` : null }
      } else {
        actors[m.who] = { ...cur, x: m.x ?? cur.x, facing: m.facing ?? (m.x != null && m.x < cur.x ? 'w' : m.x != null && m.x > cur.x ? 'e' : cur.facing), motion: null }
      }
    }
    if (!now) for (const a of Object.values(actors)) a.motion = null
  })
  return { actors: Object.values(actors).filter((a) => a.on), lit }
}

// The prop's box in per cent of the stage, and its halos (per cent of its own box) when lit at dusk or night.
export function propBox(prop) {
  const s = (prop.scale ?? 1) * Z_SCALE[prop.z ?? 0]
  const w = prop.w * s
  const h = prop.h * s
  const ax = prop.flip ? prop.w - prop.anchor[0] : prop.anchor[0]
  return {
    left: ((prop.x / 100) * STAGE_W - ax * s) / STAGE_W * 100,
    top: (Z_BASE[prop.z ?? 0] - prop.anchor[1] * s) / STAGE_H * 100,
    width: (w / STAGE_W) * 100,
    height: (h / STAGE_H) * 100,
    halos: (prop.lights ?? []).map(([lx, ly, r]) => ({
      x: ((prop.flip ? prop.w - lx : lx) / prop.w) * 100,
      y: (ly / prop.h) * 100,
      r: (r / prop.w) * 100 * 1.4,
    })),
  }
}

export const lightsShow = (time) => time === 'soir' || time === 'nuit'

// An inhabitant's box: its feet on ACTOR_BASE, `x` per cent across the stage (the slot moves, the box stays put).
export function actorBox(cast) {
  const w = (cast?.w ?? 40) * ACTOR_SCALE
  const h = (cast?.h ?? 48) * ACTOR_SCALE
  const [ax, ay] = cast?.anchor ?? [20, 46]
  return {
    left: (-ax * ACTOR_SCALE / STAGE_W) * 100,
    top: ((ACTOR_BASE - ay * ACTOR_SCALE) / STAGE_H) * 100,
    width: (w / STAGE_W) * 100,
    height: (h / STAGE_H) * 100,
  }
}

// The furigana that fade for a line (the story rule): segment index -> 'pale' | 'gone', from {slug: level}.
export function fadeOf(segments, fade) {
  const out = new Map()
  if (!fade) return out
  ;(segments ?? []).forEach((seg, i) => {
    if (seg?.s && fade[seg.s]) out.set(i, fade[seg.s])
  })
  return out
}

// Punctuation never starts a line (kinsoku): a bare 、。！？… is written with the word before it when that word has no
// furigana to sit over (the same rule as the world's lines, components/monde/MondeLine.jsx).
const PUNCT = /^[、。！？!?…」』]+$/
export function keepPunctuation(segs) {
  const out = []
  for (const s of segs ?? []) {
    const prev = out[out.length - 1]
    if (prev && PUNCT.test(s.t) && !s.g && !s.r && !prev.r) out[out.length - 1] = { ...prev, t: prev.t + s.t }
    else out.push(s)
  }
  return out
}

// The text of a line without its furigana (an option's label, a screen reader).
export const plain = (segments) => (segments ?? []).map((s) => s.t).join('')

// The audio file of a line, when tools/voice/monde_voices.py made it (audio/monde/index.json lists its key).
export function lineAudio(line, index) {
  if (!line?.audio || !index?.has?.(line.audio)) return null
  return `/audio/monde/${line.audio}.m4a`
}

// Who speaks a beat (its line, or its choice's prompt), for the speaker's bounce and the name tag.
export function speakerOf(beat) {
  return beat?.line?.who ?? beat?.choose?.prompt?.who ?? null
}

// A waiting episode's i18n key and its values: {key, vars}.
export function waitWords(wait, formatDay) {
  const reason = wait?.reason ?? 'later'
  if (reason === 'week' || reason === 'date') return { key: `episodes.wait.${reason}`, vars: { day: formatDay(wait.on) } }
  if (reason === 'words') return { key: 'episodes.wait.words', vars: { words: (wait.missing ?? []).join('、') } }
  return { key: `episodes.wait.${reason}`, vars: {} }
}

// "samedi 13 décembre" from "2026-12-13", in the app's language, the day as the server counts it (Paris).
export function formatDay(iso, lang = 'fr') {
  if (!iso) return ''
  const [y, m, d] = iso.split('-').map(Number)
  const date = new Date(Date.UTC(y, m - 1, d, 12))
  return new Intl.DateTimeFormat(lang === 'en' ? 'en-GB' : 'fr-FR', { weekday: 'long', day: 'numeric', month: 'long', timeZone: 'UTC' }).format(date)
}

// The flakes of a snowy scene: fixed positions and timings (no randomness: the same scene looks the same).
export function flakes(n = 18) {
  return Array.from({ length: n }, (_, i) => ({
    x: (i * 37 + 11) % 100,
    size: 2 + (i % 3),
    duration: 6 + ((i * 7) % 5),
    delay: -((i * 13) % 9),
    drift: (i % 2 ? 1 : -1) * (6 + (i % 4) * 3),
  }))
}
