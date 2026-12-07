// Et maintenant ? (docs/superpowers/specs/2026-12-03-et-maintenant-design.md): after the day's session, Home shows
// up to three suggestions from GET /api/suggestions. The server picks them (rules and features never tried); this file
// only turns one into its words: i18n keys next.<id>.text / next.<id>.button for a useful one, and the Labo's
// one-line description lab.<feature>.line with "Essayer" for a feature to discover.

export const SUGGESTION_FEATURE = 'suggestions' // the `feature` of suggestion_shown / suggestion_click

export const USEFUL_IDS = ['kon_extra', 'vigil', 'episode', 'twins', 'write', 'scene', 'kanji_missed', 'dojo', 'jlpt_first', 'jlpt_retest']
export const DISCOVER_FEATURES = ['kanji', 'twins', 'writing', 'speaking', 'jlpt', 'survival', 'ear_dojo']

// The words of one suggestion, as i18n keys and their values; null for an id this version does not know
// (a newer server): it is left out rather than shown without words.
export function suggestionWords(item) {
  if (!item || typeof item !== 'object') return null
  if (item.kind === 'discover') {
    if (!DISCOVER_FEATURES.includes(item.feature)) return null
    return {
      kind: 'next.discover',
      name: `lab.${item.feature}.name`,
      text: `lab.${item.feature}.line`,
      vars: {},
      button: 'next.try',
    }
  }
  if (item.kind === 'useful' && USEFUL_IDS.includes(item.id)) {
    return { kind: 'next.useful', name: null, text: `next.${item.id}.text`, vars: item.vars ?? {}, button: `next.${item.id}.button` }
  }
  return null
}

// The suggestions Home can show: known ones, with an app link, at most three.
export function shownSuggestions(items) {
  if (!Array.isArray(items)) return []
  return items.filter((s) => suggestionWords(s) && typeof s.href === 'string' && s.href.startsWith('#/')).slice(0, 3)
}

export const withoutSuggestion = (items, id) => (items ?? []).filter((s) => s.id !== id)

// Is one of them the evening vigil, or the scene of a story read lately? Home then hides its own card for it.
export const hasSuggestion = (items, id) => shownSuggestions(items).some((s) => s.id === id)
