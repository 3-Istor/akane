import { useEffect, useState } from 'react'
import { getMe, getPlacement, postPlacement } from '../api.js'
import { announceUnlocked } from '../lib/unlocked.js'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import Icon from '../components/Icon.jsx'
import Segments from '../components/Segments.jsx'
import KanaCheck from '../components/debut/KanaCheck.jsx'
import Onboarding from '../components/debut/Onboarding.jsx'
import placementTexts from '../i18n/placement.js'
import { addTexts, useT } from '../i18n/index.js'
import { errorMessage } from '../lib/errors.js'
import { putLevel } from '../lib/kanaApi.js'
import { cantReadStop, firstStage, nextStage, placementLists } from '../lib/placement.js'
import { go } from '../router.js'
import './Placement.css'

// This screen's texts, out of the main chunk (i18n/placement.js).
addTexts(placementTexts)

const ANSWERS = [
  { value: 'known', label: 'placement.known', variant: 'primary' },
  { value: 'recognized', label: 'placement.recognized', variant: 'paper' },
  { value: 'unknown', label: 'placement.unknown', variant: 'indigo' },
]

// Débutants (docs/superpowers/specs/2026-12-06-debutants-design.md): a new account (or one that accepted the offer)
// is first asked "Où en es-tu ?"; "Je pars de zéro" goes straight to le chemin des kana, "Je lis un peu les hiragana"
// takes the two-minute kana check first. Then the words, as before.
export default function Placement() {
  const t = useT()
  const [me, setMe] = useState(null)
  const [stage, setStage] = useState(null) // 'level' | 'welcome' | 'check' | 'checked' | 'words' | 'stop'
  const [level, setLevel] = useState(null)
  const [read, setRead] = useState(0)
  const [banner, setBanner] = useState('')

  useEffect(() => {
    let ignore = false
    getMe()
      .then((m) => {
        if (ignore) return
        setMe(m)
        setStage(firstStage(m))
      })
      .catch(() => !ignore && setStage('words'))
    return () => {
      ignore = true
    }
  }, [])

  const choose = async (value) => {
    setLevel(value)
    try {
      const m = await putLevel(value)
      setMe(m)
      setStage(nextStage(value))
    } catch (error) {
      setBanner(errorMessage(error))
      setLevel(null)
    }
  }

  const head = (
    <header className="placement__head">
      <a href="#/" className="placement__back" aria-label={t('common.backHome')}>
        <Icon name="chevron-left" size={22} />
      </a>
      <h1 className="placement__title">{t('placement.title')}</h1>
    </header>
  )

  if (stage === null) {
    return (
      <main className="placement">
        {head}
        <p className="muted">{t('placement.choosing')}</p>
      </main>
    )
  }
  if (stage !== 'words' && stage !== 'stop') {
    return (
      <main className="placement">
        {head}
        <Banner>{banner}</Banner>
        {stage === 'level' && <Onboarding onChoose={choose} busy={level !== null} />}
        {stage === 'welcome' && <KanaPathOffer title="debut.zeroTitle" text="debut.zeroText" />}
        {stage === 'check' && (
          <KanaCheck
            onDone={(n) => {
              setRead(n)
              setStage('checked')
            }}
          />
        )}
        {stage === 'checked' && (
          <section className="placement__end">
            <p className="placement__end-title">{read > 0 ? t('debut.checkDone', { n: read }) : t('debut.checkNone')}</p>
            {read > 0 && (
              <Button variant="primary" block onClick={() => setStage('words')}>
                {t('debut.checkWords')}
              </Button>
            )}
            <SkipToPath primary={read === 0} />
          </section>
        )}
      </main>
    )
  }
  return <Words me={me} stage={stage} onStop={() => setStage('stop')} />
}

// The way to le chemin des kana after the welcome ("Je pars de zéro").
function KanaPathOffer({ title, text }) {
  const t = useT()
  return (
    <section className="placement__end">
      <p className="placement__end-title">{t(title)}</p>
      <p>{t(text)}</p>
      <Button variant="primary" block onClick={() => go('/kana')}>
        {t('debut.goPath')}
      </Button>
    </section>
  )
}

// After the kana check: the placement is recorded with no word, then le chemin des kana.
function SkipToPath({ primary }) {
  const t = useT()
  const [busy, setBusy] = useState(false)
  return (
    <Button
      variant={primary ? 'primary' : 'paper'}
      block
      disabled={busy}
      onClick={async () => {
        setBusy(true)
        try {
          await postPlacement([], [], [])
        } catch {
          // the placement can be sent again later; the path is open anyway
        }
        go('/kana')
      }}
    >
      {t('debut.goPath')}
    </Button>
  )
}

// One word at a time: "I know it" / "I recognize it" / "I don't know it" (and, on le chemin des kana, "Je n'arrive pas
// à le lire": three of those stop the test kindly). Sends everything at the end.
function Words({ me, stage, onStop }) {
  const t = useT()
  const beginner = Boolean(me?.kana_path)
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
      if (cantReadStop(given)) onStop()
      else go('/')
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
    if (given.length >= items.length || cantReadStop(given)) send(given)
  }

  if (stage === 'stop') {
    return (
      <main className="placement">
        <h1 className="placement__title">{t('placement.title')}</h1>
        <section className="placement__end">
          <p className="placement__end-title">{t('debut.stopTitle')}</p>
          <p>{t('debut.stopText')}</p>
          <Button variant="primary" block onClick={() => go('/kana')}>
            {t('debut.goPath')}
          </Button>
        </section>
      </main>
    )
  }

  const total = items?.length ?? 0
  const finished = items !== null && (answers.length >= total || cantReadStop(answers))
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
            {beginner && (
              <Button variant="paper" block onClick={() => answer('cantread')} disabled={sending}>
                {t('debut.cantRead')}
              </Button>
            )}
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
