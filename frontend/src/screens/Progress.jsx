import { useEffect, useState } from 'react'
import { getMe, getPitfalls, getStats, getTwins, listStories, updateSettings } from '../api.js'
import Companions from '../components/Companions.jsx'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import Icon from '../components/Icon.jsx'
import { HelpButton, HelpText } from '../components/RetainedHelp.jsx'
import WeekDots from '../components/WeekDots.jsx'
import { errorMessage, sessionExpired } from '../lib/errors.js'
import { t, useT } from '../i18n/index.js'
import { pitfallCount } from '../lib/pitfalls.js'
import { clampSetting } from '../lib/review.js'
import { chartBars, chartSummary, formatPercent, formatDay, lookupSummary, RETENTION_TARGET } from '../lib/stats.js'
import { TwinRow } from './Twins.jsx'
import { previewGroups } from '../lib/twins.js'
import './Progress.css'

// Les jumeaux (Labo switch `twins`): a few of the learner's groups, and the way to all of them.
function TwinsSection({ data }) {
  const t = useT()
  const shown = previewGroups(data.groups)
  return (
    <section className="card progress__twins" aria-labelledby="twins-progress-title">
      <h2 id="twins-progress-title" className="progress__card-title">
        <span lang="ja" aria-hidden="true">
          双子
        </span>{' '}
        {t('twins.title')}
      </h2>
      {shown.length > 0 ? (
        <ul className="twins-list">
          {shown.map((g) => (
            <TwinRow key={g.key} group={g} />
          ))}
        </ul>
      ) : (
        <p className="progress__twins-none">{t('twins.progressNone', { n: data.waiting })}</p>
      )}
      {data.groups.length > 0 && (
        <a href="#/jumeaux" className="link-action progress__twins-all">
          {t('twins.allCount', { n: data.groups.length })}
        </a>
      )}
    </section>
  )
}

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
            <title>{t('chart.dayTitle', { date: formatDay(b.day), reviews: t('count.reviews', { n: b.reviews }) })}</title>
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
  const t = useT()
  const percent = formatPercent(ratio)
  const target = formatPercent(RETENTION_TARGET)
  return (
    <section className="card progress__retention" aria-labelledby="retention-title">
      <h2 id="retention-title" className="progress__card-title">
        {t('progress.retention')}
      </h2>
      {percent === null ? (
        <p className="muted">{t('progress.notEnough')}</p>
      ) : (
        <>
          <p className="progress__percent">{percent}</p>
          <div className="meter" aria-hidden="true">
            <div className="meter__fill" style={{ width: `${Math.min(1, Math.max(0, ratio)) * 100}%` }} />
            <div className="meter__target" style={{ left: `${RETENTION_TARGET * 100}%` }} />
          </div>
          <p className="progress__target">
            <span className="progress__target-mark" aria-hidden="true" /> {t('progress.target', { target })}
          </p>
        </>
      )}
    </section>
  )
}

// "What you look up": readings and meanings looked up in 30 days, and the most looked-up words.
function Lookups({ summary }) {
  const t = useT()
  return (
    <section className="card progress__lookups" aria-labelledby="lookups-title">
      <h2 id="lookups-title" className="progress__card-title">
        {t('progress.lookups')}
      </h2>
      <dl className="progress__figures progress__figures--plain">
        <div>
          <dt>{t('progress.readingsLooked')}</dt>
          <dd>{summary.reading}</dd>
        </div>
        <div>
          <dt>{t('progress.meaningsLooked')}</dt>
          <dd>{summary.meaning}</dd>
        </div>
      </dl>
      <p className="progress__note">{t('progress.last30')}</p>
      {summary.top.length > 0 && (
        <>
          <h3 className="progress__sub-title">{t('progress.topLookups')}</h3>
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
                <span className="progress__top-count">{t('common.times', { n: word.count })}</span>
              </li>
            ))}
          </ol>
        </>
      )}
    </section>
  )
}

// One "retained" counter with its hanko: 覚 for meanings, 読 for readings; below it, the cards on their way.
function Solid({ value, learning, hanko, labelKey, children }) {
  const t = useT()
  const n = Math.max(0, Number(value) || 0)
  const onWay = Math.max(0, Number(learning) || 0)
  return (
    <div className="progress__solid">
      <span className="progress__hanko" lang="ja" aria-hidden="true">
        {hanko}
      </span>
      <div className="progress__solid-text">
        <strong className="progress__solid-count">{n}</strong>
        <span className="progress__solid-label">
          {t(labelKey, { n })}
          {children}
        </span>
        <span className="progress__solid-way">{t('common.onTheWay', { n: onWay })}</span>
      </div>
    </div>
  )
}

const SETTINGS = [
  { key: 'new_per_day', label: 'progress.newPerDay', min: 0, max: 30 },
  { key: 'reading_per_day', label: 'progress.readingsPerDay', min: 0, max: 20 },
]

function Stepper({ id, label, value, min, max, onChange, busy }) {
  return (
    <div className="stepper">
      <span id={`${id}-label`} className="stepper__label">
        {label}
      </span>
      <div className="stepper__controls" role="group" aria-labelledby={`${id}-label`}>
        <button
          type="button"
          className="stepper__btn"
          aria-label={t('progress.oneLess', { label })}
          onClick={() => onChange(value - 1)}
          disabled={busy || value <= min}
        >
          −
        </button>
        <output className="stepper__value" aria-live="polite">
          {value}
        </output>
        <button
          type="button"
          className="stepper__btn"
          aria-label={t('progress.oneMore', { label })}
          onClick={() => onChange(value + 1)}
          disabled={busy || value >= max}
        >
          +
        </button>
      </div>
    </div>
  )
}

// Settings: new words and new readings per day, saved at each step.
function Settings({ me, onSaved, onError }) {
  const t = useT()
  const [busy, setBusy] = useState(false)
  const change = async (key, min, max, value) => {
    const next = clampSetting(value, min, max)
    if (next === me[key]) return
    setBusy(true)
    try {
      const saved = await updateSettings({ [key]: next })
      onSaved({ ...me, ...(saved && typeof saved === 'object' ? saved : { [key]: next }) })
    } catch (error) {
      onError(error)
    } finally {
      setBusy(false)
    }
  }
  return (
    <section className="card progress__settings" aria-labelledby="settings-title">
      <h2 id="settings-title" className="progress__card-title">
        {t('progress.settings')}
      </h2>
      {SETTINGS.filter((s) => me[s.key] != null).map((s) => (
        <Stepper
          key={s.key}
          id={`setting-${s.key}`}
          label={t(s.label)}
          value={clampSetting(me[s.key], s.min, s.max)}
          min={s.min}
          max={s.max}
          busy={busy}
          onChange={(v) => change(s.key, s.min, s.max, v)}
        />
      ))}
      <p className="progress__note">{t('progress.nextSession')}</p>
    </section>
  )
}

export default function Progress() {
  const t = useT()
  const [stats, setStats] = useState(null)
  const [banner, setBanner] = useState('')
  const [attempt, setAttempt] = useState(0)
  const [pitfalls, setPitfalls] = useState(0)
  const [me, setMe] = useState(null)
  const [stories, setStories] = useState(null)
  const [help, setHelp] = useState(false)
  const [twins, setTwins] = useState(null)

  // Pitfalls and settings are extras: the page stands without them.
  useEffect(() => {
    let ignore = false
    getPitfalls()
      .then((data) => !ignore && setPitfalls(pitfallCount(data)))
      .catch(() => {})
    getMe()
      .then((data) => !ignore && setMe(data))
      .catch(() => {})
    listStories()
      .then((data) => !ignore && setStories(Array.isArray(data) ? data : []))
      .catch(() => {})
    getTwins() // 403 when switched off: no section
      .then((data) => !ignore && setTwins(Array.isArray(data?.groups) ? data : null))
      .catch(() => !ignore && setTwins(null))
    return () => {
      ignore = true
    }
  }, [attempt])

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
        <a href="#/" className="progress__back" aria-label={t('common.backHome')}>
          <Icon name="chevron-left" size={22} />
        </a>
        <div className="progress__title">
          <span lang="ja" className="progress__title-jp" aria-hidden="true">
            進歩
          </span>
          <h1 className="progress__title-fr">{t('progress.title')}</h1>
        </div>
      </header>

      {/* Mon bilan first: at the bottom of the cards, it was never seen on a phone. Shown before the stats load. */}
      <a href="#/bilan" className="card progress__bilan">
        <span className="progress__bilan-hanko" lang="ja" aria-hidden="true">
          振
        </span>
        <span className="progress__bilan-text">
          <strong>{t('bilan.progressLink')}</strong>
          <span>{t('bilan.progressSub')}</span>
        </span>
        <Icon name="chevron-right" size={22} />
      </a>

      <Banner
        action={
          banner === sessionExpired() ? (
            <Button variant="paper" size="sm" onClick={() => window.location.reload()}>
              {t('common.reload')}
            </Button>
          ) : (
            <Button variant="paper" size="sm" onClick={() => setAttempt((n) => n + 1)}>
              {t('common.retry')}
            </Button>
          )
        }
      >
        {banner}
      </Banner>

      {stats === null && !banner && <p className="muted">{t('progress.loading')}</p>}

      {stats && (
        <>
          <section className="card progress__hero" aria-label={t('progress.yourWords')}>
            <div className="progress__solids">
              <Solid value={stats.solid_meaning ?? stats.solid} learning={stats.meaning_learning} hanko="覚" labelKey="words.retained">
                <HelpButton open={help} onToggle={() => setHelp((o) => !o)} controls="progress-retained-help" />
              </Solid>
              <Solid value={stats.solid_reading ?? 0} learning={stats.reading_learning} hanko="読" labelKey="readings.retained" />
            </div>
            <HelpText id="progress-retained-help" open={help} />
            <dl className="progress__figures">
              <div>
                <dt>{t('progress.learning')}</dt>
                <dd>{stats.learning}</dd>
              </div>
              <div>
                <dt>{t('progress.totalReviews')}</dt>
                <dd>{stats.total_reviews}</dd>
              </div>
            </dl>
          </section>

          <Retention ratio={stats.retention_30d} />

          {stats.week && (
            <section className="card progress__week" aria-labelledby="week-title">
              <h2 id="week-title" className="progress__card-title">
                {t('progress.thisWeek')}
              </h2>
              <WeekDots days={stats.week.days} done={stats.week.done} goal={stats.week.goal} />
            </section>
          )}

          {pitfalls > 0 && (
            <a href="#/pieges" className="btn btn--paper btn--md btn--block progress__pitfalls">
              <span>{t('progress.pitfalls', { n: pitfalls })}</span>
              <span className="btn__sub">{t('progress.pitfallsSub')}</span>
            </a>
          )}

          {twins && <TwinsSection data={twins} />}

          {me && me.flags?.ear_dojo !== false && (
            <a href="#/dojo" className="btn btn--paper btn--md btn--block progress__dojo">
              <span>{t('progress.dojo')}</span>
              <span className="btn__sub">{t('progress.dojoSub')}</span>
            </a>
          )}

          {me && me.flags?.speaking !== false && (
            <a href="#/scenes" className="btn btn--paper btn--md btn--block progress__scenes">
              <span>{t('scenes.progressLink')}</span>
              <span className="btn__sub">{t('scenes.progressSub')}</span>
            </a>
          )}

          {me && me.flags?.kanji !== false && (
            <a href="#/kanji" className="btn btn--paper btn--md btn--block progress__kanji">
              <span>{t('kanji.progressLink')}</span>
              <span className="btn__sub">{t('kanji.progressSub')}</span>
            </a>
          )}

          {me && me.flags?.writing !== false && (
            <a href="#/ecrire" className="btn btn--paper btn--md btn--block progress__writing">
              <span>{t('writing.progressLink')}</span>
              <span className="btn__sub">{t('writing.progressSub')}</span>
            </a>
          )}

          {me?.flags?.jlpt !== false && (
            <a href="#/jlpt" className="btn btn--paper btn--md btn--block progress__jlpt">
              <span>{t('jlpt.progressLink')}</span>
              <span className="btn__sub">{t('jlpt.progressSub')}</span>
            </a>
          )}

          <a href="#/profil" className="btn btn--paper btn--md btn--block progress__profile">
            <span>{t('home.profileLink')}</span>
            <span className="btn__sub">{t('progress.profileSub')}</span>
          </a>

          {stories && <Companions stories={stories} />}

          {lookups && <Lookups summary={lookups} />}

          <section className="progress__days" aria-labelledby="days-title">
            <h2 id="days-title" className="progress__days-title">
              {t('progress.days')}
            </h2>
            {stats.per_day?.length > 0 && stats.per_day.every((d) => !d.reviews) && (
              <p className="muted">{t('progress.noReviews14')}</p>
            )}
            {stats.per_day?.length ? (
              <DayChart perDay={stats.per_day} />
            ) : (
              <p className="muted">{t('progress.noReviewsYet')}</p>
            )}
          </section>
        </>
      )}

      {me && <Settings me={me} onSaved={setMe} onError={(error) => setBanner(errorMessage(error))} />}

      <a href="#/placement" className="link-action progress__retest">
        {t('progress.retest')}
      </a>
    </main>
  )
}
