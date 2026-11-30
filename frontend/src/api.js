export class ApiError extends Error {
  constructor(status, detail) {
    super(typeof detail === 'string' ? detail : `Erreur ${status}`)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}

async function request(method, path, body) {
  // redirect: 'manual' so an expired SSO session (redirect to the login page)
  // surfaces as an opaque redirect instead of a CORS failure that looks offline.
  const init = {
    method,
    credentials: 'same-origin',
    redirect: 'manual',
    headers: { Accept: 'application/json' },
  }
  if (body !== undefined) {
    init.headers['Content-Type'] = 'application/json'
    init.body = JSON.stringify(body)
  }
  let res
  try {
    res = await fetch(`/api${path}`, init)
  } catch {
    throw new ApiError(0, 'hors ligne')
  }
  if (res.type === 'opaqueredirect') throw new ApiError(401, 'session')
  let data = null
  const text = await res.text()
  if (text) {
    try {
      data = JSON.parse(text)
    } catch {
      data = text
    }
  }
  if (!res.ok) {
    const detail = data && typeof data === 'object' && 'detail' in data ? data.detail : data
    throw new ApiError(res.status, detail ?? res.statusText)
  }
  return data
}

// -> {display_name, new_per_day, placement_done}
export const getMe = () => request('GET', '/me')

// n: new words per day, 0 to 30 -> same shape as getMe
export const updateSettings = (n) => request('PATCH', '/me/settings', { new_per_day: n })

// -> {due: Card[], new: Card[], story: {slug, title_jp, title_fr, theme} | null, completed_today}
// Card: {card_id, is_new, item: {slug, jp, reading, meaning_fr, pos, example_jp, example_fr}, intervals: {"1".."4": seconds}}
export const startSession = () => request('POST', '/session/start')

// rating 1..4 -> {card_id, due, became_solid, solid_count}
export const review = (cardId, rating, durationMs) =>
  request('POST', '/reviews', { card_id: cardId, rating, duration_ms: durationMs ?? null })

// -> {days: bool[7], done, goal}
export const completeSession = () => request('POST', '/session/complete')

// -> {items: [{slug, jp, reading}]}
export const getPlacement = () => request('GET', '/placement')

// -> {known_count}
export const postPlacement = (known, unknown) => request('POST', '/placement', { known, unknown })

// -> [{slug, title_jp, title_fr, theme, level, read}]
export const listStories = () => request('GET', '/stories')

// -> {slug, title_jp, title_fr, theme, level, segments: [{t, r?, g?}], translation_fr, word_slugs, ...}
export const getStory = (slug) => request('GET', `/stories/${encodeURIComponent(slug)}`)

// -> {added}
export const finishStory = (slug, addWords) =>
  request('POST', `/stories/${encodeURIComponent(slug)}/finish`, { add_words: addWords })

// -> {solid, learning, total_reviews, retention_30d, week: {days, done, goal}, per_day: [{day, reviews}]}
export const getStats = () => request('GET', '/stats')
