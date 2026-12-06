// Le monde, PR 5: the ambience of the village, synthesized with the Web Audio API like lib/sfx.js (no file, no
// service). Wind (filtered noise, a slow swell), the river near the water (band-passed noise), rain on a rainy day,
// birds in the morning, cicadas on summer days, suzumushi crickets on autumn evenings, now and then a furin in
// summer. Very low (about -30 dBFS), silent while the Japanese audio plays (lib/audio.js's `subscribe`, as sfx.js),
// silent when sounds are off (the profile's `sound_effects`), paused while the page is hidden, and switched off by
// the world's header ("Ambiance", kept on the device in `akane.monde.ambience`). It starts only from a tap: iOS lets
// audio start from a gesture only. Design: docs/superpowers/specs/2026-12-05-monde.md, section 11.
import { getSnapshot, subscribe as subscribeAudio } from '../lib/audio.js'
import { soundEnabled, subscribeSound } from '../lib/sfx.js'

const KEY = 'akane.monde.ambience'
export const LEVEL = 0.035 // the whole ambience at its loudest (about -29 dBFS)

export function ambienceWanted() {
  try {
    return globalThis.localStorage?.getItem(KEY) !== '0'
  } catch {
    return true
  }
}

export function setAmbienceWanted(on) {
  try {
    globalThis.localStorage?.setItem(KEY, on ? '1' : '0')
  } catch {
    // private mode: for this visit only
  }
}

// Each layer's gain (0 to 1) for a moment of the village: pure, tested in ambience.test.js.
// {daypart, season, weather, wind (zone's ambience 0..1), water (0..1, how near the river), indoor}
export function mix({ daypart = 'jour', season = 'hiver', weather = 'clair', wind = 0.4, water = 0, indoor = false } = {}) {
  const night = daypart === 'nuit' || daypart === 'soir'
  const out = { wind: 0, river: 0, rain: 0, birds: 0, cicadas: 0, crickets: 0, furin: 0 }
  if (indoor) {
    out.wind = 0.15 * wind
    out.rain = weather === 'pluie' ? 0.3 : 0
    return out
  }
  out.wind = Math.min(1, 0.35 + 0.65 * wind) * (weather === 'neige' ? 0.7 : 1)
  out.river = Math.max(0, Math.min(1, water))
  out.rain = weather === 'pluie' ? 0.8 : 0
  out.birds = daypart === 'matin' && weather !== 'pluie' && season !== 'hiver' ? 0.6 : daypart === 'matin' ? 0.25 : 0
  out.cicadas = season === 'ete' && daypart === 'jour' && weather !== 'pluie' ? 0.45 : 0
  out.crickets = season === 'automne' && night ? 0.5 : 0
  out.furin = season === 'ete' && !night && weather !== 'pluie' ? 0.4 : 0
  return out
}

// How near the river a tile is: 1 on the bank, nothing beyond 6 tiles (the zone's water rows).
export function waterNear(zone, [x, y]) {
  if (!zone?.ground) return 0
  let best = Infinity
  for (let row = Math.max(0, y - 6); row <= Math.min(zone.ground.length - 1, y + 6); row += 1) {
    const line = zone.ground[row]
    for (let col = Math.max(0, x - 6); col <= Math.min(line.length - 1, x + 6); col += 1) {
      if (zone.legend[line[col]] === 'eau') best = Math.min(best, Math.max(Math.abs(col - x), Math.abs(row - y)))
    }
  }
  return best === Infinity ? 0 : Math.max(0, 1 - (best - 1) / 6)
}

function noiseBuffer(ctx, seconds = 2) {
  const n = Math.floor(ctx.sampleRate * seconds)
  const buffer = ctx.createBuffer(1, n, ctx.sampleRate)
  const data = buffer.getChannelData(0)
  // Pink-ish noise (Paul Kellet's economical filter): softer than white, like air.
  let b0 = 0
  let b1 = 0
  let b2 = 0
  for (let i = 0; i < n; i += 1) {
    const white = Math.random() * 2 - 1
    b0 = 0.99765 * b0 + white * 0.099046
    b1 = 0.963 * b1 + white * 0.2965164
    b2 = 0.57 * b2 + white * 1.0526913
    data[i] = (b0 + b1 + b2 + white * 0.1848) * 0.18
  }
  return buffer
}

// The ambience player: start() from a tap, set(moment) as the place and the hour change, stop() when leaving.
export function createAmbience() {
  let ctx = null
  let master = null
  let layers = null
  let timers = []
  let moment = {}
  let wanted = ambienceWanted()
  let unsubscribes = []

  const audible = () => wanted && soundEnabled() && document.visibilityState !== 'hidden' && getSnapshot().status !== 'playing'

  function noiseLayer(type, freq, q = 0.7) {
    const src = ctx.createBufferSource()
    src.buffer = noiseBuffer(ctx)
    src.loop = true
    const filter = ctx.createBiquadFilter()
    filter.type = type
    filter.frequency.value = freq
    filter.Q.value = q
    const gain = ctx.createGain()
    gain.gain.value = 0
    src.connect(filter).connect(gain).connect(master)
    src.start()
    return { src, gain, filter }
  }

  function chirp(at, level) {
    const o = ctx.createOscillator()
    const g = ctx.createGain()
    const f0 = 2600 + Math.random() * 1600
    o.frequency.setValueAtTime(f0, at)
    o.frequency.exponentialRampToValueAtTime(f0 * (1.2 + Math.random() * 0.4), at + 0.09)
    g.gain.setValueAtTime(0, at)
    g.gain.linearRampToValueAtTime(0.25 * level, at + 0.01)
    g.gain.exponentialRampToValueAtTime(0.0001, at + 0.12)
    o.connect(g).connect(master)
    o.start(at)
    o.stop(at + 0.14)
  }

  function cricket(at, level) {
    for (let k = 0; k < 3; k += 1) {
      const o = ctx.createOscillator()
      const g = ctx.createGain()
      o.frequency.value = 4100
      const t = at + k * 0.07
      g.gain.setValueAtTime(0, t)
      g.gain.linearRampToValueAtTime(0.12 * level, t + 0.01)
      g.gain.exponentialRampToValueAtTime(0.0001, t + 0.05)
      o.connect(g).connect(master)
      o.start(t)
      o.stop(t + 0.06)
    }
  }

  function furin(at, level) {
    for (const [f, d, a] of [[2637, 2.2, 0.2], [3951, 1.4, 0.08], [5274, 0.9, 0.05]]) {
      const o = ctx.createOscillator()
      const g = ctx.createGain()
      o.type = 'sine'
      o.frequency.value = f
      g.gain.setValueAtTime(0, at)
      g.gain.linearRampToValueAtTime(a * level, at + 0.005)
      g.gain.exponentialRampToValueAtTime(0.0001, at + d)
      o.connect(g).connect(master)
      o.start(at)
      o.stop(at + d + 0.05)
    }
  }

  // Now and then, a sound of its own kind (birds, crickets, the furin), as long as its layer is heard.
  function every(kind, min, max, play) {
    const tick = () => {
      const level = mix(moment)[kind]
      if (ctx && level > 0 && audible()) play(ctx.currentTime + 0.05, level)
      timers.push(setTimeout(tick, min + Math.random() * (max - min)))
    }
    timers.push(setTimeout(tick, min * Math.random()))
  }

  function apply() {
    if (!ctx || !layers) return
    const m = mix(moment)
    const on = audible() ? 1 : 0
    const t = ctx.currentTime
    master.gain.cancelScheduledValues(t)
    // In slowly, out at once (the Japanese audio starting, the sounds switched off: hushed within a tenth of a second).
    master.gain.setTargetAtTime(on * LEVEL, t, on ? 0.6 : 0.03)
    layers.wind.gain.gain.setTargetAtTime(m.wind * 0.9, t, 1.5)
    layers.river.gain.gain.setTargetAtTime(m.river * 0.8, t, 1.2)
    layers.rain.gain.gain.setTargetAtTime(m.rain * 0.7, t, 1.5)
    layers.cicadas.gain.gain.setTargetAtTime(m.cicadas * 0.25, t, 2)
  }

  function build() {
    const Ctx = globalThis.AudioContext ?? globalThis.webkitAudioContext
    if (typeof Ctx !== 'function') return false
    ctx = new Ctx()
    master = ctx.createGain()
    master.gain.value = 0
    master.connect(ctx.destination)
    layers = {
      wind: noiseLayer('lowpass', 520),
      river: noiseLayer('bandpass', 1100, 0.9),
      rain: noiseLayer('highpass', 2400),
    }
    // The wind swells slowly: a 0.07 Hz LFO on its filter.
    const lfo = ctx.createOscillator()
    const depth = ctx.createGain()
    lfo.frequency.value = 0.07
    depth.gain.value = 220
    lfo.connect(depth).connect(layers.wind.filter.frequency)
    lfo.start()
    // Cicadas: a high tone trembling at 32 Hz.
    const carrier = ctx.createOscillator()
    carrier.frequency.value = 4600
    const trem = ctx.createOscillator()
    trem.frequency.value = 32
    const tremDepth = ctx.createGain()
    tremDepth.gain.value = 0.5
    const cicadaGain = ctx.createGain()
    cicadaGain.gain.value = 0
    const am = ctx.createGain()
    am.gain.value = 0.5
    trem.connect(tremDepth).connect(am.gain)
    carrier.connect(am).connect(cicadaGain).connect(master)
    carrier.start()
    trem.start()
    layers.cicadas = { gain: cicadaGain }
    every('birds', 1800, 5200, (at, level) => {
      chirp(at, level)
      if (Math.random() < 0.6) chirp(at + 0.16, level * 0.8)
    })
    every('crickets', 600, 1600, cricket)
    every('furin', 7000, 16000, furin)
    unsubscribes = [subscribeAudio(apply), subscribeSound(apply)]
    document.addEventListener('visibilitychange', onVisibility)
    return true
  }

  function onVisibility() {
    if (!ctx) return
    if (document.visibilityState === 'hidden') ctx.suspend?.().catch?.(() => {})
    else ctx.resume?.().catch?.(() => {})
    apply()
  }

  return {
    // From a tap (the first touch in the world, or the header's switch).
    start() {
      if (!wanted || !soundEnabled()) return false
      if (!ctx && !build()) return false
      if (ctx.state !== 'running') ctx.resume?.().catch?.(() => {})
      apply()
      return true
    },
    set(next) {
      moment = { ...moment, ...next }
      apply()
    },
    // Where the avatar stands: the river is heard near the water (none in a house).
    near(zone, tile) {
      moment = { ...moment, water: tile ? waterNear(zone, tile) : 0 }
      apply()
    },
    wanted: () => wanted,
    toggle() {
      wanted = !wanted
      setAmbienceWanted(wanted)
      if (wanted) this.start()
      apply()
      return wanted
    },
    stop() {
      timers.forEach(clearTimeout)
      timers = []
      unsubscribes.forEach((fn) => fn())
      unsubscribes = []
      document.removeEventListener('visibilitychange', onVisibility)
      ctx?.close?.().catch?.(() => {})
      ctx = null
      layers = null
    },
  }
}
