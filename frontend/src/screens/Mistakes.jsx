import { useEffect, useRef, useState } from 'react'
import { getBilanWordPage, getKonMistake, getPitfalls, getTwins, getWritingMisses, postKonLesson, reviewPitfallsNow } from '../api.js'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import Icon from '../components/Icon.jsx'
import KonNotebook from '../components/KonNotebook.jsx'
import { ScreenHead } from '../components/Screen.jsx'
import MissedKanji from '../components/writing/MissedKanji.jsx'
import { addTexts, useT } from '../i18n/index.js'
import texts from '../i18n/mistakes.js'
import { errorMessage } from '../lib/errors.js'
import { isKonMistake } from '../lib/kon.js'
import { dueTwins, mistakeSteps, nextStep, readDone, saveDone, weakWords } from '../lib/mistakes.js'
import { groupTitle, twinHref } from '../lib/twins.js'
import { parisDay } from '../lib/vigil.js'
import { go } from '../router.js'
import './Mistakes.css'

addTexts(texts)

const PREVIEW = 4

// Each source on its own: a switch that is off (403) or a failure leaves its part out, the page stands.
const settle = (promise) => promise.then((v) => v, () => null)

function WordList({ words }) {
  return (
    <ul className="mistakes__words">
      {words.map((w) => (
        <li key={w.key ?? w.slug}>
          <a className="mistakes__word" href={w.href}>
            <span lang="ja" className="mistakes__word-jp">
              {w.jp}
            </span>
            <span className="mistakes__word-meta">{w.meta}</span>
            <Icon name="chevron-right" size={18} />
          </a>
        </li>
      ))}
    </ul>
  )
}

// Mes erreurs: the traps, the words that resist (Mon bilan), Kon's notebook, the twins due and the kanji missed in
// writing, each with its own way to practise, and above them one button that runs them in turn.
export default function Mistakes() {
  const t = useT()
  const [data, setData] = useState(null)
  const [banner, setBanner] = useState('')
  const [busy, setBusy] = useState(false)
  const [done, setDone] = useState(() => readDone(parisDay()))
  const [konOpen, setKonOpen] = useState(false)
  const konRef = useRef(null)

  useEffect(() => {
    let ignore = false
    Promise.all([
      settle(getPitfalls()),
      settle(getBilanWordPage({ filter: 'all', limit: 60 })),
      settle(getKonMistake()),
      settle(getTwins()),
      settle(getWritingMisses()),
    ]).then(([pitfalls, page, kon, twins, misses]) => {
      if (ignore) return
      setData({
        pitfalls,
        weak: weakWords(page),
        kon: isKonMistake(kon?.mistake) ? kon.mistake : null,
        twins: Array.isArray(twins?.groups) ? twins : null,
        misses,
      })
    })
    return () => {
      ignore = true
    }
  }, [])

  const steps = data ? mistakeSteps(data) : []
  const step = nextStep(steps, done)

  const mark = (id) => {
    const next = done.includes(id) ? done : [...done, id]
    setDone(next)
    saveDone(parisDay(), next)
  }

  const launch = async (s) => {
    if (!s || busy) return
    mark(s.id)
    if (s.id === 'words') {
      setBusy(true)
      try {
        await reviewPitfallsNow(s.slugs, { meaning: true })
        go('/session')
      } catch (error) {
        // Nothing came back: the step is not done, the button offers it again.
        setDone((d) => {
          const next = d.filter((id) => id !== s.id)
          saveDone(parisDay(), next)
          return next
        })
        setBanner(errorMessage(error))
        setBusy(false)
      }
      return
    }
    if (s.id === 'kon') {
      setKonOpen(true)
      window.requestAnimationFrame(() => konRef.current?.scrollIntoView({ block: 'start', behavior: 'smooth' }))
      return
    }
    window.location.hash = s.href.slice(1)
  }

  const traps = [...(data?.pitfalls?.confusions ?? []).map((c) => ({ key: `c-${c.item.slug}-${c.confused_with.slug}`, jp: `${c.item.jp} / ${c.confused_with.jp}`, meta: t('mistakes.confused') })),
    ...(data?.pitfalls?.repeated ?? []).map((r) => ({ key: `r-${r.item.slug}-${r.typed}`, jp: r.item.jp, meta: t('mistakes.repeated', { typed: r.typed ?? '' }) }))]
    .map((w) => ({ ...w, href: '#/pieges' }))
  const weak = (data?.weak ?? []).map((w) => ({ slug: w.slug, jp: w.jp, meta: w.meaning_fr ?? '', href: `#/bilan/mot/${encodeURIComponent(w.slug)}` }))
  const twins = dueTwins(data?.twins).map((g) => ({ key: g.key, jp: groupTitle(g), meta: t('twins.dueNow'), href: twinHref(g.key) }))

  return (
    <main className="mistakes">
      <ScreenHead jp="間違い" title={t('mistakes.title')} back="#/pratiquer" backLabel={t('practice.back')} />
      <p className="screen-intro">{t('mistakes.intro')}</p>

      <Banner>{banner}</Banner>

      <section className="card mistakes__run" aria-labelledby="mistakes-run-title" aria-busy={data ? undefined : 'true'}>
        <h2 id="mistakes-run-title" className="mistakes__run-title">
          {t('mistakes.runTitle')}
        </h2>
        {!data && <p className="muted">{t('mistakes.loading')}</p>}
        {data && steps.length === 0 && <p className="muted">{t('mistakes.none')}</p>}
        {data && steps.length > 0 && (
          <>
            <ol className="mistakes__steps">
              {steps.map((s) => (
                <li key={s.id} className={`mistakes__step${done.includes(s.id) ? ' mistakes__step--done' : ''}`}>
                  {done.includes(s.id) && <Icon name="check" size={16} strokeWidth={3} />}
                  <span>{t(`mistakes.step.${s.id}`, { n: s.count })}</span>
                </li>
              ))}
            </ol>
            {step ? (
              <Button variant="primary" block disabled={busy} onClick={() => launch(step)} data-vt="mistakes-run" sub={done.length ? t(`mistakes.step.${step.id}`, { n: step.count }) : undefined}>
                {t(done.length ? 'mistakes.continue' : 'mistakes.run')}
              </Button>
            ) : (
              <>
                <p className="mistakes__all-done">{t('mistakes.allDone')}</p>
                <button
                  type="button"
                  className="link-action"
                  onClick={() => {
                    setDone([])
                    saveDone(parisDay(), [])
                  }}
                >
                  {t('mistakes.again')}
                </button>
              </>
            )}
          </>
        )}
      </section>

      {traps.length > 0 && (
        <section className="mistakes__part" aria-labelledby="mistakes-traps">
          <h2 id="mistakes-traps" className="screen-section">
            {t('pitfalls.title')}
          </h2>
          <WordList words={traps.slice(0, PREVIEW)} />
          <a href="#/pieges" className="link-action">
            {t('mistakes.allTraps', { n: traps.length })}
          </a>
        </section>
      )}

      {weak.length > 0 && (
        <section className="mistakes__part" aria-labelledby="mistakes-weak">
          <h2 id="mistakes-weak" className="screen-section">
            {t('mistakes.weak')}
          </h2>
          <WordList words={weak.slice(0, PREVIEW)} />
          <a href="#/bilan/mots" className="link-action">
            {t('mistakes.allWeak', { n: weak.length })}
          </a>
        </section>
      )}

      {data?.kon && (
        <section className="mistakes__part" aria-labelledby="mistakes-kon" ref={konRef}>
          <h2 id="mistakes-kon" className="screen-section">
            {t('kon.kicker')}
          </h2>
          {konOpen ? (
            <KonNotebook
              mistake={data.kon}
              judge={(typed, via) => postKonLesson(data.kon.answer_id, typed, via)}
              doneLabel={t('mistakes.konDone')}
              onDone={() => {
                setKonOpen(false)
                setData((d) => ({ ...d, kon: null }))
              }}
            />
          ) : (
            <div className="card mistakes__kon">
              <p>{t('mistakes.konOffer')}</p>
              <Button variant="paper" size="sm" onClick={() => launch({ id: 'kon' })}>
                {t('mistakes.konOpen')}
              </Button>
            </div>
          )}
        </section>
      )}

      {twins.length > 0 && (
        <section className="mistakes__part" aria-labelledby="mistakes-twins">
          <h2 id="mistakes-twins" className="screen-section">
            {t('twins.title')}
          </h2>
          <WordList words={twins.slice(0, PREVIEW)} />
          <a href="#/jumeaux" className="link-action">
            {t('twins.allCount', { n: data.twins.groups.length })}
          </a>
        </section>
      )}

      {data?.misses?.kanji?.length > 0 && <MissedKanji misses={data.misses} empty={false} />}
    </main>
  )
}
