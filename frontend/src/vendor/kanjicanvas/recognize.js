/*
 * KanjiCanvas recognition, as an ES module.
 *
 * Copyright (c) 2019-2024 Dominik Klein, Kanji Canvas, http://github.com/asdfjkl/kanjicanvas
 * Copyright (c) 2020 Seth Clydesdale
 * MIT licence with a backlink clause: see LICENSE.TXT in this folder.
 *
 * Ported for Akane from docs/resources/javascript/kanji-canvas.js (commit a9214105, 2024-07-21): only the
 * recognition (moment normalisation, feature extraction, coarse then fine classification by stroke
 * correspondence), without the DOM, the drawing or the global state. The algorithm and its constants are
 * unchanged (but for the bounding box, see momentNormalize); `recognize` returns the candidates as an array instead of a string. Patterns:
 * patterns.json, built by tools/writing/vendor_kanjicanvas.py.
 */

const SIZE = 256

function aran(width, height) {
  const r1 = height > width ? width / height : height / width
  return Math.sqrt(Math.sin((Math.PI / 2) * r1))
}

export function momentNormalize(pattern) {
  // The original starts from the 256 canvas (xMin = 256, xMax = 0); +-Infinity gives the same result for
  // points inside it and stays right for points outside.
  let xMin = Infinity
  let xMax = -Infinity
  let yMin = Infinity
  let yMax = -Infinity
  for (const stroke of pattern) {
    for (const [x, y] of stroke) {
      if (x < xMin) xMin = x
      if (x > xMax) xMax = x
      if (y < yMin) yMin = y
      if (y > yMax) yMax = y
    }
  }
  const oldHeight = Math.abs(yMax - yMin)
  const oldWidth = Math.abs(xMax - xMin)
  const r2 = aran(oldWidth, oldHeight)
  let aranWidth = SIZE
  let aranHeight = SIZE
  if (oldHeight > oldWidth) aranWidth = r2 * SIZE
  else aranHeight = r2 * SIZE
  const xOffset = (SIZE - aranWidth) / 2
  const yOffset = (SIZE - aranHeight) / 2
  let m00 = 0
  let m10 = 0
  let m01 = 0
  for (const stroke of pattern) {
    m00 += stroke.length
    for (const [x, y] of stroke) {
      m10 += x
      m01 += y
    }
  }
  const xc = m10 / m00
  const yc = m01 / m00
  let mu20 = 0
  let mu02 = 0
  for (const stroke of pattern) {
    for (const [x, y] of stroke) {
      mu20 += (x - xc) * (x - xc)
      mu02 += (y - yc) * (y - yc)
    }
  }
  const alpha = aranWidth / (4 * Math.sqrt(mu20 / m00)) || 0
  const beta = aranHeight / (4 * Math.sqrt(mu02 / m00)) || 0
  return pattern.map((stroke) =>
    stroke.map(([x, y]) => [alpha * (x - xc) + aranWidth / 2 + xOffset, beta * (y - yc) + aranHeight / 2 + yOffset]),
  )
}

const euclid = (a, b) => Math.sqrt((a[0] - b[0]) * (a[0] - b[0]) + (a[1] - b[1]) * (a[1] - b[1]))

export function extractFeatures(kanji, interval = 20) {
  return kanji.map((stroke) => {
    const out = []
    let dist = 0
    for (let j = 0; j < stroke.length; j += 1) {
      if (j === 0) out.push(stroke[0])
      if (j > 0) dist += euclid(stroke[j - 1], stroke[j])
      if (dist >= interval && j > 1) {
        dist -= interval
        out.push(stroke[j])
      }
    }
    if (out.length === 1) out.push(stroke[stroke.length - 1])
    else if (dist > 0.75 * interval) out.push(stroke[stroke.length - 1])
    return out
  })
}

function endPointDistance(p1, p2) {
  const l1 = p1 === undefined ? 0 : p1.length
  const l2 = p2 === undefined ? 0 : p2.length
  if (l1 === 0 || l2 === 0) return 0
  let dist = Math.abs(p1[0][0] - p2[0][0]) + Math.abs(p1[0][1] - p2[0][1])
  dist += Math.abs(p1[l1 - 1][0] - p2[l2 - 1][0]) + Math.abs(p1[l1 - 1][1] - p2[l2 - 1][1])
  return dist
}

function initialDistance(p1, p2) {
  const lmin = Math.min(p1.length, p2.length)
  const lmax = Math.max(p1.length, p2.length)
  let dist = 0
  for (let i = 0; i < lmin; i += 1) dist += Math.abs(p1[i][0] - p2[i][0]) + Math.abs(p1[i][1] - p2[i][1])
  return dist * (lmax / lmin)
}

// [k1, k2, n, m]: the pattern with more strokes first, n >= m their stroke counts.
function getLargerAndSize(p1, p2) {
  const l1 = p1 === undefined ? 0 : p1.length
  const l2 = p2 === undefined ? 0 : p2.length
  return l1 < l2 ? [p2, p1, l2, l1] : [p1, p2, l1, l2]
}

function wholeWholeDistance(p1, p2) {
  const a = getLargerAndSize(p1, p2)
  let dist = 0
  for (let i = 0; i < a[3]; i += 1) {
    const j = parseInt(parseInt(a[2] / a[3]) * i)
    dist += Math.abs(a[0][j][0] - a[1][i][0]) + Math.abs(a[0][j][1] - a[1][i][1])
  }
  return parseInt(dist / a[3])
}

function initStrokeMap(p1, p2, metric) {
  const a = getLargerAndSize(p1, p2)
  const map = new Array(a[2]).fill(-1)
  const free = new Array(a[2]).fill(true)
  for (let i = 0; i < a[3]; i += 1) {
    let minDist = 10000000
    let minJ = -1
    for (let j = 0; j < a[2]; j += 1) {
      if (free[j]) {
        const d = metric(a[0][j], a[1][i])
        if (d < minDist) {
          minDist = d
          minJ = j
        }
      }
    }
    free[minJ] = false
    map[minJ] = i
  }
  return map
}

function getMap(p1, p2, metric) {
  const a = getLargerAndSize(p1, p2)
  const map = initStrokeMap(a[0], a[1], metric)
  for (let l = 0; l < 3; l += 1) {
    for (let i = 0; i < map.length; i += 1) {
      if (map[i] === -1) continue
      let dii = metric(a[0][i], a[1][map[i]])
      for (let j = 0; j < map.length; j += 1) {
        if (map[i] === -1) continue
        if (map[j] !== -1) {
          const djj = metric(a[0][j], a[1][map[j]])
          const dij = metric(a[0][j], a[1][map[i]])
          const dji = metric(a[0][i], a[1][map[j]])
          if (dji + dij < dii + djj) {
            const mapj = map[j]
            map[j] = map[i]
            map[i] = mapj
            dii = dij
          }
        } else {
          const dij = metric(a[0][j], a[1][map[i]])
          if (dij < dii) {
            map[j] = map[i]
            map[i] = -1
            dii = dij
          }
        }
      }
    }
  }
  return map
}

function completeMap(p1, p2, metric, map) {
  const a = getLargerAndSize(p1, p2)
  if (!map.includes(-1)) return map
  // Complete at the end (as the original: `map[map.length]` starts undefined, so nothing happens
  // unless the map ends with unassigned strokes).
  let lastUnassigned = map[map.length]
  let mapLastTo = -1
  for (let i = map.length - 1; i >= 0; i -= 1) {
    if (map[i] === -1) lastUnassigned = i
    else {
      mapLastTo = map[i]
      break
    }
  }
  for (let i = lastUnassigned; i < map.length; i += 1) map[i] = mapLastTo
  // Complete at the beginning.
  let firstUnassigned = -1
  let mapFirstTo = -1
  for (let i = 0; i < map.length; i += 1) {
    if (map[i] === -1) firstUnassigned = i
    else {
      mapFirstTo = map[i]
      break
    }
  }
  for (let i = 0; i <= firstUnassigned; i += 1) map[i] = mapFirstTo
  // The remaining unassigned strokes: where to split between their two neighbours.
  for (let i = 0; i < map.length; i += 1) {
    if (i + 1 < map.length && map[i + 1] === -1) {
      const start = i
      let stop = i + 1
      while (stop < map.length && map[stop] === -1) stop += 1
      let div = start
      let maxDist = 1000000
      for (let j = start; j < stop; j += 1) {
        let ab = a[0][start]
        for (let k = start + 1; k <= j; k += 1) ab = ab.concat(a[0][k])
        let bc = a[0][j + 1]
        for (let k = j + 2; k <= stop; k += 1) bc = bc.concat(a[0][k])
        const d = metric(ab, a[1][map[start]]) + metric(bc, a[1][map[stop]])
        if (d < maxDist) {
          div = j
          maxDist = d
        }
      }
      for (let j = start; j <= div; j += 1) map[j] = map[start]
      for (let j = div + 1; j < stop; j += 1) map[j] = map[stop]
    }
  }
  return map
}

function computeDistance(p1, p2, metric, map) {
  const a = getLargerAndSize(p1, p2)
  let dist = 0
  let idx = 0
  while (idx < a[2]) {
    const strokeIdx = a[1][map[idx]]
    const start = idx
    let stop = start + 1
    while (stop < map.length && map[stop] === map[idx]) stop += 1
    let concat = a[0][start]
    for (let k = start + 1; k < stop; k += 1) concat = concat.concat(a[0][k])
    dist += metric(strokeIdx, concat)
    idx = stop
  }
  return dist
}

function computeWholeDistanceWeighted(p1, p2, map) {
  const a = getLargerAndSize(p1, p2)
  let dist = 0
  let idx = 0
  while (idx < a[2]) {
    const strokeIdx = a[1][map[idx]]
    const start = idx
    let stop = start + 1
    while (stop < map.length && map[stop] === map[idx]) stop += 1
    let concat = a[0][start]
    for (let k = start + 1; k < stop; k += 1) concat = concat.concat(a[0][k])
    let d = wholeWholeDistance(strokeIdx, concat)
    if (stop > start + 1) {
      let mm = strokeIdx === undefined ? 0 : strokeIdx.length
      let nn = concat.length
      if (nn < mm) [nn, mm] = [mm, nn]
      d *= nn / mm
    }
    dist += d
    idx = stop
  }
  return dist
}

function coarseClassification(input, patterns) {
  const n = input.length
  const out = []
  for (let i = 0; i < patterns.length; i += 1) {
    const count = patterns[i][1]
    if (n < count + 2 && n > count - 3) {
      const ref = patterns[i][2]
      let map = getMap(ref, input, endPointDistance)
      map = completeMap(ref, input, endPointDistance, map)
      const dist = computeDistance(ref, input, endPointDistance, map)
      let m = count
      let k = ref.length
      if (k < m) [k, m] = [m, k]
      out.push([i, dist * (m / k)])
    }
  }
  return out.sort((x, y) => x[1] - y[1])
}

function fineClassification(input, candidates, patterns) {
  const n = input.length
  const out = []
  for (let i = 0; i < Math.min(candidates.length, 100); i += 1) {
    const j = candidates[i][0]
    const count = patterns[j][1]
    const ref = patterns[j][2]
    if (n < count + 2 && n > count - 3) {
      let map = getMap(ref, input, initialDistance)
      map = completeMap(ref, input, wholeWholeDistance, map)
      let dist = computeWholeDistanceWeighted(ref, input, map)
      dist /= Math.min(ref.length, n)
      out.push([j, dist])
    }
  }
  return out.sort((x, y) => x[1] - y[1])
}

// strokes: [[[x, y], ...], ...] in any coordinate space (normalised here); patterns: [[char, n, strokes]].
// -> the best candidates, closest first: [{char, distance}] (at most `limit`, 10 like the original).
export function recognize(strokes, patterns, limit = 10) {
  const drawn = (strokes ?? []).filter((s) => s.length > 0)
  if (!drawn.length || !patterns?.length) return []
  const features = extractFeatures(momentNormalize(drawn), 20)
  const coarse = coarseClassification(features, patterns)
  return fineClassification(features, coarse, patterns)
    .slice(0, limit)
    .map(([j, distance]) => ({ char: patterns[j][0], distance }))
}
