import { useEffect, useState } from 'react'
import { getPitfalls, reviewPitfallsNow } from '../api.js'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import Art from '../components/Art.jsx'
import Icon from '../components/Icon.jsx'
import { errorMessage, SESSION_EXPIRED } from '../lib/errors.js'
import { markShared, pitfallCount, pitfallSlugs, sharedKanji } from '../lib/pitfalls.js'
import { frenchDate } from '../lib/stats.js'
import { go } from '../router.js'
import './Pitfalls.css'

function times(n) {
  return n > 1 ? `${n} fois` : '1 fois'
}

function lastSeen(iso) {
  const day = frenchDate(String(iso ?? '').slice(0, 10))
  return day ? `Dernière fois le ${day}` : null
}

// One word of a confused pair: kanji (shared ones underlined), reading, meaning, example.
function WordPanel({ item, shared }) {
  return (
    <div className="pitfall-word">
      <p className="pitfall-word__jp" lang="ja">
        {markShared(item.jp, shared).map((run, i) =>
          run.shared ? (
            <span key={i} className="pitfall-word__shared">
              {run.text}
            </span>
          ) : (
            run.text
          ),
        )}
      </p>
      {item.reading && item.reading !== item.jp && (
        <p className="pitfall-word__reading" lang="ja">
          {item.reading}
        </p>
      )}
      <p className="pitfall-word__meaning">{item.meaning_fr}</p>
      {item.example_jp && (
        <div className="pitfall-word__example">
          <p lang="ja">{item.example_jp}</p>
          {item.example_fr && <p className="pitfall-word__example-fr">{item.example_fr}</p>}
        </div>
      )}
    </div>
  )
}

function Confusion({ entry }) {
  const shared = sharedKanji(entry.item.jp, entry.confused_with.jp)
  const when = lastSeen(entry.last_at)
  return (
    <li className="card pitfall">
      <div className="pitfall__pair">
        <WordPanel item={entry.item} shared={shared} />
        <WordPanel item={entry.confused_with} shared={shared} />
      </div>
      <p className="pitfall__count">
        Tu as confondu <strong>{times(entry.count)}</strong>
        {shared.size > 0 && (
          <span className="pitfall__shared-note">
            {' '}
            · même kanji : <span lang="ja">{[...shared].join(' ')}</span>
          </span>
        )}
      </p>
      {when && <p className="pitfall__when">{when}</p>}
    </li>
  )
}

function Repeated({ entry }) {
  const { item } = entry
  const when = lastSeen(entry.last_at)
  return (
    <li className="card pitfall pitfall--repeated">
      <div className="pitfall__head">
        <p className="pitfall__jp" lang="ja">
          {item.jp}
        </p>
        <p className="pitfall__meaning">{item.meaning_fr}</p>
      </div>
      <p className="pitfall__answers">
        <span className="visually-hidden">Tu tapes souvent </span>
        <del className="pitfall__typed" lang="ja">
          {entry.typed}
        </del>
        <span className="visually-hidden">, la bonne lecture est </span>
        <span className="pitfall__right" lang="ja">
          {item.reading}
        </span>
      </p>
      <p className="pitfall__count">
        Même erreur <strong>{times(entry.count)}</strong>
      </p>
      {when && <p className="pitfall__when">{when}</p>}
    </li>
  )
}

export default function Pitfalls() {
  const [data, setData] = useState(null)
  const [banner, setBanner] = useState('')
  const [attempt, setAttempt] = useState(0)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    let ignore = false
    getPitfalls()
      .then((result) => {
        if (ignore) return
        setData(result)
        setBanner('')
      })
      .catch((error) => !ignore && setBanner(errorMessage(error)))
    return () => {
      ignore = true
    }
  }, [attempt])

  const reviewNow = async () => {
    setBusy(true)
    try {
      await reviewPitfallsNow(pitfallSlugs(data))
      go('/session')
    } catch (error) {
      setBanner(errorMessage(error))
      setBusy(false)
    }
  }

  const confusions = data?.confusions ?? []
  const repeated = data?.repeated ?? []

  return (
    <main className="pitfalls">
      <header className="pitfalls__head">
        <a href="#/progress" className="pitfalls__back" aria-label="Retour à la progression">
          <Icon name="chevron-left" size={22} />
        </a>
        <div className="pitfalls__title">
          <span lang="ja" className="pitfalls__title-jp" aria-hidden="true">
            罠
          </span>
          <h1 className="pitfalls__title-fr">Tes pièges</h1>
        </div>
      </header>

      <Banner
        action={
          banner === SESSION_EXPIRED ? (
            <Button variant="paper" size="sm" onClick={() => window.location.reload()}>
              Recharger
            </Button>
          ) : data === null ? (
            <Button variant="paper" size="sm" onClick={() => setAttempt((n) => n + 1)}>
              Réessayer
            </Button>
          ) : null
        }
      >
        {banner}
      </Banner>

      {data === null && !banner && <p className="muted">On cherche tes pièges…</p>}

      {data && pitfallCount(data) === 0 && (
        <p className="pitfalls__empty">
          <Art name="kon-done" className="pitfalls__empty-kon" decorative />
          Aucun piège pour l'instant. Ils apparaissent quand une même erreur revient au moins deux fois.
        </p>
      )}

      {data && pitfallCount(data) > 0 && (
        <>
          <div className="pitfalls__kon">
            <Art name="kon-again" decorative />
            <p className="pitfalls__intro">
              Les erreurs qui reviennent. Une faute isolée ne compte pas. Kon les a notées pour qu'on les travaille
              ensemble.
            </p>
          </div>

          {confusions.length > 0 && (
            <section className="pitfalls__section" aria-labelledby="confusions-title">
              <h2 id="confusions-title" className="pitfalls__section-title">
                Mots que tu confonds
              </h2>
              <ul className="pitfalls__list">
                {confusions.map((entry) => (
                  <Confusion key={`${entry.item.slug}-${entry.confused_with.slug}`} entry={entry} />
                ))}
              </ul>
            </section>
          )}

          {repeated.length > 0 && (
            <section className="pitfalls__section" aria-labelledby="repeated-title">
              <h2 id="repeated-title" className="pitfalls__section-title">
                Lectures qui résistent
              </h2>
              <ul className="pitfalls__list">
                {repeated.map((entry) => (
                  <Repeated key={`${entry.item.slug}-${entry.typed}`} entry={entry} />
                ))}
              </ul>
            </section>
          )}

          <Button variant="primary" size="lg" block onClick={reviewNow} disabled={busy}>
            Réviser ces mots maintenant
          </Button>
        </>
      )}
    </main>
  )
}
