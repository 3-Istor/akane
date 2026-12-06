import { useEffect, useRef, useState } from 'react'
import { addSurvivalWords, deleteExpeditionLog, getExpeditionLog, getSurvival, postExpeditionLog } from '../api.js'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import Camp from '../components/Camp.jsx'
import Icon from '../components/Icon.jsx'
import { getLanguage, useT } from '../i18n/index.js'
import { errorMessage } from '../lib/errors.js'
import { cleanLogWords, firstNight, groupCounts, LOG_NOTE_MAX, LOG_WORD_MAX, notInReviews } from '../lib/survival.js'
import './Survival.css'

const TABS = ['kit', 'log', 'howto']

function InGame() {
  const t = useT()
  return (
    <span className="survival-tag">
      <span className="survival-tag__block" aria-hidden="true" />
      {t('survival.inGame')}
    </span>
  )
}

function WordRow({ word, onAdd, busy }) {
  const t = useT()
  return (
    <li className="survival-word">
      <div className="survival-word__text">
        <p className="survival-word__jp" lang="ja">
          {word.jp}
          {word.reading !== word.jp && <span className="survival-word__reading">{word.reading}</span>}
        </p>
        <p className="survival-word__meaning">{word.meaning_fr}</p>
        {word.in_game && <InGame />}
      </div>
      {word.in_reviews ? (
        <span className="survival-word__in" role="img" aria-label={t('survival.inReviews')}>
          <Icon name="check" size={20} strokeWidth={3} />
        </span>
      ) : (
        <button
          type="button"
          className="survival-word__add"
          aria-label={t('survival.addWord', { word: word.jp })}
          disabled={busy}
          onClick={() => onAdd([word.slug])}
        >
          +
        </button>
      )}
    </li>
  )
}

function Kit({ pack, onAdd, busy, note }) {
  const t = useT()
  const first = firstNight(pack)
  const missingFirst = notInReviews(first)
  return (
    <div className="survival__panel">
      <section className="card survival-first" aria-labelledby="first-night">
        <h2 id="first-night" className="survival-first__title">
          <span lang="ja" className="survival-first__jp" aria-hidden="true">
            一夜目
          </span>
          {t('survival.firstNight')}
        </h2>
        <p>{t('survival.firstNightText')}</p>
        <ul className="survival-first__words" lang="ja">
          {first.map((w) => (
            <li key={w.slug} className={w.in_reviews ? 'survival-first__word--in' : undefined}>
              {w.jp}
            </li>
          ))}
        </ul>
        {missingFirst.length ? (
          <Button variant="primary" block disabled={busy} onClick={() => onAdd(missingFirst)}>
            {t('survival.addFirst', { n: missingFirst.length })}
          </Button>
        ) : (
          <p className="survival-first__done">
            <Icon name="check" size={18} strokeWidth={3} /> {t('survival.allIn')}
          </p>
        )}
      </section>
      <p className="survival__status" role="status">
        {note}
      </p>
      <p className="survival__counts">{t('survival.counts', { added: pack.added, total: pack.total })}</p>
      {pack.groups.map((g) => {
        const { added, total } = groupCounts(g)
        const missing = notInReviews(g.words)
        return (
          <details key={g.id} className="survival-group">
            <summary className="survival-group__summary">
              <span lang="ja" className="survival-group__jp" aria-hidden="true">
                {g.jp}
              </span>
              <span className="survival-group__name">{g.name}</span>
              <span className="survival-group__count">{t('survival.groupCount', { added, total })}</span>
              <Icon name="chevron-right" size={18} className="survival-group__chevron" />
            </summary>
            <ul className="survival-group__list">
              {g.words.map((w) => (
                <WordRow key={w.slug} word={w} onAdd={onAdd} busy={busy} />
              ))}
            </ul>
            {missing.length > 0 && (
              <Button variant="paper" size="sm" block disabled={busy} onClick={() => onAdd(missing)}>
                {t('survival.addGroup', { n: missing.length })}
              </Button>
            )}
          </details>
        )
      })}
      <p className="survival__note">{t('survival.inGameNote')}</p>
    </div>
  )
}

function formatDay(iso) {
  try {
    return new Intl.DateTimeFormat(getLanguage() === 'en' ? 'en-GB' : 'fr-FR', {
      weekday: 'long',
      day: 'numeric',
      month: 'long',
    }).format(new Date(iso))
  } catch {
    return ''
  }
}

function Log() {
  const t = useT()
  const [entries, setEntries] = useState(null)
  const [words, setWords] = useState(['', '', ''])
  const [note, setNote] = useState('')
  const [busy, setBusy] = useState(false)
  const [status, setStatus] = useState('')
  const first = useRef(null)

  useEffect(() => {
    let ignore = false
    getExpeditionLog()
      .then((data) => !ignore && setEntries(data?.entries ?? []))
      .catch((error) => !ignore && setStatus(errorMessage(error)))
    return () => {
      ignore = true
    }
  }, [])

  const save = async (event) => {
    event.preventDefault()
    const clean = cleanLogWords(words)
    if (!clean.length) {
      setStatus(t('survival.needWord'))
      first.current?.focus()
      return
    }
    setBusy(true)
    try {
      const entry = await postExpeditionLog(clean, note.trim())
      setEntries((list) => [entry, ...(list ?? [])])
      setWords(['', '', ''])
      setNote('')
      setStatus(t('survival.saved'))
    } catch {
      setStatus(t('survival.saveFailed'))
    } finally {
      setBusy(false)
    }
  }

  const remove = async (id) => {
    try {
      await deleteExpeditionLog(id)
      setEntries((list) => list.filter((e) => e.id !== id))
    } catch (error) {
      setStatus(errorMessage(error))
    }
  }

  return (
    <div className="survival__panel">
      <form className="card survival-log" onSubmit={save} aria-labelledby="log-title">
        <h2 id="log-title" className="survival-log__title">
          {t('survival.logTitle')}
        </h2>
        <p className="survival-log__text">{t('survival.logText')}</p>
        <div className="survival-log__words">
          {words.map((w, i) => (
            <label key={i} className="survival-field">
              <span className="survival-field__label">{t('survival.word', { n: i + 1 })}</span>
              <input
                ref={i === 0 ? first : undefined}
                className="survival-field__input"
                lang="ja"
                value={w}
                maxLength={LOG_WORD_MAX}
                autoComplete="off"
                onChange={(e) => setWords((list) => list.map((x, j) => (j === i ? e.target.value : x)))}
              />
            </label>
          ))}
        </div>
        <label className="survival-field">
          <span className="survival-field__label">{t('survival.note')}</span>
          <input
            className="survival-field__input"
            value={note}
            maxLength={LOG_NOTE_MAX}
            autoComplete="off"
            onChange={(e) => setNote(e.target.value)}
          />
        </label>
        <Button type="submit" variant="primary" block disabled={busy}>
          {t('survival.save')}
        </Button>
        <p className="survival-log__status" role="status">
          {status}
        </p>
      </form>

      <h2 className="survival__subtitle">{t('survival.entries')}</h2>
      {entries && entries.length === 0 && <p className="survival__muted">{t('survival.empty')}</p>}
      {entries && entries.length > 0 && (
        <ul className="survival-entries">
          {entries.map((e) => (
            <li key={e.id} className="survival-entry">
              <div className="survival-entry__head">
                <span className="survival-entry__day">{formatDay(e.created_at)}</span>
                <button
                  type="button"
                  className="survival-entry__delete"
                  aria-label={t('survival.delete')}
                  onClick={() => remove(e.id)}
                >
                  <Icon name="trash" size={18} />
                </button>
              </div>
              <ul className="survival-entry__words">
                {e.words.map((w, i) => (
                  <li key={i}>
                    <span lang="ja" className="survival-entry__word">
                      {w.text}
                    </span>
                    <span className="survival-entry__meaning">
                      {w.match ? (
                        <>
                          <span lang="ja">{w.match.reading}</span> · {w.match.meaning_fr}
                        </>
                      ) : (
                        t('lab.survivalNotInKit')
                      )}
                    </span>
                  </li>
                ))}
              </ul>
              {e.note && <p className="survival-entry__note">{e.note}</p>}
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

function HowTo() {
  const t = useT()
  return (
    <div className="survival__panel">
      <section className="card survival-howto" aria-labelledby="howto-title">
        <h2 id="howto-title" className="survival-howto__title">
          {t('survival.howtoTitle')}
        </h2>
        <ol className="survival-howto__steps">
          {['step1', 'step2', 'step3', 'step4'].map((k) => (
            <li key={k}>{t(`survival.${k}`)}</li>
          ))}
        </ol>
      </section>
      <p className="survival__muted">{t('survival.tip')}</p>
    </div>
  )
}

// L'expédition survie (Labo flag survival): the word kit to add to the reviews, the private logbook, and
// how to switch the game to Japanese.
export default function Survival() {
  const t = useT()
  const [tab, setTab] = useState('kit')
  const [pack, setPack] = useState(null)
  const [banner, setBanner] = useState('')
  const [busy, setBusy] = useState(false)
  const [note, setNote] = useState('')

  const load = () =>
    getSurvival()
      .then((data) => {
        setPack(data)
        setBanner('')
      })
      .catch((error) => setBanner(errorMessage(error, t('survival.loadFailed'))))

  useEffect(() => {
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const add = async (slugs) => {
    setBusy(true)
    try {
      const { added } = await addSurvivalWords(slugs)
      setNote(t('survival.added', { n: added }))
      await load()
    } catch {
      setNote(t('survival.addFailed'))
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="survival">
      <header className="survival-hero">
        <a href="#/" className="survival-hero__back" aria-label={t('common.backHome')}>
          <Icon name="chevron-left" size={22} />
        </a>
        <Camp className="survival-hero__camp" />
        <div className="survival-hero__text">
          <p className="survival-hero__jp" lang="ja" aria-hidden="true">
            {t('survival.titleJp')}
          </p>
          <h1 className="survival-hero__title">{t('survival.title')}</h1>
          <p className="survival-hero__intro">{t('survival.intro')}</p>
        </div>
      </header>

      {pack?.on === false && (
        <div className="survival__panel">
          <section className="card survival-off" role="status">
            <p>{t('survival.off')}</p>
            <a href="#/moi/experiences" className="link-action">
              {t('common.toLabo')}
            </a>
          </section>
        </div>
      )}

      {pack?.on !== false && (
        <div className="survival-tabs" role="group" aria-label={t('survival.tabs')}>
          {TABS.map((id) => (
            <button
              key={id}
              type="button"
              className={`survival-tabs__tab${tab === id ? ' survival-tabs__tab--on' : ''}`}
              aria-pressed={tab === id}
              onClick={() => setTab(id)}
            >
              {t(`survival.tab.${id}`)}
            </button>
          ))}
        </div>
      )}

      <Banner>{banner}</Banner>

      {pack?.on !== false && tab === 'kit' && pack && <Kit pack={pack} onAdd={add} busy={busy} note={note} />}
      {pack?.on !== false && tab === 'log' && <Log />}
      {pack?.on !== false && tab === 'howto' && <HowTo />}
    </main>
  )
}
