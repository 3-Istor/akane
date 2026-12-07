import Art from './components/Art.jsx'
import { warmRouteArt } from './components/FlatScene.jsx'
import TabBar, { tabFor } from './components/TabBar.jsx'
import Unlocked from './components/Unlocked.jsx'
import { Suspense, useEffect } from 'react'
import { getMe } from './api.js'
import { loadAudioVersions } from './lib/audio.js'
import { useT } from './i18n/index.js'
import { PATH_VIEW } from './lib/bilan.js'
import { screen } from './lib/chunks.js'
import { prefetchTab } from './lib/kept.js'
import { armMusic, setMusicRoute } from './lib/music.js'
import { setTimeRoute, startTimeMeter } from './lib/timeMeter.js'
import { track } from './lib/track.js'
import { parsePath, setRoutePreparer, useRoute } from './router.js'
import Home from './screens/Home.jsx'

// Every screen but Home comes in its own chunk, loaded the first time it is opened (the first route before the first
// render, see preloadRoute; the usual next ones once the first screen is drawn, see prefetchScreens): the first load
// carries only what Home needs.
const Admin = screen(() => import('./screens/Admin.jsx'))
const Bilan = screen(() => import('./screens/Bilan.jsx'))
// Le carnet de Kon and its petit plus: each in its own chunk.
const Carnet = screen(() => import('./screens/Carnet.jsx'))
const KonExtra = screen(() => import('./screens/KonExtra.jsx'))
// Les nouveautés: its own chunk, with its texts.
const News = screen(() => import('./screens/News.jsx'))
const Dojo = screen(() => import('./screens/Dojo.jsx'))
const Episode = screen(() => import('./screens/Episode.jsx'))
const Episodes = screen(() => import('./screens/Episodes.jsx'))
const Jlpt = screen(() => import('./screens/Jlpt.jsx'))
const JlptDrill = screen(() => import('./screens/JlptDrill.jsx'))
const JlptTest = screen(() => import('./screens/JlptTest.jsx'))
const Kanji = screen(() => import('./screens/Kanji.jsx'))
// Débutants: le chemin des kana and its table.
const KanaPath = screen(() => import('./screens/KanaPath.jsx'))
const Ideas = screen(() => import('./screens/Ideas.jsx'))
const Labo = screen(() => import('./screens/Labo.jsx'))
const Me = screen(() => import('./screens/Me.jsx'))
const Mistakes = screen(() => import('./screens/Mistakes.jsx'))
// Le monde: its chunk, and PixiJS in another one loaded by it, only when the world is opened.
const Monde = screen(() => import('./screens/Monde.jsx'))
const Pitfalls = screen(() => import('./screens/Pitfalls.jsx'))
const Place = screen(() => import('./screens/Place.jsx'))
const Placement = screen(() => import('./screens/Placement.jsx'))
const Practice = screen(() => import('./screens/Practice.jsx'))
const Profile = screen(() => import('./screens/Profile.jsx'))
const Quartiers = screen(() => import('./screens/Quartiers.jsx'))
const Session = screen(() => import('./screens/Session.jsx'))
const Settings = screen(() => import('./screens/Settings.jsx'))
const Stories = screen(() => import('./screens/Stories.jsx'))
const Story = screen(() => import('./screens/Story.jsx'))
const Survival = screen(() => import('./screens/Survival.jsx'))
const Twins = screen(() => import('./screens/Twins.jsx'))
const Atelier = screen(() => import('./screens/Atelier.jsx'))
const Scene = screen(() => import('./screens/Scene.jsx'))
const Scenes = screen(() => import('./screens/Scenes.jsx'))
const Vigil = screen(() => import('./screens/Vigil.jsx'))
const Village = screen(() => import('./screens/Village.jsx'))
const Villager = screen(() => import('./screens/Villager.jsx'))
// Écrire pour de vrai: the pad and its recogniser load in their own chunks, only on the writing screens.
const Writing = screen(() => import('./screens/Writing.jsx'))

// The screen of each route name (Home is in the main chunk).
export const ROUTE_SCREENS = {
  session: Session,
  placement: Placement,
  stories: Stories,
  story: Story,
  practice: Practice,
  mistakes: Mistakes,
  me: Me,
  settings: Settings,
  labo: Labo,
  admin: Admin,
  pitfalls: Pitfalls,
  profile: Profile,
  dojo: Dojo,
  jlpt: Jlpt,
  jlptTest: JlptTest,
  jlptDrill: JlptDrill,
  jlptListening: JlptDrill,
  village: Village,
  place: Place,
  ideas: Ideas,
  villager: Villager,
  kanjiList: Kanji,
  kanji: Kanji,
  vigil: Vigil,
  survival: Survival,
  twins: Twins,
  twin: Twins,
  atelier: Atelier,
  atelierLesson: Atelier,
  scenes: Scenes,
  scene: Scene,
  writing: Writing,
  writingDictation: Writing,
  writingSentence: Writing,
  writingPath: Writing,
  writingKanji: Writing,
  writingExpressions: Writing,
  bilan: Bilan,
  bilanView: Bilan,
  bilanWord: Bilan,
  monde: Monde,
  quartiers: Quartiers,
  carnet: Carnet,
  konExtra: KonExtra,
  news: News,
  episodes: Episodes,
  episode: Episode,
  kana: KanaPath,
  kanaTable: KanaPath,
}

// The chunk of the screen the page opens on, fetched before the first render (main.jsx) so it is drawn at once.
export function preloadRoute(hash = window.location.hash) {
  return ROUTE_SCREENS[parsePath(hash).name]?.preload() ?? Promise.resolve()
}

// A move to a screen waits for its chunk (at most 400 ms, router.js), so the View Transition shows the screen itself.
// A tab's data too (lib/kept.js), within the same 400 ms: the screen is drawn with it inside the move.
// The flat picture it draws (the quarters map, the village square) is fetched meanwhile, never waited for.
setRoutePreparer((route) => {
  warmRouteArt(route.name)
  return Promise.all([ROUTE_SCREENS[route.name]?.preload(), prefetchTab(route.name)])
})

// The screens opened most from Home, fetched once the first screen is drawn and the network is quiet, so a tap
// does not wait for its chunk. The others (Labo's tests, the JLPT, the dojo...) come when opened.
const AHEAD = [Session, Stories, Story, Practice, Me]

function prefetchScreens() {
  const run = () => {
    AHEAD.forEach((s) => s.preload())
    // The field measures (lib/rum.js, its own small chunk): how fast Akane is on this device, for the dashboard.
    import('./lib/rum.js')
      .then(({ startRum }) => startRum({ entry: new URL(import.meta.url).pathname }))
      .catch(() => {})
    // The service worker (lib/sw.js) once those are on their way: its install fetches the rest of the app shell,
    // the files already fetched coming from the browser's cache.
    // Its own small chunk; this page's main chunk (this module's file) tells the worker's version apart.
    if (import.meta.env.PROD) {
      const entry = new URL(import.meta.url).pathname
      window.setTimeout(() => {
        import('./lib/sw.js')
          .then(({ startServiceWorker }) => startServiceWorker({ entry, currentRoute: () => parsePath(window.location.hash).name }))
          .catch(() => {})
      }, 1500)
    }
  }
  const idle = () =>
    window.setTimeout(() => {
      if (typeof window.requestIdleCallback === 'function') window.requestIdleCallback(run, { timeout: 3000 })
      else run()
    }, 1500)
  if (document.readyState === 'complete') idle()
  else window.addEventListener('load', idle, { once: true })
}


function LazyWriting({ view }) {
  const t = useT()
  return (
    <Suspense fallback={<main className="kanji-screen"><p className="kanji-screen__intro">{t('writing.loading')}</p></main>}>
      <Writing view={view} />
    </Suspense>
  )
}

function NotFound() {
  const t = useT()
  return (
    <main className="not-found">
      <Art name="kon-again" className="not-found__kon" decorative />
      <h1>{t('notFound.title')}</h1>
      <p className="muted">{t('notFound.text')}</p>
      <a href="#/" className="link-action">
        {t('common.backHome')}
      </a>
    </main>
  )
}

function Screen({ name, params }) {
  if (name === 'home') return <Home />
  if (name === 'session') return <Session />
  if (name === 'placement') return <Placement />
  if (name === 'stories') return <Stories />
  if (name === 'story') return <Story key={params.slug} slug={params.slug} />
  if (name === 'practice') return <Practice />
  if (name === 'mistakes') return <Mistakes />
  if (name === 'me') return <Me />
  if (name === 'settings') return <Settings />
  if (name === 'labo') return <Labo />
  if (name === 'admin') return <Admin />
  if (name === 'pitfalls') return <Pitfalls />
  if (name === 'profile') return <Profile />
  if (name === 'dojo') return <Dojo />
  if (name === 'jlpt') return <Jlpt />
  if (name === 'jlptTest') return <JlptTest />
  if (name === 'jlptListening') return <JlptDrill key="listening" section="listening" />
  if (name === 'jlptDrill') return <JlptDrill key={params.section} section={params.section} />
  if (name === 'village') return <Village />
  if (name === 'place') return <Place />
  if (name === 'ideas') return <Ideas />
  if (name === 'villager') return <Villager key={params.id} id={params.id} />
  if (name === 'kanjiList') return <Kanji />
  if (name === 'kanji') return <Kanji key={params.char} char={params.char} />
  if (name === 'vigil') return <Vigil />
  if (name === 'survival') return <Survival />
  if (name === 'writing') return <LazyWriting view="hub" />
  if (name === 'writingDictation') return <LazyWriting key={window.location.hash} view="dictation" />
  if (name === 'writingSentence') return <LazyWriting key={window.location.hash} view="sentence" />
  if (name === 'writingPath') return <LazyWriting view="path" />
  if (name === 'writingKanji') return <LazyWriting key={window.location.hash} view="kanji" />
  if (name === 'writingExpressions') return <LazyWriting view="expressions" />
  if (name === 'twins') return <Twins />
  if (name === 'twin') return <Twins key={params.key} groupKey={params.key} />
  if (name === 'atelier') return <Atelier />
  if (name === 'atelierLesson') return <Atelier key={params.char} char={params.char} />
  if (name === 'scenes') return <Scenes />
  if (name === 'scene') return <Scene key={params.slug} slug={params.slug} />
  if (name === 'bilan') return <Bilan view="overview" />
  if (name === 'bilanView') return <Bilan key={params.view} view={PATH_VIEW[params.view]} />
  if (name === 'bilanWord') return <Bilan key={params.slug} view="word" slug={params.slug} />
  if (name === 'monde') return <Monde />
  if (name === 'quartiers') return <Quartiers />
  if (name === 'carnet') return <Carnet />
  if (name === 'konExtra') return <KonExtra />
  if (name === 'news') return <News />
  if (name === 'episodes') return <Episodes />
  if (name === 'episode') return <Episode key={params.id} id={params.id} />
  if (name === 'kana') return <KanaPath />
  if (name === 'kanaTable') return <KanaPath table />
  return <NotFound />
}

export default function App() {
  // Every screen re-renders with the app when the language changes.
  useT()
  const { name, params } = useRoute()
  // The profile's language, whatever screen opens first (getMe applies it).
  useEffect(() => {
    // Home brings it in GET /api/home (lib/home.js): one request less on the usual first screen.
    if (parsePath(window.location.hash).name !== 'home') getMe().catch(() => {})
    prefetchScreens()
    // The version of each Japanese audio file, so a regenerated one is never replayed from an old cache.
    loadAudioVersions()
  }, [])
  // Usage measure: one screen_view per screen shown (sent in batches, never in the way).
  useEffect(() => {
    track('screen_view', { props: { screen: name } })
    // Temps passé: the active time goes to this screen's activity; the music hushes on listening screens.
    setTimeRoute(name)
    setMusicRoute(name)
  }, [name])
  // Started once, above the screens: the time meter, and the music left on last time (it waits for a first tap).
  useEffect(() => {
    startTimeMeter(name)
    armMusic()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])
  const tab = tabFor(name)
  // The seals toast lives above the screens, so it survives a navigation (placement -> home).
  return (
    <>
      {/* A screen's chunk takes a moment on the first visit only: the page stays empty rather than flash a loader. */}
      <Suspense fallback={<main aria-busy="true" />}>
        <Screen name={name} params={params} />
      </Suspense>
      {tab && <TabBar active={tab} />}
      <Unlocked />
    </>
  )
}
