// Helpers of the "Tes pièges" screen.

const HAN = /\p{Script=Han}/u

export function isKanji(char) {
  return HAN.test(char) && char !== '々'
}

// Kanji written in both words: 日本 / 本日 -> Set {日, 本}.
export function sharedKanji(a, b) {
  const other = new Set([...(b ?? '')].filter(isKanji))
  return new Set([...(a ?? '')].filter((c) => isKanji(c) && other.has(c)))
}

// jp and the shared kanji -> runs [{text, shared}], neighbours of the same kind merged.
export function markShared(jp, shared) {
  const runs = []
  for (const c of jp ?? '') {
    const on = shared.has(c)
    const last = runs[runs.length - 1]
    if (last && last.shared === on) last.text += c
    else runs.push({ text: c, shared: on })
  }
  return runs
}

// Pitfalls payload -> slugs of every word listed (confused pairs included), each once, in order.
export function pitfallSlugs(data) {
  const slugs = []
  const add = (item) => {
    if (item?.slug && !slugs.includes(item.slug)) slugs.push(item.slug)
  }
  for (const c of data?.confusions ?? []) {
    add(c.item)
    add(c.confused_with)
  }
  for (const r of data?.repeated ?? []) add(r.item)
  return slugs
}

// Number of pitfalls (confusions and repeated errors) for the Progress link.
export function pitfallCount(data) {
  return (data?.confusions?.length ?? 0) + (data?.repeated?.length ?? 0)
}
