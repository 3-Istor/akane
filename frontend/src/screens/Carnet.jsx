import { useEffect, useRef, useState } from 'react'
import { ApiError, disagreeFinding, getCarnet } from '../api.js'
import Art from '../components/Art.jsx'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import Icon from '../components/Icon.jsx'
import { ScreenHead } from '../components/Screen.jsx'
import { getLanguage, useT } from '../i18n/index.js'
import {
  CARNET_FEATURE,
  bilanWordHref,
  evidence,
  familyEvidence,
  focusCounts,
  knownFindings,
  unknownKeys,
  yesterdayLines,
} from '../lib/carnet.js'
import { errorMessage } from '../lib/errors.js'
import { firstVisit } from '../lib/motion.js'
import { blockLabel, planBlocks, shortDay } from '../lib/nightplan.js'
import { track } from '../lib/track.js'
import './Carnet.css'

// Le carnet de Kon (#/carnet, switch kon_notebook): a page of Kon's paper notebook. What Kon noticed tonight, one
// finding after the other, each with the numbers Akane counted (never the AI's) and a link to the word in Mon bilan;
// why the session is built this way; yesterday's plan; what Kon cannot know; the last 14 days. Ends with one action.

function familyName(t, id) {
  const key = `bilan.family.${id}`
  const name = t(key)
  return name === key ? id : name
}

function Line({ line }) {
  const t = useT()
  if (!line) return null
  return <>{t(line.key, line.vars)}</>
}

function Finding({ finding, day, index, onSaid }) {
  const t = useT()
  const lang = getLanguage()
  const [state, setState] = useState(finding.disagreed ? 'done' : 'idle')
  const say = () => {
    setState('busy')
    disagreeFinding(day, finding.index)
      .then(() => {
        setState('done')
        onSaid?.()
      })
      .catch(() => setState('failed'))
  }
  const family = finding.code === 'weak_family'
  return (
    <li className="carnet__finding" style={{ '--i': index }}>
      <p className="carnet__code">
        <span className="carnet__code-n" aria-hidden="true">
          {index + 1}
        </span>
        {t(`carnet.code.${finding.code}`)}
        {family && finding.family && <span className="carnet__family"> · {familyName(t, finding.family)}</span>}
      </p>
      <p className="carnet__claim">{finding.claim}</p>
      <ul className="carnet__evidence">
        {family && finding.family_evidence && (
          <li className="carnet__proof">
            <Line line={familyEvidence(finding.family_evidence, lang)} />
          </li>
        )}
        {finding.items.map((word) => (
          <li key={word.id} className="carnet__proof">
            <a href={bilanWordHref(word.slug)} className="carnet__word" aria-label={t('carnet.seeWord', { jp: word.jp })}>
              <span lang="ja" className="carnet__word-jp">
                {word.jp}
              </span>
              {word.reading !== word.jp && (
                <span lang="ja" className="carnet__word-reading">
                  {word.reading}
                </span>
              )}
            </a>
            {!family && (
              <span className="carnet__proof-line">
                <Line line={evidence(finding.code, word, lang)} />
              </span>
            )}
            {family && word.meaning && <span className="carnet__proof-line">{word.meaning}</span>}
          </li>
        ))}
      </ul>
      {state === 'done' ? (
        <p className="carnet__said" role="status">
          {t('carnet.disagreed')}
        </p>
      ) : (
        <>
          <button type="button" className="carnet__disagree" disabled={state === 'busy'} onClick={say}>
            {t('carnet.disagree')}
          </button>
          {state === 'failed' && (
            <p className="carnet__said" role="status">
              {t('carnet.disagreeFailed')}
            </p>
          )}
        </>
      )}
    </li>
  )
}

function Words({ words }) {
  return (
    <span lang="ja" className="carnet__chips">
      {words.map((w) => (
        <a key={w.id} href={bilanWordHref(w.slug)} className="carnet__chip">
          {w.jp}
        </a>
      ))}
    </span>
  )
}

function Why({ today }) {
  const t = useT()
  const counts = focusCounts(today.focus)
  const blocks = planBlocks(today)
  const groups = ['due', 'new', 'later'].filter((s) => counts[s] > 0)
  return (
    <section className="carnet__section" aria-labelledby="carnet-why">
      <h2 id="carnet-why" className="carnet__h">
        {t('carnet.why')}
      </h2>
      {groups.map((s) => (
        <p key={s} className="carnet__p">
          {t(`carnet.focus.${s}`, { n: counts[s] })} <Words words={today.focus.filter((f) => f.state === s)} />
        </p>
      ))}
      {groups.length > 0 && <p className="carnet__small">{t('carnet.focus.never')}</p>}
      {blocks.length > 0 && (
        <>
          <p className="carnet__p">{t('carnet.blocks')}</p>
          <ol className="carnet__blocks">
            {blocks.map((block) => {
              const { key, vars } = blockLabel(block)
              const filled = Object.fromEntries(Object.entries(vars).map(([k, v]) => [k, k === 'what' ? t(v) : v]))
              return (
                <li key={block.id}>
                  <a href={block.href}>{t(key, filled)}</a>
                </li>
              )
            })}
          </ol>
        </>
      )}
    </section>
  )
}

function Recurring({ items }) {
  const t = useT()
  const lang = getLanguage()
  return (
    <section className="carnet__section" aria-labelledby="carnet-again">
      <h2 id="carnet-again" className="carnet__h">
        {t('carnet.recurring')}
      </h2>
      {items.length === 0 ? (
        <p className="carnet__small">{t('carnet.recurringNone')}</p>
      ) : (
        <ul className="carnet__recurring">
          {items.map((r) => (
            <li key={`${r.code}:${r.label}`}>
              <span className="carnet__tally" aria-hidden="true">
                {'正'.repeat(Math.floor(r.n / 5))}
                {'|'.repeat(r.n % 5)}
              </span>
              <span className="carnet__recurring-text">
                {r.slug ? (
                  <a href={bilanWordHref(r.slug)} lang="ja" className="carnet__word-jp">
                    {r.label}
                  </a>
                ) : (
                  <strong>{r.code === 'weak_family' ? familyName(t, r.label) : r.label}</strong>
                )}{' '}
                <span className="carnet__muted">
                  {t(`carnet.code.${r.code}`)} · {t('carnet.recurring.n', { n: r.n })}
                  {!r.today && <> · {t('carnet.recurring.gone', { day: shortDay(r.last, lang) })}</>}
                </span>
              </span>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

function History({ days }) {
  const t = useT()
  const lang = getLanguage()
  return (
    <section className="carnet__section" aria-labelledby="carnet-history">
      <h2 id="carnet-history" className="carnet__h">
        {t('carnet.history')}
      </h2>
      {days.length === 0 ? (
        <p className="carnet__small">{t('carnet.historyNone')}</p>
      ) : (
        <ol className="carnet__history">
          {days.map((d) => (
            <li key={d.day}>
              <span className="carnet__history-day">{shortDay(d.day, lang)}</span>
              <span className={`carnet__history-mark${d.followed ? ' carnet__history-mark--on' : ''}`}>
                {t(d.followed ? 'carnet.h.followed' : 'carnet.h.notFollowed')}
              </span>
              <span className="carnet__history-what">
                {d.findings.length === 0
                  ? t('carnet.h.nothing')
                  : d.findings.map((f, i) => (
                      <span key={i} className="carnet__history-finding">
                        {t(`carnet.code.${f.code}`)}
                        {f.words.length > 0 && (
                          <>
                            {' '}
                            <span lang="ja">{f.words.join('・')}</span>
                          </>
                        )}
                        {f.code === 'weak_family' && f.family && <> {familyName(t, f.family)}</>}
                      </span>
                    ))}
              </span>
            </li>
          ))}
        </ol>
      )}
    </section>
  )
}

export default function Carnet() {
  const t = useT()
  const lang = getLanguage()
  const [data, setData] = useState(null)
  const [off, setOff] = useState(false)
  const [banner, setBanner] = useState('')
  const [attempt, setAttempt] = useState(0)
  const [stagger] = useState(() => firstVisit('carnet'))
  const opened = useRef(false)

  useEffect(() => {
    if (opened.current) return
    opened.current = true
    track('carnet_open', { feature: CARNET_FEATURE })
  }, [])

  useEffect(() => {
    let ignore = false
    getCarnet()
      .then((body) => {
        if (ignore) return
        setData(body)
        setBanner('')
      })
      .catch((error) => {
        if (ignore) return
        if (error instanceof ApiError && error.status === 403) setOff(true)
        else setBanner(errorMessage(error))
      })
    return () => {
      ignore = true
    }
  }, [attempt])

  const today = data?.today ?? null
  const findings = knownFindings(today?.findings)
  const yesterday = yesterdayLines(data?.yesterday, lang)
  const unknowns = unknownKeys(data?.unknowns)
  const extra = data?.extra ?? null

  return (
    <main className="carnet" aria-busy={data || off || banner ? undefined : 'true'}>
      <ScreenHead jp="帳" title={t('carnet.title')} back="#/moi" backLabel={t('me.back')} />

      <Banner
        action={
          <Button variant="paper" size="sm" onClick={() => setAttempt((n) => n + 1)}>
            {t('common.retry')}
          </Button>
        }
      >
        {banner}
      </Banner>

      {off && (
        <section className="card carnet__closed">
          <p>{t('carnet.off')}</p>
          <a href="#/moi/experiences" className="link-action">
            {t('carnet.offLink')}
          </a>
        </section>
      )}

      {!data && !off && !banner && <p className="screen-intro">{t('carnet.loading')}</p>}

      {data && !data.selected && (
        <section className="card carnet__closed">
          <p>{t('carnet.notChosen')}</p>
        </section>
      )}

      {data && data.selected && data.opted_out && (
        <section className="card carnet__closed">
          <p>{t('carnet.optedOut')}</p>
          <a href="#/moi/experiences" className="link-action">
            {t('carnet.offLink')}
          </a>
        </section>
      )}

      {data && data.selected && !data.opted_out && (
        <>
          <div className="carnet__kon">
            <Art name="kon-a" className="carnet__kon-art" once decorative />
            <div className="carnet__bubble">
              <p className="carnet__message">{today ? today.message : t('carnet.noPlan')}</p>
            </div>
          </div>

          <article className="carnet__page">
            <header className="carnet__page-head">
              {today && <p className="carnet__date">{shortDay(today.day, lang)}</p>}
              <p className="carnet__byline">
                <span className="carnet__stamp" lang="ja" aria-hidden="true">
                  夜
                </span>
                {t('carnet.byline')}
              </p>
            </header>

            {today && (
              <section className="carnet__section" aria-labelledby="carnet-noticed">
                <h2 id="carnet-noticed" className="carnet__h">
                  {t('carnet.noticed')}
                </h2>
                {findings.length === 0 ? (
                  <p className="carnet__small">{t('carnet.noticedNone')}</p>
                ) : (
                  <ol className={`carnet__findings${stagger ? ' carnet__findings--ink' : ''}`}>
                    {findings.map((f, i) => (
                      <Finding key={f.index} finding={f} day={today.day} index={i} />
                    ))}
                  </ol>
                )}
              </section>
            )}

            {today && <Why today={today} />}

            {data.yesterday && (
              <section className="carnet__section" aria-labelledby="carnet-yesterday">
                <h2 id="carnet-yesterday" className="carnet__h">
                  {t('carnet.yesterday')}
                </h2>
                {yesterday.map((line) => (
                  <p key={line.key} className="carnet__p">
                    <Line line={line} />
                  </p>
                ))}
              </section>
            )}

            <section className="carnet__section carnet__unknowns" aria-labelledby="carnet-unknown">
              <h2 id="carnet-unknown" className="carnet__h">
                {t('carnet.unknown.title')}
              </h2>
              <ul>
                {unknowns.map((key) => (
                  <li key={key}>{t(key)}</li>
                ))}
              </ul>
            </section>

            <Recurring items={data.recurring ?? []} />
            <History days={data.history ?? []} />
          </article>

          {/* One action to end the page: the petit plus when it is on, else the session. */}
          {extra && today ? (
            extra.answered_today > 0 ? (
              <p className="carnet__extra-done">{t('carnet.extra.done')}</p>
            ) : (
              <a href="#/carnet/plus" className="card carnet__extra" data-vt="kon-extra">
                <span className="carnet__extra-seal" lang="ja" aria-hidden="true">
                  足
                </span>
                <span className="carnet__extra-text">
                  <strong>{t('carnet.extra.title')}</strong>
                  <span>{t('carnet.extra.sub')}</span>
                </span>
                <Icon name="chevron-right" size={22} />
              </a>
            )
          ) : (
            <a href="#/session" className="link-action carnet__to-session">
              {t('carnet.toSession')}
            </a>
          )}
        </>
      )}
    </main>
  )
}
