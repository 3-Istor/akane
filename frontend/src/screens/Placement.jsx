import { useEffect, useState } from 'react'
import { getPlacement, postPlacement } from '../api.js'
import { announceUnlocked } from '../lib/unlocked.js'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import Icon from '../components/Icon.jsx'
import Segments from '../components/Segments.jsx'
import { errorMessage } from '../lib/errors.js'
import { placementLists } from '../lib/placement.js'
import { go } from '../router.js'
import './Placement.css'

const ANSWERS = [
  { value: 'known', label: 'Je connais', variant: 'primary' },
  { value: 'recognized', label: 'Je reconnais', variant: 'paper' },
  { value: 'unknown', label: 'Je ne connais pas', variant: 'indigo' },
]

// One word at a time: "Je connais" / "Je reconnais" / "Je ne connais pas". Sends everything at the end.
export default function Placement() {
  const [items, setItems] = useState(null)
  const [answers, setAnswers] = useState([]) // [{slug, answer: 'known' | 'recognized' | 'unknown'}]
  const [banner, setBanner] = useState('')
  const [sending, setSending] = useState(false)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let ignore = false
    getPlacement()
      .then((data) => {
        if (!ignore) {
          setItems(data?.items ?? [])
          setBanner('')
        }
      })
      .catch((error) => {
        if (!ignore) setBanner(errorMessage(error))
      })
    return () => {
      ignore = true
    }
  }, [attempt])

  const send = async (given) => {
    setSending(true)
    try {
      const { known, unknown, recognized } = placementLists(given)
      const result = await postPlacement(known, unknown, recognized)
      announceUnlocked(result?.unlocked)
      go('/')
    } catch (error) {
      // Answers are kept: the same button sends them again.
      setBanner(errorMessage(error))
      setSending(false)
    }
  }

  const answer = (value) => {
    if (sending || !items) return
    const item = items[answers.length]
    if (!item) return
    const given = [...answers, { slug: item.slug, answer: value }]
    setAnswers(given)
    if (given.length >= items.length) send(given)
  }

  const total = items?.length ?? 0
  const finished = items !== null && answers.length >= total
  const item = items?.[answers.length]

  return (
    <main className="placement">
      <header className="placement__head">
        <a href="#/" className="placement__back" aria-label="Retour à l'accueil">
          <Icon name="chevron-left" size={22} />
        </a>
        <h1 className="placement__title">Test de placement</h1>
        {items && total > 0 && (
          <span className="placement__count">
            {Math.min(answers.length + 1, total)} / {total}
          </span>
        )}
      </header>

      {items && total > 0 && <Segments total={total} done={answers.length} label="Mots du test" />}

      <Banner>{banner}</Banner>

      {items === null && !banner && <p className="muted">On choisit quelques mots…</p>}
      {items === null && banner && (
        <Button variant="paper" onClick={() => setAttempt((n) => n + 1)}>
          Réessayer
        </Button>
      )}

      {items && !finished && item && (
        <>
          <p className="placement__intro muted">
            Tu connais ce mot ? « Je reconnais » si tu le comprends sans en être sûr. Réponds franchement, c'est juste
            pour ne pas te faire réviser ce que tu sais déjà.
          </p>
          <section className="card placement__card" aria-live="polite">
            <p className="placement__word" lang="ja">
              {item.jp}
            </p>
            {item.reading && item.reading !== item.jp && (
              <p className="placement__reading" lang="ja">
                {item.reading}
              </p>
            )}
          </section>
          <div className="placement__answers">
            {ANSWERS.map((a) => (
              <Button key={a.value} variant={a.variant} block onClick={() => answer(a.value)} disabled={sending}>
                {a.label}
              </Button>
            ))}
          </div>
          <button
            type="button"
            className="link-action placement__skip"
            onClick={() => send(answers)}
            disabled={sending}
            aria-label="Passer la suite du test"
          >
            Passer
          </button>
        </>
      )}

      {items && finished && (
        <div className="placement__end">
          <p className="placement__end-title">{total === 0 ? 'Pas de mots à tester pour le moment.' : "Merci, c'est noté."}</p>
          {total === 0 || banner ? (
            <Button variant="primary" block onClick={() => send(answers)} disabled={sending}>
              {total === 0 ? "Retour à l'accueil" : 'Envoyer mes réponses'}
            </Button>
          ) : (
            <p className="muted">On enregistre tes réponses…</p>
          )}
        </div>
      )}
    </main>
  )
}
