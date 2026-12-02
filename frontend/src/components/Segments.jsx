// Long sessions (up to 200 cards) must not overflow a 375px screen: thinner gaps, then none.
function segmentGap(count) {
  if (count > 60) return 0
  if (count > 24) return 2
  return 4
}

import { t } from '../i18n/index.js'

// Segmented progress bar: `done` segments in paper, the `current` one in vermilion.
export default function Segments({ total, done = 0, current, label }) {
  const count = Math.max(0, total | 0)
  const active = current ?? (done < count ? done : -1)
  return (
    <div
      className="segments"
      role="progressbar"
      aria-label={label ?? t('common.progress')}
      aria-valuemin={0}
      aria-valuemax={count}
      aria-valuenow={Math.min(done, count)}
      style={{ gridTemplateColumns: `repeat(${count || 1}, minmax(0, 1fr))`, gap: segmentGap(count) }}
    >
      {Array.from({ length: count }, (_, i) => {
        let state = ''
        if (i === active) state = ' segments__item--current'
        else if (i < done) state = ' segments__item--done'
        return <div key={i} className={`segments__item${state}`} />
      })}
    </div>
  )
}
