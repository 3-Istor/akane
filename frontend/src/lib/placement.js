// [{slug, answer}] -> the three lists of POST /api/placement.
export function placementLists(given) {
  const pick = (value) => given.filter((a) => a.answer === value).map((a) => a.slug)
  return { known: pick('known'), unknown: pick('unknown'), recognized: pick('recognized') }
}
