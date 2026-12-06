// Mon bilan (#/bilan): the learner's own analysis. Four views (overview, families, words, journal) and a word's
// page (#/bilan/mot/<slug>). Every view says in one sentence what to do when something is weak; no score, no
// comparison with anyone. Numbers come from the server (app/services/bilan.py); lib/bilan.js words them.
import { useEffect, useState } from 'react'
import { BILAN_EXPORT_URL, getBilan, getBilanExport, getBilanJournal, getBilanWord, getBilanWordPage } from '../api.js'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import Icon from '../components/Icon.jsx'
import { BarChart, LineChart, RateBar, StackedBarChart, StageBar } from '../components/bilan/Charts.jsx'
import { WordOrigin } from '../components/origins/LazyOrigin.jsx'
import { useT } from '../i18n/index.js'
import {
  adviceText,
  dateTime,
  familyName,
  FILTERS,
  kanjiOf,
  pct,
  rateOf,
  reasonText,
  seconds,
  shortDay,
  stabilityText,
  STAGES,
  TIME_GROUPS,
  timeDay,
  timeGroupOf,
  timeWeeks,
  VIEW_PATH,
  VIEWS,
} from '../lib/bilan.js'
import { errorMessage } from '../lib/errors.js'
import { kanjiHref } from '../lib/kanjiNav.js'
import { formatDay, RETENTION_TARGET } from '../lib/stats.js'
import { track } from '../lib/track.js'
import './Bilan.css'

function useLoad(load, deps) {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [attempt, setAttempt] = useState(0)
  useEffect(() => {
    let ignore = false
    setError('')
    load()
      .then((d) => !ignore && setData(d))
      .catch((e) => !ignore && setError(errorMessage(e)))
    return () => {
      ignore = true
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, attempt])
  return { data, error, retry: () => setAttempt((n) => n + 1) }
}

function Card({ title, children, className = '', id }) {
  return (
    <section className={`card bilan__card ${className}`} aria-labelledby={id}>
      <h2 id={id} className="bilan__card-title">
        {title}
      </h2>
      {children}
    </section>
  )
}

// The one sentence that says what to do (or nothing when all is well).
function Todo({ children }) {
  if (!children) return null
  return (
    <p className="bilan__todo">
      <span className="bilan__todo-mark" aria-hidden="true">
        ▶
      </span>{' '}
      {children}
    </p>
  )
}

// ---------------------------------------------------------------- overview

function Figures({ ov }) {
  const t = useT()
  const items = [
    // One definition of "mots retenus" (backend app/services/retained.py): words by their meaning card, readings apart.
    ['bilan.fig.solid', ov.words_retained ?? ov.solid],
    ['bilan.fig.readings', ov.readings_retained ?? 0],
    ['bilan.fig.onTheWay', ov.words_on_way ?? Math.max(0, ov.cards - ov.solid)],
    ['bilan.fig.reviews30', ov.reviews_30d],
    ['bilan.fig.days30', ov.active_days_30d],
    ['bilan.fig.minutes30', Math.round(ov.minutes_30d)],
    ['bilan.fig.memory', ov.memory_now == null ? '-' : pct(ov.memory_now)],
  ]
  return (
    <dl className="bilan__figures">
      {items.map(([key, value]) => (
        <div key={key}>
          <dt>{t(key)}</dt>
          <dd>{value}</dd>
        </div>
      ))}
    </dl>
  )
}

function Overview({ b }) {
  const t = useT()
  const ov = b.overview
  const weeks = ov.weeks ?? []
  const weekLabels = weeks.map((w) => shortDay(w.week))
  const ret = ov.retention_30d?.all
  const retention = rateOf(ret)
  const cal = b.calibration
  const curveReady = (ov.curve ?? []).some((c) => c.observed != null)
  const ex = b.exercises ?? {}
  return (
    <>
      <Card title={t('bilan.todo.title')} id="bilan-todo" className="bilan__advice">
        {b.advice?.length ? (
          <ul className="bilan__advice-list">
            {b.advice.map((a, i) => (
              <li key={i}>{adviceText(a)}</li>
            ))}
          </ul>
        ) : (
          <p>{t('bilan.todo.none')}</p>
        )}
      </Card>

      <Card title={t('bilan.overview.figures')} id="bilan-figures">
        <Figures ov={ov} />
        <p className="bilan__note">{t('bilan.memoryNote')}</p>
      </Card>

      <Card title={t('bilan.chart.solid')} id="bilan-solid">
        <LineChart
          series={[{ key: 'solid', name: t('bilan.fig.solid'), values: weeks.map((w) => w.solid) }]}
          showLast
          labels={weekLabels}
          every={3}
          label={t('bilan.chart.solidLabel', { list: weeks.map((w) => w.solid).join(', ') })}
        />
        <p className="bilan__note">{t('bilan.chart.solidNote')}</p>
      </Card>

      <Card title={t('bilan.chart.retention')} id="bilan-retention">
        <LineChart
          series={[
            { key: 'meaning', name: t('bilan.kind.meaning'), values: weeks.map((w) => rateOf(w.retention?.meaning)) },
            { key: 'reading', name: t('bilan.kind.reading'), values: weeks.map((w) => rateOf(w.retention?.reading)) },
          ]}
          labels={weekLabels}
          every={3}
          max={1}
          target={RETENTION_TARGET}
          format={pct}
          label={t('bilan.chart.retentionLabel')}
        />
        <p className="bilan__legend">
          <span className="bilan__key bilan__key--meaning" /> {t('bilan.kind.meaning')}{' '}
          <span className="bilan__key bilan__key--reading" /> {t('bilan.kind.reading')}{' '}
          <span className="bilan__key bilan__key--target" /> {t('bilan.target', { target: pct(RETENTION_TARGET) })}
        </p>
        <p className="bilan__note">
          {retention == null
            ? t('bilan.retention.none')
            : t('bilan.retention.now', { ok: pct(retention), n: ret.n, target: pct(RETENTION_TARGET) })}
        </p>
        {retention != null && ret.n >= 20 && retention < 0.85 && <Todo>{t('bilan.retention.todo')}</Todo>}
      </Card>

      <Card title={t('bilan.chart.days')} id="bilan-days">
        <BarChart
          rows={(ov.per_day ?? []).map((d) => ({ ...d, label: shortDay(d.day) }))}
          valueKey="reviews"
          partKey="again"
          every={7}
          highlightLast
          label={t('bilan.chart.daysLabel')}
          title={(d) => t('bilan.chart.dayTitle', { day: formatDay(d.day), n: d.reviews, again: d.again, min: d.minutes })}
        />
        <p className="bilan__legend">
          <span className="bilan__key bilan__key--bar" /> {t('bilan.legend.reviews')}{' '}
          <span className="bilan__key bilan__key--again" /> {t('bilan.legend.again')}
        </p>
      </Card>

      <TimeCard time={b.time} />

      <Card title={t('bilan.chart.forecast')} id="bilan-forecast">
        <BarChart
          rows={(ov.forecast ?? []).map((d) => ({ ...d, label: shortDay(d.day) }))}
          valueKey="due"
          every={3}
          label={t('bilan.chart.forecastLabel', { list: (ov.forecast ?? []).map((d) => d.due).join(', ') })}
          title={(d) => t('bilan.chart.forecastTitle', { day: formatDay(d.day), n: d.due })}
        />
        <p className="bilan__note">{t('bilan.chart.forecastNote')}</p>
      </Card>

      <Card title={t('bilan.stages.title')} id="bilan-stages">
        {['meaning', 'reading'].map((kind) => (
          <div key={kind} className="bilan__stage">
            <p className="bilan__stage-name">
              {t(`bilan.kind.${kind}`)}{' '}
              <span className="bilan__stage-count">
                {t('bilan.stages.count', { solid: ov.stages?.[kind]?.solid ?? 0, n: STAGES.reduce((sum, k) => sum + (ov.stages?.[kind]?.[k] ?? 0), 0) })}
              </span>
            </p>
            <StageBar
              stages={ov.stages?.[kind]}
              label={`${t(`bilan.kind.${kind}`)}: ${STAGES.map((k) => `${t(`bilan.stage.${k}`)} ${ov.stages?.[kind]?.[k] ?? 0}`).join(', ')}`}
            />
          </div>
        ))}
        <ul className="bilan__stage-legend">
          {STAGES.map((s) => (
            <li key={s}>
              <span className={`bilan__key bilan__key--stage-${s}`} /> {t(`bilan.stage.${s}`)}
            </li>
          ))}
        </ul>
      </Card>

      <Kinds kinds={b.kinds} />

      <Card title={t('bilan.cal.title')} id="bilan-cal">
        {cal.sure.n + cal.guess.n === 0 ? (
          <p className="bilan__note">{t('bilan.cal.none')}</p>
        ) : (
          <>
            <dl className="bilan__pairs">
              <div>
                <dt>{t('bilan.cal.sure', { n: cal.sure.n })}</dt>
                <dd>{pct(rateOf(cal.sure))}</dd>
              </div>
              <div>
                <dt>{t('bilan.cal.guess', { n: cal.guess.n })}</dt>
                <dd>{pct(rateOf(cal.guess))}</dd>
              </div>
            </dl>
            <p className="bilan__note">{t('bilan.cal.note', { n: cal.golden })}</p>
            {cal.golden > 0 && <Todo>{t('bilan.cal.todo')}</Todo>}
          </>
        )}
        {cal.hints.n > 0 && <p className="bilan__note">{t('bilan.cal.hints', { n: cal.hints.n, ok: cal.hints.rescued })}</p>}
      </Card>

      <Card title={t('bilan.curve.title')} id="bilan-curve">
        {curveReady ? (
          <>
            <LineChart
              series={[
                { key: 'observed', name: t('bilan.curve.observed'), values: ov.curve.map((c) => c.observed) },
                { key: 'predicted', name: t('bilan.curve.predicted'), values: ov.curve.map((c) => c.predicted) },
              ]}
              labels={ov.curve.map((c) => (c.to == null ? `${c.from}+` : `${c.from}-${c.to}`))}
              max={1}
              format={pct}
              label={t('bilan.curve.label')}
            />
            <p className="bilan__legend">
              <span className="bilan__key bilan__key--observed" /> {t('bilan.curve.observed')}{' '}
              <span className="bilan__key bilan__key--predicted" /> {t('bilan.curve.predicted')}
            </p>
          </>
        ) : null}
        <p className="bilan__note">{curveReady ? t('bilan.curve.note') : t('bilan.curve.none')}</p>
      </Card>

      <Card title={t('bilan.ex.title')} id="bilan-ex">
        <ul className="bilan__ex">
          {(ex.dojo ?? []).map((d) => (
            <li key={`dojo-${d.id}`}>{t('bilan.ex.dojo', { id: t(`dojo.contrast.${d.id}`), ok: pct(d.ok), n: d.n })}</li>
          ))}
          {(ex.jlpt_drills ?? []).map((d) => (
            <li key={`jlpt-${d.id}`}>{t('bilan.ex.jlpt', { id: t(`jlpt.section.${d.id}`), ok: pct(d.ok), n: d.n })}</li>
          ))}
          {(ex.story_questions ?? []).map((d) => (
            <li key={`story-${d.id}`}>{t(`bilan.ex.story.${d.id === 'pre' ? 'pre' : 'post'}`, { ok: pct(d.ok), n: d.n })}</li>
          ))}
          {ex.writing?.attempts > 0 && (
            <li>{t('bilan.ex.writing', { n: ex.writing.attempts, misses: ex.writing.misses, chars: ex.writing.missed_now.join(' ') || '-' })}</li>
          )}
          {ex.twins?.rounds > 0 && <li>{t('bilan.ex.twins', { n: ex.twins.rounds, ok: ex.twins.correct, total: ex.twins.questions })}</li>}
          {ex.scenes && Object.keys(ex.scenes).length > 0 && (
            <li>{t('bilan.ex.scenes', { easy: ex.scenes.easy ?? 0, hesitated: ex.scenes.hesitated ?? 0, stuck: ex.scenes.stuck ?? 0 })}</li>
          )}
        </ul>
        <p className="bilan__note">{t('bilan.ex.note')}</p>
      </Card>

      <ExportCard />
    </>
  )
}

const capitalised = (s) => (s ? s.charAt(0).toUpperCase() + s.slice(1) : s)

// Temps passé: active minutes per day by group of activities (30 days), and every activity this week and last week.
function TimeCard({ time }) {
  const t = useT()
  if (!time) return null
  const days = (time.days ?? []).map((d) => ({ ...timeDay(d), by: d.by, label: shortDay(d.day) }))
  const weeks = timeWeeks(time)
  const measured = days.some((d) => d.minutes > 0) || weeks.rows.length > 0
  const groupName = (g) => t(`bilan.time.group.${g}`)
  const activityName = (a) => t(`time.activity.${a}`)
  return (
    <Card title={t('bilan.time.title')} id="bilan-time">
      {measured ? (
        <>
          <StackedBarChart
            days={days}
            label={t('bilan.time.chartLabel', { list: days.map((d) => d.minutes).join(', ') })}
            title={(d) =>
              t('bilan.time.dayTitle', {
                day: formatDay(d.day),
                min: d.minutes,
                parts:
                  Object.entries(d.by ?? {})
                    .filter(([, s]) => s >= 30)
                    .map(([a, s]) => `${activityName(a)} ${Math.round(s / 60)}`)
                    .join(', ') || '-',
              })
            }
          />
          <ul className="bilan__stage-legend">
            {TIME_GROUPS.map((g) => (
              <li key={g}>
                <span className={`bilan__key bilan__key--t-${g}`} /> {groupName(g)}
              </li>
            ))}
          </ul>
          <table className="bilan__table bilan__time-table">
            <thead>
              <tr>
                <th scope="col">{t('bilan.time.activity')}</th>
                <th scope="col">{t('bilan.time.thisWeek')}</th>
                <th scope="col">{t('bilan.time.lastWeek')}</th>
              </tr>
            </thead>
            <tbody>
              {weeks.rows.map((r) => (
                <tr key={r.activity}>
                  <th scope="row">
                    <span className={`bilan__key bilan__key--t-${timeGroupOf(r.activity)}`} /> {capitalised(activityName(r.activity))}
                  </th>
                  <td>{t('bilan.time.minutes', { min: r.now })}</td>
                  <td>{t('bilan.time.minutes', { min: r.before })}</td>
                </tr>
              ))}
            </tbody>
            <tfoot>
              <tr>
                <th scope="row">{t('bilan.time.total')}</th>
                <td>{t('bilan.time.minutes', { min: weeks.total.now })}</td>
                <td>{t('bilan.time.minutes', { min: weeks.total.before })}</td>
              </tr>
            </tfoot>
          </table>
          {time.since && <p className="bilan__note">{t('bilan.time.since', { day: formatDay(time.since) })}</p>}
        </>
      ) : (
        <p className="bilan__note">{t('bilan.time.none')}</p>
      )}
      <p className="bilan__note">{t('bilan.time.note')}</p>
    </Card>
  )
}

function Kinds({ kinds }) {
  const t = useT()
  const m = kinds?.meaning
  const r = kinds?.reading
  if (!m || !r) return null
  const rows = [
    ['bilan.kinds.cards', m.cards, r.cards],
    ['bilan.kinds.solid', m.solid, r.solid],
    ['bilan.kinds.retention', pct(rateOf(m.retention)), pct(rateOf(r.retention))],
    ['bilan.kinds.again', pct(m.again_rate), pct(r.again_rate)],
    ['bilan.kinds.stability', stabilityText(m.median_stability), stabilityText(r.median_stability)],
    ['bilan.kinds.time', seconds(m.median_ms), seconds(r.median_ms)],
  ]
  const gap = m.solid + m.learning > 0 && r.cards < (m.solid + m.learning) / 2
  return (
    <Card title={t('bilan.kinds.title')} id="bilan-kinds">
      <table className="bilan__table">
        <thead>
          <tr>
            <th scope="col" />
            <th scope="col">{t('bilan.kind.meaning')}</th>
            <th scope="col">{t('bilan.kind.reading')}</th>
          </tr>
        </thead>
        <tbody>
          {rows.map(([key, a, b]) => (
            <tr key={key}>
              <th scope="row">{t(key)}</th>
              <td>{a}</td>
              <td>{b}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="bilan__note">{t('bilan.kinds.note')}</p>
      {gap && <Todo>{t('bilan.kinds.todo')}</Todo>}
    </Card>
  )
}

function ExportCard() {
  const t = useT()
  const [state, setState] = useState('')
  const copy = async () => {
    setState('busy')
    try {
      const data = await getBilanExport()
      await navigator.clipboard.writeText(JSON.stringify(data))
      setState('copied')
      track('bilan_export', { feature: 'bilan', props: { how: 'copy' } })
    } catch {
      setState('failed')
    }
  }
  return (
    <Card title={t('bilan.export.title')} id="bilan-export">
      <p>{t('bilan.export.text')}</p>
      <div className="bilan__export">
        <Button variant="paper" size="sm" onClick={copy} disabled={state === 'busy'}>
          {t('bilan.export.copy')}
        </Button>
        <a
          className="btn btn--paper btn--sm"
          href={BILAN_EXPORT_URL}
          download
          onClick={() => track('bilan_export', { feature: 'bilan', props: { how: 'file' } })}
        >
          {t('bilan.export.download')}
        </a>
      </div>
      <p className="bilan__note" role="status">
        {state === 'copied' ? t('bilan.export.copied') : state === 'failed' ? t('bilan.export.failed') : ''}
      </p>
    </Card>
  )
}

// ---------------------------------------------------------------- families

function Families({ b }) {
  const t = useT()
  const list = b.families ?? []
  const own = (() => {
    const all = list.filter((f) => f.kind === 'theme')
    const reviews = all.reduce((s, f) => s + f.reviews, 0)
    return reviews ? all.reduce((s, f) => s + f.again, 0) / reviews : null
  })()
  return (
    <>
      <p className="bilan__intro">{t('bilan.families.intro', { rate: pct(own) })}</p>
      {list.length === 0 && <p className="muted">{t('bilan.empty')}</p>}
      <ul className="bilan__families">
        {list.map((f) => (
          <li key={`${f.kind}-${f.id}`} className={`card bilan__family bilan__family--${f.status}`}>
            <div className="bilan__family-head">
              <h2 className="bilan__family-name">{familyName(f.id)}</h2>
              <span className={`bilan__chip bilan__chip--${f.status}`}>{t(`bilan.status.${f.status}`)}</span>
            </div>
            <p className="bilan__family-figures">
              {t('bilan.families.figures', { words: f.words, solid: f.solid, n: f.reviews })}
            </p>
            {f.reviews > 0 && (
              <p className="bilan__family-rate">
                <RateBar ratio={f.again_rate} warn={f.status === 'weak'} />
                <span>{t('bilan.families.again', { rate: pct(f.again_rate) })}</span>
              </p>
            )}
            {(f.lookups > 0 || f.wrong > 0 || f.leeches > 0) && (
              <p className="bilan__family-figures">
                {t('bilan.families.more', { lookups: f.lookups, wrong: f.wrong, leeches: f.leeches })}
              </p>
            )}
            {f.status === 'weak' && <Todo>{adviceText({ code: 'family', id: f.id })}</Todo>}
            {f.worst?.length > 0 && (
              <p className="bilan__worst">
                {f.worst.map((w) => (
                  <a key={w.slug} lang="ja" className="bilan__word-chip" href={`#/bilan/mot/${encodeURIComponent(w.slug)}`}>
                    {w.jp}
                  </a>
                ))}
              </p>
            )}
          </li>
        ))}
      </ul>
    </>
  )
}

// ---------------------------------------------------------------- words

function WordLine({ w }) {
  const t = useT()
  const m = w.meaning
  const r = w.reading_card
  return (
    <li className="bilan__word">
      <a className="bilan__word-link" href={`#/bilan/mot/${encodeURIComponent(w.slug)}`}>
        <span className="bilan__word-main">
          <span lang="ja" className="bilan__word-jp">
            {w.jp}
          </span>
          {w.reading !== w.jp && (
            <span lang="ja" className="bilan__word-reading">
              {w.reading}
            </span>
          )}
          <span className="bilan__word-fr">{w.meaning_fr}</span>
        </span>
        <span className="bilan__word-stats">
          {m && t('bilan.word.meaningShort', { s: stabilityText(m.stability), n: m.reviews })}
          {r && ` · ${t('bilan.word.readingShort', { s: stabilityText(r.stability), n: r.reviews })}`}
          {w.lookups?.recent > 0 && ` · ${t('bilan.word.looked', { n: w.lookups.recent })}`}
        </span>
        {w.tags.length > 0 && (
          <span className="bilan__tags">
            {w.tags.map((tag) => (
              <span key={tag} className={`bilan__tag bilan__tag--${tag}`}>
                {t(`bilan.tag.${tag}`)}
              </span>
            ))}
          </span>
        )}
      </a>
    </li>
  )
}

// The words by pages of 30, most trouble first (GET /api/bilan/wordlist): the page is not 45,000 px tall.
function Words() {
  const t = useT()
  const [filter, setFilter] = useState(() => {
    const f = new URLSearchParams(window.location.hash.split('?')[1] ?? '').get('f')
    return FILTERS.includes(f) ? f : 'all'
  })
  const [page, setPage] = useState(null) // {rows, total, counts, next_offset}
  const [state, setState] = useState('loading') // 'loading' | 'done' | an error message
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let ignore = false
    setState('loading')
    setPage(null)
    getBilanWordPage({ filter })
      .then((p) => {
        if (ignore) return
        setPage(p)
        setState('done')
      })
      .catch((e) => !ignore && setState(errorMessage(e)))
    return () => {
      ignore = true
    }
  }, [filter, attempt])

  const more = () => {
    setState('loading')
    getBilanWordPage({ filter, offset: page.next_offset })
      .then((p) => {
        setPage((prev) => ({ ...p, rows: [...(prev?.rows ?? []), ...p.rows] }))
        setState('done')
      })
      .catch((e) => setState(errorMessage(e)))
  }

  const counts = page?.counts ?? null
  const shown = page?.rows ?? []
  return (
    <>
      <div className="bilan__filters" role="group" aria-label={t('bilan.words.filters')}>
        {FILTERS.map((f) => (
          <button
            key={f}
            type="button"
            className={f === filter ? 'bilan__filter bilan__filter--on' : 'bilan__filter'}
            aria-pressed={f === filter}
            onClick={() => setFilter(f)}
          >
            {t(`bilan.filter.${f}`)} {counts && <span className="bilan__filter-n">{counts[f] ?? 0}</span>}
          </button>
        ))}
      </div>
      <p className="bilan__intro">{t(`bilan.filter.${filter}.hint`)}</p>
      {filter !== 'all' && shown.length > 0 && <Todo>{t(`bilan.filter.${filter}.todo`)}</Todo>}
      {state === 'done' && shown.length === 0 && <p className="muted">{t('bilan.words.none')}</p>}
      {shown.length > 0 && (
        <ul className="bilan__words card">
          {shown.map((w) => (
            <WordLine key={w.slug} w={w} />
          ))}
        </ul>
      )}
      {state === 'loading' && <p className="muted">{t('bilan.loading')}</p>}
      {state !== 'loading' && state !== 'done' && (
        <Failed error={state} retry={() => (page ? more() : setAttempt((n) => n + 1))} />
      )}
      {state === 'done' && page?.next_offset != null && (
        <Button variant="paper" size="md" onClick={more}>
          {t('bilan.words.more', { n: page.total - shown.length })}
        </Button>
      )}
    </>
  )
}

// ---------------------------------------------------------------- one word

function CardPanel({ kind, c }) {
  const t = useT()
  if (!c) {
    return (
      <div className="bilan__cardpanel">
        <h3>{t(`bilan.kind.${kind}`)}</h3>
        <p className="muted">{t(`bilan.word.no.${kind}`)}</p>
      </div>
    )
  }
  const rows = [
    ['bilan.word.state', t(`bilan.state.${c.solid ? 'solid' : c.state}`)],
    ['bilan.word.stability', stabilityText(c.stability)],
    ['bilan.word.difficulty', c.difficulty == null ? '-' : `${Math.round(c.difficulty * 10) / 10} / 10`],
    ['bilan.word.recall', c.retrievability == null ? '-' : pct(c.retrievability)],
    ['bilan.word.due', formatDay(new Date(c.due).toISOString().slice(0, 10))],
    ['bilan.word.reviews', c.reviews],
    ['bilan.word.again', c.again],
    ['bilan.word.lapses', c.lapses],
    ['bilan.word.time', seconds(c.median_ms)],
  ]
  return (
    <div className="bilan__cardpanel">
      <h3>{t(`bilan.kind.${kind}`)}</h3>
      <dl className="bilan__kv">
        {rows.map(([key, value]) => (
          <div key={key}>
            <dt>{t(key)}</dt>
            <dd>{value}</dd>
          </div>
        ))}
      </dl>
    </div>
  )
}

function Entry({ e, showWord = true }) {
  const t = useT()
  return (
    <li className={`bilan__entry bilan__entry--r${e.rating}`}>
      <span className="bilan__entry-when">{dateTime(e.at)}</span>
      {showWord && (
        <a lang="ja" className="bilan__entry-jp" href={`#/bilan/mot/${encodeURIComponent(e.slug)}`}>
          {e.jp}
        </a>
      )}
      <span className="bilan__entry-kind">{t(`bilan.kind.${e.kind}`)}</span>
      <span className={`bilan__rating bilan__rating--${e.rating}`}>{t(`bilan.rating.${e.rating}`)}</span>
      <span className="bilan__entry-more">
        {e.typed && (
          <>
            <span lang="ja">{e.typed}</span> ({t(`bilan.verdict.${e.verdict}`)})
            {e.confident === true && ` · ${t('bilan.entry.sure')}`}
            {e.confident === false && ` · ${t('bilan.entry.guess')}`}
            {e.first_typed && ` · ${t('bilan.entry.hint', { first: e.first_typed })}`}
            {e.confused_with && ` · ${t('bilan.entry.confused', { with: e.confused_with })}`}
            {' · '}
          </>
        )}
        {e.elapsed_days != null && `${t('bilan.entry.after', { d: stabilityText(e.elapsed_days) })} · `}
        {t('bilan.entry.next', { d: stabilityText(e.interval_days) })}
        {e.duration_ms != null && ` · ${seconds(e.duration_ms)}`}
      </span>
    </li>
  )
}

function Word({ slug }) {
  const t = useT()
  const { data, error, retry } = useLoad(() => getBilanWord(slug), [slug])
  if (error) return <Failed error={error} retry={retry} />
  if (!data) return <p className="muted">{t('bilan.loading')}</p>
  const w = data.word
  const todo = w.tags.length ? t(`bilan.filter.${w.tags[0]}.todo`) : null
  return (
    <>
      <section className="card bilan__card bilan__wordhead">
        <p lang="ja" className="bilan__wordhead-jp">
          {w.jp}
        </p>
        <p lang="ja" className="bilan__wordhead-reading">
          {w.reading}
        </p>
        <p className="bilan__wordhead-fr">{w.meaning_fr}</p>
        <p className="bilan__note">
          {familyName(w.theme)}
          {w.family && ` · ${familyName(w.family)}`}
        </p>
        {w.tags.length > 0 && (
          <span className="bilan__tags">
            {w.tags.map((tag) => (
              <span key={tag} className={`bilan__tag bilan__tag--${tag}`}>
                {t(`bilan.tag.${tag}`)}
              </span>
            ))}
          </span>
        )}
        {w.reasons.length > 0 && (
          <ul className="bilan__reasons">
            {w.reasons.map((r, i) => {
              const text = reasonText(r)
              return text ? <li key={i}>{text}</li> : null
            })}
          </ul>
        )}
        <Todo>{todo}</Todo>
        <WordOrigin slug={w.slug} className="bilan__origin" />
        {w.kanji && (
          <p className="bilan__links">
            {kanjiOf(w.jp).map((c) => (
              <a key={c} className="link-action" href={kanjiHref(c, w.jp)}>
                {t('bilan.word.kanji', { c })}
              </a>
            ))}
          </p>
        )}
      </section>

      <section className="card bilan__card bilan__cards" aria-label={t('bilan.word.cards')}>
        <CardPanel kind="meaning" c={w.meaning} />
        <CardPanel kind="reading" c={w.reading_card} />
      </section>

      {data.confused.length > 0 && (
        <Card title={t('bilan.word.confused')} id="bilan-word-confused">
          <p className="bilan__worst">
            {data.confused.map((o) => (
              <a key={o.slug} className="bilan__word-chip" lang="ja" href={`#/bilan/mot/${encodeURIComponent(o.slug)}`}>
                {o.jp} {o.reading !== o.jp ? `(${o.reading})` : ''}
              </a>
            ))}
          </p>
        </Card>
      )}

      <Card title={t('bilan.word.history', { n: data.history.length })} id="bilan-word-history">
        {data.history.length === 0 ? (
          <p className="muted">{t('bilan.word.noHistory')}</p>
        ) : (
          <ol className="bilan__journal">
            {data.history.map((e) => (
              <Entry key={e.id} e={e} showWord={false} />
            ))}
          </ol>
        )}
      </Card>

      {data.lookups.length > 0 && (
        <Card title={t('bilan.word.lookups', { n: data.lookups.length })} id="bilan-word-lookups">
          <ul className="bilan__lookups">
            {data.lookups.map((lk, i) => (
              <li key={i}>
                {dateTime(lk.at)} · {t(`bilan.lookup.${lk.kind}`)} ·{' '}
                {lk.story ? (
                  <a href={`#/story/${encodeURIComponent(lk.story)}`} lang="ja">
                    {lk.story_jp}
                  </a>
                ) : (
                  t('bilan.lookup.session')
                )}
              </li>
            ))}
          </ul>
        </Card>
      )}
    </>
  )
}

// ---------------------------------------------------------------- journal

function Journal() {
  const t = useT()
  const [entries, setEntries] = useState([])
  const [next, setNext] = useState(null)
  const [state, setState] = useState('loading')
  const load = (before) => {
    setState('loading')
    getBilanJournal({ before, limit: 50 })
      .then((page) => {
        setEntries((cur) => (before ? [...cur, ...page.entries] : page.entries))
        setNext(page.next_before)
        setState('done')
      })
      .catch((e) => setState(errorMessage(e)))
  }
  useEffect(() => {
    load(null)
  }, [])
  return (
    <>
      <p className="bilan__intro">{t('bilan.journal.intro')}</p>
      {entries.length > 0 && (
        <ol className="bilan__journal card">
          {entries.map((e) => (
            <Entry key={e.id} e={e} />
          ))}
        </ol>
      )}
      {state === 'done' && entries.length === 0 && <p className="muted">{t('bilan.journal.none')}</p>}
      {state === 'loading' && <p className="muted">{t('bilan.loading')}</p>}
      {state !== 'loading' && state !== 'done' && <Failed error={state} retry={() => load(next)} />}
      {state === 'done' && next && (
        <Button variant="paper" size="md" onClick={() => load(next)}>
          {t('bilan.journal.more')}
        </Button>
      )}
    </>
  )
}

// ---------------------------------------------------------------- the screen

function Failed({ error, retry }) {
  const t = useT()
  return (
    <Banner
      action={
        <Button variant="paper" size="sm" onClick={retry}>
          {t('common.retry')}
        </Button>
      }
    >
      {error}
    </Banner>
  )
}

function Summary({ view }) {
  const t = useT()
  const { data, error, retry } = useLoad(getBilan, [])
  if (error) return <Failed error={error} retry={retry} />
  if (!data) return <p className="muted">{t('bilan.loading')}</p>
  if (data.overview.reviews_total === 0 && data.words === 0) return <p className="bilan__intro">{t('bilan.empty')}</p>
  return view === 'families' ? <Families b={data} /> : <Overview b={data} />
}

export default function Bilan({ view = 'overview', slug = null }) {
  const t = useT()
  useEffect(() => {
    track('bilan_open', { feature: 'bilan', props: { view } })
  }, [view])
  return (
    <main className="bilan">
      <header className="bilan__head">
        <a href={view === 'word' ? '#/bilan/mots' : '#/moi'} className="bilan__back" aria-label={t(view === 'word' ? 'bilan.backWords' : 'bilan.backProgress')}>
          <Icon name="chevron-left" size={22} />
        </a>
        <div className="bilan__title">
          <span lang="ja" className="bilan__title-jp" aria-hidden="true">
            振り返り
          </span>
          <h1 className="bilan__title-fr">{t('bilan.title')}</h1>
        </div>
      </header>
      {view !== 'word' && (
        <nav className="bilan__views" aria-label={t('bilan.views')}>
          {VIEWS.map((v) => (
            <a key={v} href={VIEW_PATH[v]} className={v === view ? 'bilan__view bilan__view--on' : 'bilan__view'} aria-current={v === view ? 'page' : undefined}>
              {t(`bilan.view.${v}`)}
            </a>
          ))}
        </nav>
      )}
      {(view === 'overview' || view === 'families') && <Summary view={view} />}
      {view === 'words' && <Words />}
      {view === 'journal' && <Journal />}
      {view === 'word' && slug && <Word slug={slug} />}
    </main>
  )
}
