import Art from './components/Art.jsx'
import { useRoute } from './router.js'
import Home from './screens/Home.jsx'
import Pitfalls from './screens/Pitfalls.jsx'
import Placement from './screens/Placement.jsx'
import Progress from './screens/Progress.jsx'
import Session from './screens/Session.jsx'
import Stories from './screens/Stories.jsx'
import Story from './screens/Story.jsx'

function NotFound() {
  return (
    <main className="not-found">
      <Art name="kon-again" className="not-found__kon" decorative />
      <h1>Page introuvable</h1>
      <p className="muted">Cette page n'existe pas, ou plus.</p>
      <a href="#/" className="link-action">
        Retour à l'accueil
      </a>
    </main>
  )
}

export default function App() {
  const { name, params } = useRoute()
  if (name === 'home') return <Home />
  if (name === 'session') return <Session />
  if (name === 'placement') return <Placement />
  if (name === 'stories') return <Stories />
  if (name === 'story') return <Story key={params.slug} slug={params.slug} />
  if (name === 'progress') return <Progress />
  if (name === 'pitfalls') return <Pitfalls />
  return <NotFound />
}
