// The four tabs of the app and the tab each route lights (design: docs/superpowers/specs/2026-12-05-rangement.md).
// Kept apart from components/TabBar.jsx so the router and lib/motion.js read them without React.

export const TABS = [
  { route: 'home', href: '#/', icon: 'home', label: 'tab.today' },
  { route: 'stories', href: '#/stories', icon: 'book', label: 'tab.read' },
  { route: 'practice', href: '#/pratiquer', icon: 'brush', label: 'tab.practice' },
  { route: 'me', href: '#/moi', icon: 'person', label: 'tab.me' },
]

// Screens that show the bar, and the tab each one lights. Focus screens (session, story, placement, the dojo, the
// JLPT test, the vigil, the world...) have none: they are activities, entered and left.
const TAB_OF = {
  home: 'home',
  survival: 'practice',

  stories: 'stories',
  episodes: 'stories',

  practice: 'practice',
  mistakes: 'practice',
  pitfalls: 'practice',
  jlpt: 'practice',
  kanjiList: 'practice',
  kanji: 'practice',
  writing: 'practice',
  writingDictation: 'practice',
  writingSentence: 'practice',
  writingPath: 'practice',
  writingKanji: 'practice',
  writingExpressions: 'practice',
  twins: 'practice',
  twin: 'practice',
  atelier: 'practice',
  scenes: 'practice',
  kanaTable: 'practice',

  me: 'me',
  settings: 'me',
  labo: 'me',
  admin: 'me',
  profile: 'me',
  village: 'me',
  place: 'me',
  ideas: 'me',
  villager: 'me',
  bilan: 'me',
  bilanView: 'me',
  bilanWord: 'me',
  quartiers: 'me',
  carnet: 'me',
  news: 'me',
}

export function tabFor(routeName) {
  return TAB_OF[routeName] ?? null
}

// The position of a route's tab in the bar (-1: none), for the direction of a tab change.
export function tabIndex(routeName) {
  const tab = tabFor(routeName)
  return TABS.findIndex((x) => x.route === tab)
}

// How deep a screen sits: 0 a tab's own screen, 1 a screen under a tab, 2 an activity without the bar.
export function depthOf(routeName) {
  if (TABS.some((x) => x.route === routeName)) return 0
  return tabFor(routeName) ? 1 : 2
}
