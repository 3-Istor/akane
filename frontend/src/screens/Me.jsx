import { useState } from 'react'
import AfterMove from '../components/AfterMove.jsx'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import Companions from '../components/Companions.jsx'
import { HelpButton, HelpText } from '../components/RetainedHelp.jsx'
import { EntryRow, ScreenHead } from '../components/Screen.jsx'
import WeekDots from '../components/WeekDots.jsx'
import QuartersMap from '../components/quartiers/QuartersMap.jsx'
import { t, useT } from '../i18n/index.js'
import { errorMessage, sessionExpired } from '../lib/errors.js'
import { firstVisit } from '../lib/motion.js'
import { useKept } from '../lib/kept.js'
import { chartBars, chartSummary, formatDay, formatPercent, lookupSummary, RETENTION_TARGET } from '../lib/stats.js'
import './Me.css'
import './Practice.css'

// Moi (#/moi, the fourth tab): where you stand (retained words, retention, the week), then everything about you:
// Mon bilan, your profile, the village, Réglages, Expériences (the Labo) and, for admins, the dashboard. The practice
// moved to Pratiquer, the settings to Réglages.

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

const ENTRIES = [
  { id: 'bilan', href: '#/bilan', hanko: '振', title: 'bilan.progressLink', sub: 'bilan.progressSub', accent: true },
  // Le carnet de Kon: only for a learner Kon prepares sessions for, with the switch on.
  { id: 'carnet', href: '#/carnet', hanko: '帳', title: 'me.carnet', sub: 'me.carnetSub', carnet: true },
  { id: 'profile', href: '#/profil', hanko: '名', title: 'home.profileLink', sub: 'progress.profileSub' },
  { id: 'village', href: '#/village', hanko: '村', title: 'village.title', sub: 'me.villageSub' },
  { id: 'settings', href: '#/moi/reglages', hanko: '設', title: 'settings.title', sub: 'me.settingsSub' },
  // Les nouveautés: the count of entries not seen yet as its badge (GET /api/me news_unseen).
  { id: 'news', href: '#/nouveautes', hanko: '新', title: 'me.news', sub: 'me.newsSub', news: true },
  { id: 'labo', href: '#/moi/experiences', hanko: '試', title: 'me.experiences', sub: 'me.experiencesSub' },
  { id: 'admin', href: '#/moi/admin', hanko: '管', title: 'admin.title', sub: 'me.adminSub', admin: true },
]

const SHORT_ME = { bilan: 'Mon bilan', carnet: 'Carnet de Kon', profile: 'Profil', village: 'Village', settings: 'Réglages', news: 'Nouveautés', admin: 'Tableau de bord' }

export default function Me() {
  const t = useT()
  const [attempt, setAttempt] = useState(0)
  const [help, setHelp] = useState(false)
  const [stagger] = useState(() => firstVisit('me'))
  // Drawn at once when Home fetched them a moment ago (lib/kept.js), then refreshed after the move if they changed.
  // The account (for the admin's entry) and the companions are extras: the page stands without them.
  const statsKept = useKept('/stats', attempt)
  const me = useKept('/me', attempt).data
  const storiesKept = useKept('/stories', attempt).data
  const stats = statsKept.data
  const stories = storiesKept ? (Array.isArray(storiesKept) ? storiesKept : []) : null
  const banner = statsKept.error && !stats ? errorMessage(statsKept.error) : ''

  const lookups = lookupSummary(stats)
  const carnetOn = me?.ai_plan === true && me?.flags?.night_plan !== false && me?.flags?.kon_notebook !== false
  const entries = ENTRIES.filter((e) => (!e.admin || me?.is_admin === true) && (!e.carnet || carnetOn))

  return (
    <main className="progress me">
      <ScreenHead jp="私" title={t('me.title')} />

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

      {/* The summary keeps its height while the numbers come: nothing below it jumps. */}
      <section className="card progress__hero" aria-label={t('progress.yourWords')} aria-busy={stats ? undefined : 'true'}>
        {stats ? (
          <>
            <div className="progress__solids">
              <Solid value={stats.solid_meaning ?? stats.solid} learning={stats.meaning_learning} hanko="覚" labelKey="words.retained">
                <HelpButton open={help} onToggle={() => setHelp((o) => !o)} controls="progress-retained-help" />
              </Solid>
              <Solid value={stats.solid_reading ?? 0} learning={stats.reading_learning} hanko="読" labelKey="readings.retained" />
            </div>
            <HelpText id="progress-retained-help" open={help} />
            {stats.week && <WeekDots days={stats.week.days} done={stats.week.done} goal={stats.week.goal} />}
          </>
        ) : (
          !banner && <p className="muted me__loading">{t('progress.loading')}</p>
        )}
      </section>

      {/* Maquette UX : la carte en aperçu, ouverte en plein écran d'un toucher. */}
      <div className="me__map-peek">
        <QuartersMap />
        <a href="#/quartiers" className="me__map-open">
          Ouvrir la carte des quartiers
        </a>
      </div>

      <ul className="practice__grid me__grid">
        {[...entries.slice(0, 1), { id: 'fonctions', href: '#/moi/experiences', hanko: '覧', short: 'Mes fonctions' }, ...entries.slice(1)]
          .filter((e) => e.id !== 'labo')
          .map((e) => (
            <li key={e.id}>
              <a href={e.href} className="practice__tile">
                <span className="practice__tile-hanko" lang="ja" aria-hidden="true">
                  {e.hanko}
                </span>
                <span className="practice__tile-name">{e.short ?? SHORT_ME[e.id] ?? t(e.title)}</span>
                {e.news && me?.news_unseen > 0 && <span className="me__badge">{me.news_unseen}</span>}
              </a>
            </li>
          ))}
      </ul>
      <p className="me__more">
        Rétention, recherches et tes 14 derniers jours sont dans{' '}
        <a href="#/bilan" className="link-action">
          Mon bilan
        </a>
        ; tes compagnons, tes cartes en cours et tes révisions sur ton{' '}
        <a href="#/profil" className="link-action">
          profil
        </a>
        .
      </p>

      {/* Below the fold: drawn once the move into Moi has ended (AfterMove), never inside it. */}
      {false && stats && (
        <AfterMove minHeight={600}>
          <Retention ratio={stats.retention_30d} />

          {stories && <Companions stories={stories} />}

          {lookups && <Lookups summary={lookups} />}

          <section className="progress__days" aria-labelledby="days-title">
            <h2 id="days-title" className="progress__days-title">
              {t('progress.days')}
            </h2>
            {stats.per_day?.length > 0 && stats.per_day.every((d) => !d.reviews) && <p className="muted">{t('progress.noReviews14')}</p>}
            {stats.per_day?.length ? <DayChart perDay={stats.per_day} /> : <p className="muted">{t('progress.noReviewsYet')}</p>}
          </section>
        </AfterMove>
      )}

      <a href="#/placement" className="link-action progress__retest">
        {t('progress.retest')}
      </a>
    </main>
  )
}
