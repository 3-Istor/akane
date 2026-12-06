import { useEffect, useState } from 'react'
import { getPlacement, postPlacement } from '../api.js'
import { announceUnlocked } from '../lib/unlocked.js'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import Icon from '../components/Icon.jsx'
import Segments from '../components/Segments.jsx'
import placementTexts from '../i18n/placement.js'
import { addTexts, useT } from '../i18n/index.js'
import { errorMessage } from '../lib/errors.js'
import { placementLists } from '../lib/placement.js'
import { go } from '../router.js'
import './Placement.css'

// This screen's texts, out of the main chunk (i18n/placement.js).
addTexts(placementTexts)

const ANSWERS = [
  { value: 'known', label: 'placement.known', variant: 'primary' },
  { value: 'recognized', label: 'placement.recognized', variant: 'paper' },
  { value: 'unknown', label: 'placement.unknown', variant: 'indigo' },
]

// One word at a time: "I know it" / "I recognize it" / "I don't know it". Sends everything at the end.
export default function Placement() {
  const t = useT()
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
        <a href="#/" className="placement__back" aria-label={t('common.backHome')}>
          <Icon name="chevron-left" size={22} />
        </a>
        <h1 className="placement__title">{t('placement.title')}</h1>
        {items && total > 0 && (
          <span className="placement__count">
            {Math.min(answers.length + 1, total)} / {total}
          </span>
        )}
      </header>

      {items && total > 0 && <Segments total={total} done={answers.length} label={t('placement.trail')} />}

      <Banner>{banner}</Banner>

      {items === null && !banner && <p className="muted">{t('placement.choosing')}</p>}
      {items === null && banner && (
        <Button variant="paper" onClick={() => setAttempt((n) => n + 1)}>
          {t('common.retry')}
        </Button>
      )}

      {items && !finished && item && (
        <>
          <p className="placement__intro muted">{t('placement.intro')}</p>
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
                {t(a.label)}
              </Button>
            ))}
          </div>
          <button
            type="button"
            className="link-action placement__skip"
            onClick={() => send(answers)}
            disabled={sending}
            aria-label={t('placement.skipLabel')}
          >
            {t('placement.skip')}
          </button>
        </>
      )}

      {items && finished && (
        <div className="placement__end">
          <p className="placement__end-title">{t(total === 0 ? 'placement.noWords' : 'placement.thanks')}</p>
          {total === 0 || banner ? (
            <Button variant="primary" block onClick={() => send(answers)} disabled={sending}>
              {t(total === 0 ? 'common.backHome' : 'placement.send')}
            </Button>
          ) : (
            <p className="muted">{t('placement.saving')}</p>
          )}
        </div>
      )}
    </main>
  )
}
