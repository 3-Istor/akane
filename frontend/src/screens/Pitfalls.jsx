import { useEffect, useState } from 'react'
import { getPitfalls, reviewPitfallsNow } from '../api.js'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import Art from '../components/Art.jsx'
import Icon from '../components/Icon.jsx'
import { t, useT } from '../i18n/index.js'
import { errorMessage, sessionExpired } from '../lib/errors.js'
import { markShared, pitfallCount, pitfallSlugs, sharedKanji } from '../lib/pitfalls.js'
import { formatDay } from '../lib/stats.js'
import { go } from '../router.js'
import './Pitfalls.css'

function times(n) {
  return t('common.times', { n })
}

function lastSeen(iso) {
  const day = formatDay(String(iso ?? '').slice(0, 10))
  return day ? t('pitfalls.lastSeen', { date: day }) : null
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
  const t = useT()
  const shared = sharedKanji(entry.item.jp, entry.confused_with.jp)
  const when = lastSeen(entry.last_at)
  return (
    <li className="card pitfall">
      <div className="pitfall__pair">
        <WordPanel item={entry.item} shared={shared} />
        <WordPanel item={entry.confused_with} shared={shared} />
      </div>
      <p className="pitfall__count">
        {t('pitfalls.confused')} <strong>{times(entry.count)}</strong>
        {shared.size > 0 && (
          <span className="pitfall__shared-note">
            {' '}
            · {t('pitfalls.sameKanji')} <span lang="ja">{[...shared].join(' ')}</span>
          </span>
        )}
      </p>
      {when && <p className="pitfall__when">{when}</p>}
    </li>
  )
}

function Repeated({ entry }) {
  const t = useT()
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
        <span className="visually-hidden">{t('pitfalls.youOftenType')} </span>
        <del className="pitfall__typed" lang="ja">
          {entry.typed}
        </del>
        <span className="visually-hidden">{t('pitfalls.rightReading')} </span>
        <span className="pitfall__right" lang="ja">
          {item.reading}
        </span>
      </p>
      <p className="pitfall__count">
        {t('pitfalls.sameMistake')} <strong>{times(entry.count)}</strong>
      </p>
      {when && <p className="pitfall__when">{when}</p>}
    </li>
  )
}

// The lists come a few at a time: with months of history they made a page of 38,000 px, the button at its foot.
const FIRST = 10
const MORE = 20

function MoreButton({ shown, total, onMore }) {
  const t = useT()
  if (shown >= total) return null
  return (
    <button type="button" className="link-action pitfalls__more" onClick={onMore}>
      {t('pitfalls.more', { n: total - shown })}
    </button>
  )
}

export default function Pitfalls() {
  const t = useT()
  const [data, setData] = useState(null)
  const [banner, setBanner] = useState('')
  const [attempt, setAttempt] = useState(0)
  const [busy, setBusy] = useState(false)
  const [shownConfusions, setShownConfusions] = useState(FIRST)
  const [shownRepeated, setShownRepeated] = useState(FIRST)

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
        <a href="#/pratiquer/erreurs" className="pitfalls__back" aria-label={t('pitfalls.back')}>
          <Icon name="chevron-left" size={22} />
        </a>
        <div className="pitfalls__title">
          <span lang="ja" className="pitfalls__title-jp" aria-hidden="true">
            罠
          </span>
          <h1 className="pitfalls__title-fr">{t('pitfalls.title')}</h1>
        </div>
      </header>

      <Banner
        action={
          banner === sessionExpired() ? (
            <Button variant="paper" size="sm" onClick={() => window.location.reload()}>
              {t('common.reload')}
            </Button>
          ) : data === null ? (
            <Button variant="paper" size="sm" onClick={() => setAttempt((n) => n + 1)}>
              {t('common.retry')}
            </Button>
          ) : null
        }
      >
        {banner}
      </Banner>

      {data === null && !banner && <p className="muted">{t('pitfalls.loading')}</p>}

      {data && pitfallCount(data) === 0 && (
        <p className="pitfalls__empty">
          <Art name="kon-done" className="pitfalls__empty-kon" decorative />
          {t('pitfalls.empty')}
        </p>
      )}

      {data && pitfallCount(data) > 0 && (
        <>
          <div className="pitfalls__kon">
            <Art name="kon-again" decorative />
            <p className="pitfalls__intro">{t('pitfalls.intro')}</p>
          </div>

          {confusions.length > 0 && (
            <section className="pitfalls__section" aria-labelledby="confusions-title">
              <h2 id="confusions-title" className="pitfalls__section-title">
                {t('pitfalls.confusions')}
              </h2>
              <ul className="pitfalls__list">
                {confusions.slice(0, shownConfusions).map((entry) => (
                  <Confusion key={`${entry.item.slug}-${entry.confused_with.slug}`} entry={entry} />
                ))}
              </ul>
              <MoreButton shown={shownConfusions} total={confusions.length} onMore={() => setShownConfusions((n) => n + MORE)} />
            </section>
          )}

          {repeated.length > 0 && (
            <section className="pitfalls__section" aria-labelledby="repeated-title">
              <h2 id="repeated-title" className="pitfalls__section-title">
                {t('pitfalls.repeated')}
              </h2>
              <ul className="pitfalls__list">
                {repeated.slice(0, shownRepeated).map((entry) => (
                  <Repeated key={`${entry.item.slug}-${entry.typed}`} entry={entry} />
                ))}
              </ul>
              <MoreButton shown={shownRepeated} total={repeated.length} onMore={() => setShownRepeated((n) => n + MORE)} />
            </section>
          )}

          <Button variant="primary" size="lg" block onClick={reviewNow} disabled={busy}>
            {t('pitfalls.reviewNow')}
          </Button>
        </>
      )}
    </main>
  )
}
