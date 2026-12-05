// Mon bilan: small charts in plain SVG, drawn on the paper cards (indigo ink, vermilion accent).
import { bars, linePoints, pathOf, stageSegments } from '../../lib/bilan.js'

const W = 336

// Bars, one per row; `part` (the "again" share) in vermilion at the foot of each bar. `labels`: the x labels to show.
export function BarChart({ rows, valueKey = 'value', partKey = null, label, title, height = 140, every = 1, highlightLast = false }) {
  const list = bars(rows, valueKey, partKey)
  const top = 16
  const bottom = 20
  const plot = height - top - bottom
  const base = top + plot
  const slot = list.length ? W / list.length : W
  const barW = Math.max(3, Math.min(18, slot * 0.7))
  const peak = list.reduce((best, b, i) => (b.value > (list[best]?.value ?? 0) ? i : best), -1)
  return (
    <svg className="bchart" viewBox={`0 0 ${W} ${height}`} role="img" aria-label={label}>
      <line className="bchart__base" x1="0" x2={W} y1={base + 1} y2={base + 1} />
      {list.map((b, i) => {
        const h = b.value > 0 ? Math.max(2, b.ratio * plot) : 0
        const ph = b.part > 0 ? Math.max(2, b.partRatio * plot) : 0
        const x = i * slot + (slot - barW) / 2
        const last = highlightLast && i === list.length - 1
        return (
          <g key={i}>
            <title>{title(b)}</title>
            {h > 0 && <rect className={last ? 'bchart__bar bchart__bar--now' : 'bchart__bar'} x={x} y={base - h} width={barW} height={h} rx="2" />}
            {ph > 0 && <rect className="bchart__part" x={x} y={base - ph} width={barW} height={ph} rx="2" />}
            {b.value > 0 && i === peak && (
              <text className="bchart__value" x={x + barW / 2} y={base - h - 4} textAnchor="middle">
                {b.value}
              </text>
            )}
            {(list.length - 1 - i) % every === 0 && b.label && (
              <text className="bchart__label" x={x + barW / 2} y={height - 5} textAnchor="middle">
                {b.label}
              </text>
            )}
          </g>
        )
      })}
    </svg>
  )
}

// Lines (null values leave a gap), an optional dashed target, x labels under the points.
export function LineChart({ series, labels = [], label, max, target = null, height = 150, format = (v) => v, every = 1, showLast = false }) {
  const box = { width: W, height, top: 18, bottom: 22, left: 8, right: 8, max }
  const firstPoints = linePoints(series[0]?.values ?? [], box)
  const lastPoint = [...firstPoints].reverse().find((p) => p.y != null)
  const targetY = target != null ? linePoints([target], { ...box }).map((p) => p.y)[0] : null
  return (
    <svg className="lchart" viewBox={`0 0 ${W} ${height}`} role="img" aria-label={label}>
      <line className="lchart__base" x1="0" x2={W} y1={height - box.bottom + 1} y2={height - box.bottom + 1} />
      {targetY != null && <line className="lchart__target" x1="0" x2={W} y1={targetY} y2={targetY} />}
      {series.map((s) => {
        const points = linePoints(s.values, box)
        return (
          <g key={s.key} className={`lchart__series lchart__series--${s.key}`}>
            <path className="lchart__line" d={pathOf(points)} />
            {points.map((p, i) =>
              p.y == null ? null : (
                <circle key={i} className="lchart__dot" cx={p.x} cy={p.y} r="3.5">
                  <title>{`${labels[i] ?? ''} ${s.name}: ${format(p.value)}`}</title>
                </circle>
              ),
            )}
          </g>
        )
      })}
      {showLast && lastPoint && (
        <text className="lchart__value" x={lastPoint.x - 6} y={lastPoint.y - 8} textAnchor="end">
          {format(lastPoint.value)}
        </text>
      )}
      {firstPoints.map((p, i) =>
        (firstPoints.length - 1 - i) % every === 0 && labels[i] ? (
          <text key={i} className="lchart__label" x={p.x} y={height - 6} textAnchor="middle">
            {labels[i]}
          </text>
        ) : null,
      )}
    </svg>
  )
}

// One horizontal bar split into the stages of the cards.
export function StageBar({ stages, label }) {
  const segments = stageSegments(stages)
  let x = 0
  return (
    <svg className="stagebar" viewBox="0 0 336 18" role="img" aria-label={label} preserveAspectRatio="none">
      {segments.map((s) => {
        const w = s.share * 336
        const rect = w > 0 ? <rect key={s.key} className={`stagebar__seg stagebar__seg--${s.key}`} x={x} y="0" width={w} height="18" /> : null
        x += w
        return rect
      })}
    </svg>
  )
}

// A rate as a thin meter with the learner's own mark (no comparison with anyone).
export function RateBar({ ratio, warn = false }) {
  const w = Math.max(0, Math.min(1, ratio ?? 0)) * 100
  return (
    <span className="ratebar" aria-hidden="true">
      <span className={warn ? 'ratebar__fill ratebar__fill--warn' : 'ratebar__fill'} style={{ width: `${w}%` }} />
    </span>
  )
}

// Stacked bars, one per day: `days` from timeDay ({minutes, segments: [{key, minutes}]}), a 2px paper gap between
// segments, the biggest day's total above it.
export function StackedBarChart({ days, label, title, height = 150, every = 7 }) {
  const top = 16
  const bottom = 20
  const plot = height - top - bottom
  const base = top + plot
  const max = days.reduce((m, d) => Math.max(m, d.segments.reduce((s, x) => s + x.minutes, 0)), 0)
  const slot = days.length ? W / days.length : W
  const barW = Math.max(3, Math.min(18, slot * 0.7))
  const peak = days.reduce((best, d, i) => (d.minutes > (days[best]?.minutes ?? 0) ? i : best), -1)
  return (
    <svg className="bchart" viewBox={`0 0 ${W} ${height}`} role="img" aria-label={label}>
      <line className="bchart__base" x1="0" x2={W} y1={base + 1} y2={base + 1} />
      {days.map((d, i) => {
        const x = i * slot + (slot - barW) / 2
        let y = base
        const total = d.segments.reduce((s, seg) => s + seg.minutes, 0)
        return (
          <g key={d.day}>
            <title>{title(d)}</title>
            {/* A hit area as tall as the plot, so a hover or a tap finds the day even when its bar is small. */}
            <rect className="bchart__hit" x={i * slot} y={top} width={slot} height={plot} />
            {max > 0 &&
              d.segments.map((seg) => {
                if (seg.minutes <= 0) return null
                const h = Math.max(2, (seg.minutes / max) * plot)
                y -= h
                const rect = <rect key={seg.key} className={`bchart__seg bchart__seg--${seg.key}`} x={x} y={y} width={barW} height={Math.max(1, h - 2)} rx="2" />
                return rect
              })}
            {i === peak && total > 0 && (
              <text className="bchart__value" x={x + barW / 2} y={base - (total / max) * plot - 4} textAnchor="middle">
                {d.minutes}
              </text>
            )}
            {(days.length - 1 - i) % every === 0 && d.label && (
              <text className="bchart__label" x={x + barW / 2} y={height - 5} textAnchor="middle">
                {d.label}
              </text>
            )}
          </g>
        )
      })}
    </svg>
  )
}
