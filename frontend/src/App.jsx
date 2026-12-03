import Art from './components/Art.jsx'
import TabBar, { tabFor } from './components/TabBar.jsx'
import Unlocked from './components/Unlocked.jsx'
import { useEffect } from 'react'
import { getMe } from './api.js'
import { useT } from './i18n/index.js'
import { track } from './lib/track.js'
import { useRoute } from './router.js'
import Dojo from './screens/Dojo.jsx'
import Home from './screens/Home.jsx'
import Jlpt from './screens/Jlpt.jsx'
import JlptDrill from './screens/JlptDrill.jsx'
import JlptTest from './screens/JlptTest.jsx'
import Kanji from './screens/Kanji.jsx'
import Ideas from './screens/Ideas.jsx'
import Labo from './screens/Labo.jsx'
import Pitfalls from './screens/Pitfalls.jsx'
import Place from './screens/Place.jsx'
import Placement from './screens/Placement.jsx'
import Profile from './screens/Profile.jsx'
import Progress from './screens/Progress.jsx'
import Session from './screens/Session.jsx'
import Stories from './screens/Stories.jsx'
import Story from './screens/Story.jsx'
import Survival from './screens/Survival.jsx'
import Scene from './screens/Scene.jsx'
import Scenes from './screens/Scenes.jsx'
import Vigil from './screens/Vigil.jsx'
import Village from './screens/Village.jsx'
import Villager from './screens/Villager.jsx'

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
  if (name === 'progress') return <Progress />
  if (name === 'pitfalls') return <Pitfalls />
  if (name === 'profile') return <Profile />
  if (name === 'labo') return <Labo />
  if (name === 'dojo') return <Dojo />
  if (name === 'jlpt') return <Jlpt />
  if (name === 'jlptTest') return <JlptTest />
  if (name === 'jlptDrill') return <JlptDrill key={params.section} section={params.section} />
  if (name === 'village') return <Village />
  if (name === 'place') return <Place />
  if (name === 'ideas') return <Ideas />
  if (name === 'villager') return <Villager key={params.id} id={params.id} />
  if (name === 'kanjiList') return <Kanji />
  if (name === 'kanji') return <Kanji key={params.char} char={params.char} />
  if (name === 'vigil') return <Vigil />
  if (name === 'survival') return <Survival />
  if (name === 'scenes') return <Scenes />
  if (name === 'scene') return <Scene key={params.slug} slug={params.slug} />
  return <NotFound />
}

export default function App() {
  // Every screen re-renders with the app when the language changes.
  useT()
  const { name, params } = useRoute()
  // The profile's language, whatever screen opens first (getMe applies it).
  useEffect(() => {
    getMe().catch(() => {})
  }, [])
  // Usage measure: one screen_view per screen shown (sent in batches, never in the way).
  useEffect(() => {
    track('screen_view', { props: { screen: name } })
  }, [name])
  const tab = tabFor(name)
  // The seals toast lives above the screens, so it survives a navigation (placement -> home).
  return (
    <>
      <Screen name={name} params={params} />
      {tab && <TabBar active={tab} />}
      <Unlocked />
    </>
  )
}
