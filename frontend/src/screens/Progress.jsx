import { useEffect, useState } from 'react'
import { getStats } from '../api.js'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import Icon from '../components/Icon.jsx'
import WeekDots from '../components/WeekDots.jsx'
import { errorMessage, SESSION_EXPIRED } from '../lib/errors.js'
import { count } from '../lib/format.js'
import { chartBars, chartSummary, formatPercent, frenchDate, lookupSummary, RETENTION_TARGET } from '../lib/stats.js'
import './Progress.css'

const CHART = { width: 336, height: 160, top: 20, bottom: 24, slot: 24, bar: 16 }

// Bar with 4px rounded top corners, anchored on the baseline.
function barPath(x, y, w, h) {
  const r = Math.min(4, h, w / 2)
  return `M${x},${y + h}V${y + r}Q${x},${y} ${x + r},${y}H${x + w - r}Q${x + w},${y} ${x + w},${y + r}V${y + h}Z`
}

function DayChart({ perDay }) {
  const bars = chartBars(perDay)
  const plot = CHART.height - CHART.top - CHART.bottom
  const base = CHART.top + plot
  const peak = bars.reduce((best, b, i) => (b.reviews > (bars[best]?.reviews ?? 0) ? i : best), -1)
  return (
    <svg
      className="chart"
      viewBox={`0 0 ${CHART.width} ${CHART.height}`}
      role="img"
      aria-label={chartSummary(perDay)}
    >
      <line className="chart__base" x1="0" x2={CHART.width} y1={base + 1} y2={base + 1} />
      {bars.map((b, i) => {
        const x = i * CHART.slot + (CHART.slot - CHART.bar) / 2
        const h = b.reviews > 0 ? Math.max(3, Math.round(b.ratio * plot)) : 0
        const cx = x + CHART.bar / 2
        const showValue = b.reviews > 0 && (b.today || i === peak)
        return (
          <g key={b.day} className={b.today ? 'chart__day chart__day--today' : 'chart__day'}>
            <title>{`${frenchDate(b.day)} : ${count(b.reviews, 'révision', 'révisions')}`}</title>
            <rect className="chart__hit" x={i * CHART.slot} y="0" width={CHART.slot} height={CHART.height} />
            {h > 0 && <path className="chart__bar" d={barPath(x, base - h, CHART.bar, h)} />}
            {showValue && (
              <text className="chart__value" x={cx} y={base - h - 6} textAnchor="middle">
                {b.reviews}
              </text>
            )}
            <text className="chart__label" x={cx} y={CHART.height - 6} textAnchor="middle">
              {b.label}
            </text>
          </g>
        )
      })}
    </svg>
  )
}

function Retention({ ratio }) {
  const percent = formatPercent(ratio)
  const target = formatPercent(RETENTION_TARGET)
  return (
    <section className="card progress__retention" aria-labelledby="retention-title">
      <h2 id="retention-title" className="progress__card-title">
        Rétention sur 30 jours
      </h2>
      {percent === null ? (
        <p className="muted">Pas encore assez de données. Continue tes révisions, le chiffre viendra.</p>
      ) : (
        <>
          <p className="progress__percent">{percent}</p>
          <div className="meter" aria-hidden="true">
            <div className="meter__fill" style={{ width: `${Math.min(1, Math.max(0, ratio)) * 100}%` }} />
            <div className="meter__target" style={{ left: `${RETENTION_TARGET * 100}%` }} />
          </div>
          <p className="progress__target">
            <span className="progress__target-mark" aria-hidden="true" /> Objectif {target} de bonnes réponses
          </p>
        </>
      )}
    </section>
  )
}

// "Ce que tu cherches": readings and meanings looked up in 30 days, and the most looked-up words.
function Lookups({ summary }) {
  return (
    <section className="card progress__lookups" aria-labelledby="lookups-title">
      <h2 id="lookups-title" className="progress__card-title">
        Ce que tu cherches
      </h2>
      <dl className="progress__figures progress__figures--plain">
        <div>
          <dt>Lectures cherchées</dt>
          <dd>{summary.reading}</dd>
        </div>
        <div>
          <dt>Sens cherchés</dt>
          <dd>{summary.meaning}</dd>
        </div>
      </dl>
      <p className="progress__note">Sur les 30 derniers jours.</p>
      {summary.top.length > 0 && (
        <>
          <h3 className="progress__sub-title">Les mots que tu cherches le plus</h3>
          <ol className="progress__top">
            {summary.top.map((word) => (
              <li key={word.slug} className="progress__top-item">
                <span className="progress__top-word">
                  <span lang="ja" className="progress__top-jp">
                    {word.jp}
                    {word.reading && word.reading !== word.jp && (
                      <span className="progress__top-reading"> {word.reading}</span>
                    )}
                  </span>
                  <span className="progress__top-fr">{word.meaning_fr}</span>
                </span>
                <span className="progress__top-count">{word.count} fois</span>
              </li>
            ))}
          </ol>
        </>
      )}
    </section>
  )
}

export default function Progress() {
  const [stats, setStats] = useState(null)
  const [banner, setBanner] = useState('')
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let ignore = false
    getStats()
      .then((data) => {
        if (ignore) return
        setStats(data)
        setBanner('')
      })
      .catch((error) => !ignore && setBanner(errorMessage(error)))
    return () => {
      ignore = true
    }
  }, [attempt])

  const lookups = lookupSummary(stats)

  return (
    <main className="progress">
      <header className="progress__head">
        <a href="#/" className="progress__back" aria-label="Retour à l'accueil">
          <Icon name="chevron-left" size={22} />
        </a>
        <div className="progress__title">
          <span lang="ja" className="progress__title-jp" aria-hidden="true">
            進歩
          </span>
          <h1 className="progress__title-fr">Progression</h1>
        </div>
      </header>

      <Banner
        action={
          banner === SESSION_EXPIRED ? (
            <Button variant="paper" size="sm" onClick={() => window.location.reload()}>
              Recharger
            </Button>
          ) : (
            <Button variant="paper" size="sm" onClick={() => setAttempt((n) => n + 1)}>
              Réessayer
            </Button>
          )
        }
      >
        {banner}
      </Banner>

      {stats === null && !banner && <p className="muted">On fait les comptes…</p>}

      {stats && (
        <>
          <section className="card progress__hero" aria-label="Tes mots">
            <div className="progress__solid">
              <span className="progress__hanko" lang="ja" aria-hidden="true">
                覚
              </span>
              <p className="progress__solid-text">
                <strong className="progress__solid-count">{stats.solid}</strong>
                <span>{stats.solid > 1 ? 'mots solides' : 'mot solide'}</span>
              </p>
            </div>
            <dl className="progress__figures">
              <div>
                <dt>En cours</dt>
                <dd>{stats.learning}</dd>
              </div>
              <div>
                <dt>Révisions en tout</dt>
                <dd>{stats.total_reviews}</dd>
              </div>
            </dl>
          </section>

          <Retention ratio={stats.retention_30d} />

          {stats.week && (
            <section className="card progress__week" aria-labelledby="week-title">
              <h2 id="week-title" className="progress__card-title">
                Cette semaine
              </h2>
              <WeekDots days={stats.week.days} done={stats.week.done} goal={stats.week.goal} />
            </section>
          )}

          {lookups && <Lookups summary={lookups} />}

          <section className="progress__days" aria-labelledby="days-title">
            <h2 id="days-title" className="progress__days-title">
              Tes 14 derniers jours
            </h2>
            {stats.per_day?.length > 0 && stats.per_day.every((d) => !d.reviews) && (
              <p className="muted">Aucune révision ces deux dernières semaines. La prochaine session lancera la courbe.</p>
            )}
            {stats.per_day?.length ? (
              <DayChart perDay={stats.per_day} />
            ) : (
              <p className="muted">Pas encore de révisions à montrer.</p>
            )}
          </section>
        </>
      )}

      <a href="#/placement" className="link-action progress__retest">
        Refaire le test de niveau
      </a>
    </main>
  )
}
