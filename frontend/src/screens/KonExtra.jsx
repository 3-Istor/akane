import { useEffect, useRef, useState, useSyncExternalStore } from 'react'
import { ApiError, answerKonExtra, getKonExtra } from '../api.js'
import Art from '../components/Art.jsx'
import Button from '../components/Button.jsx'
import Icon from '../components/Icon.jsx'
import { ChoiceMark, ChoiceVerdict, choiceClass, choiceState } from '../components/Choice.jsx'
import SpeakerButton from '../components/SpeakerButton.jsx'
import DemoInput from '../components/labo/DemoInput.jsx'
import { getLanguage, useT } from '../i18n/index.js'
import { getWordIndex, hasWordAudio, loadWordIndex, subscribeWordIndex, wordUrl } from '../lib/audio.js'
import { EXTRA_FEATURE, endLines, parisToday, playable, promptKey } from '../lib/carnet.js'
import { normalizeKana } from '../lib/reading.js'
import { sfx, sfxVerdict } from '../lib/sfx.js'
import { track } from '../lib/track.js'
import '../components/labo/Demos.css'
import './Carnet.css'
import './KonExtra.css'

// Le petit plus de Kon (#/carnet/plus, switch kon_extra): after the day's session, 8 to 12 questions on the words
// of the night's findings, in forms FSRS does not grade (reading, meaning, the word heard, a story sentence). Each
// answer is judged by the server and kept as an event; no review is written and no card moves. The end restates when
// each word's real review stays planned.

function useWordIndex() {
  return useSyncExternalStore(subscribeWordIndex, getWordIndex, getWordIndex)
}

function Prompt({ item }) {
  const t = useT()
  useWordIndex()
  const p = item.prompt ?? {}
  if (item.form === 'reading')
    return (
      <div className="extra__prompt">
        <p className="extra__jp" lang="ja">
          {p.jp}
        </p>
        {p.meaning && <p className="extra__meaning">{p.meaning}</p>}
        <p className="extra__ask">{t(promptKey('reading'))}</p>
      </div>
    )
  if (item.form === 'listen') {
    const audio = hasWordAudio(p.slug)
    return (
      <div className="extra__prompt">
        {audio ? (
          <div className="extra__listen">
            <SpeakerButton url={wordUrl(p.slug)} />
          </div>
        ) : (
          <p className="extra__kana" lang="ja">
            {p.reading}
          </p>
        )}
        <p className="extra__ask">{t(audio ? 'extra.ask.listen' : 'extra.ask.listenRead')}</p>
      </div>
    )
  }
  if (item.form === 'sentence')
    return (
      <div className="extra__prompt">
        <p className="extra__sentence" lang="ja">
          {(p.segments ?? []).map((s, i) =>
            s.hit ? (
              <mark key={i} className="extra__hit">
                {s.t}
              </mark>
            ) : (
              <span key={i}>{s.t}</span>
            ),
          )}
        </p>
        <p className="extra__ask">{t('extra.ask.sentence', { jp: p.jp })}</p>
      </div>
    )
  return (
    <div className="extra__prompt">
      <p className="extra__jp" lang="ja">
        {p.jp}
      </p>
      <p className="extra__ask">{t(promptKey('meaning'))}</p>
    </div>
  )
}

function Question({ item, onAnswered }) {
  const t = useT()
  const [result, setResult] = useState(null) // {ok, right, right_label, given, typed}
  const [busy, setBusy] = useState(false)
  const [failed, setFailed] = useState(false)
  const [typing, setTyping] = useState(false)
  const field = useRef(null)
  const japanese = item.form === 'reading' || item.form === 'listen'

  const answer = (value, typed = false) => {
    if (busy || result || !value) return
    setBusy(true)
    setFailed(false)
    sfx('tap')
    const given = typed ? normalizeKana(value) || value : value
    answerKonExtra(item.key, given)
      .then((out) => {
        setResult({ ...out, given, typed })
        sfxVerdict(out.ok)
        onAnswered({ item_id: item.item_id, ok: out.ok })
      })
      .catch(() => setFailed(true))
      .finally(() => setBusy(false))
  }

  return (
    <div className="extra__question">
      <Prompt item={item} />
      {item.form === 'reading' && typing && !result ? (
        <div className="extra__type">
          <DemoInput ref={field} id="extra-field" label={t('extra.typeLabel')} autoFocus onEnter={(v) => answer(v, true)} />
          <Button variant="primary" block disabled={busy} onClick={() => answer(field.current?.value()?.trim(), true)}>
            {t('extra.check')}
          </Button>
        </div>
      ) : (
        <div className="extra__choices" role="group" aria-label={t(promptKey(item.form))}>
          {item.choices.map((c) => {
            const state = choiceState({
              answered: Boolean(result),
              chosen: Boolean(result) && !result.typed && c.value === result.given,
              right: Boolean(result) && c.value === result.right,
            })
            return (
              <Button
                key={c.value}
                variant="paper"
                block
                className={choiceClass(state)}
                disabled={busy}
                aria-disabled={result ? 'true' : undefined}
                onClick={() => answer(c.value)}
              >
                <span lang={japanese ? 'ja' : undefined} className={japanese ? 'extra__choice-jp' : 'extra__choice'}>
                  {c.label}
                </span>
                <ChoiceMark state={state} />
              </Button>
            )
          })}
        </div>
      )}
      {item.form === 'reading' && !result && (
        <button type="button" className="link-action extra__switch" onClick={() => setTyping((v) => !v)}>
          {t(typing ? 'extra.choose' : 'extra.type')}
        </button>
      )}
      {failed && (
        <p className="extra__failed" role="status">
          {t('extra.failed')}
        </p>
      )}
      <ChoiceVerdict right={result ? result.ok : null} answer={result?.right_label} />
    </div>
  )
}

export default function KonExtra() {
  const t = useT()
  const lang = getLanguage()
  const [data, setData] = useState(null)
  const [step, setStep] = useState('loading') // loading | off | closed | intro | play | end | failed
  const [index, setIndex] = useState(0)
  const [answers, setAnswers] = useState([])
  const [today] = useState(() => parisToday())

  useEffect(() => {
    let ignore = false
    loadWordIndex()
    getKonExtra()
      .then((body) => {
        if (ignore) return
        setData(body)
        setStep(body.available && playable(body.items).length > 0 ? 'intro' : 'closed')
      })
      .catch((error) => !ignore && setStep(error instanceof ApiError && error.status === 403 ? 'off' : 'failed'))
    return () => {
      ignore = true
    }
  }, [])

  const items = playable(data?.items)
  const item = items[index]
  const answered = answers.length > index

  const start = () => {
    track('kon_extra_start', { feature: EXTRA_FEATURE, props: { items: items.length } })
    setStep('play')
  }
  const next = () => {
    if (index + 1 < items.length) setIndex(index + 1)
    else {
      sfx('done')
      track('kon_extra_done', { feature: EXTRA_FEATURE, props: { n: answers.length, ok: answers.filter((a) => a.ok).length } })
      setStep('end')
    }
  }

  const kon = step === 'end' ? 'kon-done' : 'kon-a'
  const lines = step === 'end' ? endLines(data?.words, answers, today, lang) : []

  return (
    <main className="extra">
      <header className="extra__head">
        <a href="#/carnet" className="screen-head__back" aria-label={t('extra.back')}>
          <Icon name="chevron-left" size={22} />
        </a>
        <h1 className="extra__title">
          <span lang="ja" aria-hidden="true">
            足
          </span>{' '}
          {t('extra.title')}
        </h1>
        {step === 'play' && (
          <p className="extra__progress" aria-label={t('extra.progress', { n: index + 1, total: items.length })}>
            {items.map((x, i) => (
              <span key={x.key} className={`extra__dot${i < answers.length ? ' extra__dot--done' : ''}${i === index ? ' extra__dot--now' : ''}`} />
            ))}
          </p>
        )}
      </header>

      {step === 'loading' && <p className="screen-intro">{t('extra.loading')}</p>}
      {step === 'failed' && <p className="screen-intro">{t('extra.failed')}</p>}
      {step === 'off' && (
        <section className="card carnet__closed">
          <p>{t('carnet.off')}</p>
          <a href="#/moi/experiences" className="link-action">
            {t('carnet.offLink')}
          </a>
        </section>
      )}

      {(step === 'intro' || step === 'closed' || step === 'end') && (
        <div className="carnet__kon">
          <Art name={kon} className="carnet__kon-art" once decorative />
          <div className="carnet__bubble">
            <p className="carnet__message">
              {step === 'end' ? t('extra.end.title') : step === 'closed' ? t(`extra.reason.${data?.reason ?? 'few'}`) : t('extra.intro')}
            </p>
          </div>
        </div>
      )}

      {step === 'closed' && (
        <a href="#/carnet" className="link-action extra__back">
          {t('extra.back')}
        </a>
      )}

      {step === 'intro' && (
        <section className="extra__card">
          <p className="extra__words-intro">{t('extra.words')}</p>
          <p className="extra__words" lang="ja">
            {(data?.words ?? []).map((w) => (
              <span key={w.id} className="carnet__chip">
                {w.jp}
              </span>
            ))}
          </p>
          <Button variant="primary" block onClick={start}>
            {t('extra.start')}
          </Button>
          <a href="#/carnet" className="link-action extra__back">
            {t('extra.later')}
          </a>
        </section>
      )}

      {step === 'play' && item && (
        <section className="extra__card" key={item.key}>
          <Question item={item} onAnswered={(a) => setAnswers((list) => [...list, a])} />
          {answered && (
            <Button variant="primary" block onClick={next}>
              {t(index + 1 < items.length ? 'extra.next' : 'extra.finish')}
            </Button>
          )}
        </section>
      )}

      {step === 'end' && (
        <section className="extra__card extra__end">
          <ul className="extra__lines">
            {lines.map((l, i) => (
              <li key={l.word.id} style={{ '--i': i }}>
                <p className="extra__line">{t('extra.end.line', { jp: l.word.jp, ok: l.ok, n: l.n })}</p>
                {l.due && <p className="extra__due">{t(l.due.key, l.due.vars)}</p>}
              </li>
            ))}
          </ul>
          <p className="extra__note">{t('extra.end.note')}</p>
          <a href="#/carnet" className="link-action extra__back">
            {t('extra.back')}
          </a>
        </section>
      )}
    </main>
  )
}
