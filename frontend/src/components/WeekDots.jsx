import { useT } from '../i18n/index.js'
import { useEffect } from 'react'
import { dayKey } from '../lib/universe.js'
import { sfx } from '../lib/sfx.js'
import { dayInitials, dayNames, lanternChimeDue, markLanternHeard, weekdayIndex } from '../lib/week.js'

// A chōchin (paper lantern) for a day: lit vermilion when the session was done, plain paper otherwise.
export function Lantern({ lit }) {
  return (
    <svg className="lantern" viewBox="0 0 40 56" aria-hidden="true" focusable="false">
      <path d="M20 1 V6" stroke="#0f1830" strokeWidth="2.5" strokeLinecap="round" />
      {lit && <ellipse className="lantern__glow" cx="20" cy="30" rx="19" ry="22" />}
      <rect x="11" y="6" width="18" height="6" rx="1.5" fill="#1b1b1f" stroke="#0f1830" strokeWidth="2" />
      <path
        className="lantern__paper"
        d="M11 12 C2 18 2 42 11 48 H29 C38 42 38 18 29 12 Z"
        stroke="#0f1830"
        strokeWidth="2.5"
        strokeLinejoin="round"
      />
      <path className="lantern__ribs" d="M6.5 20 H33.5 M5 28 H35 M5 36 H35 M6.5 43 H33.5" strokeWidth="1.4" fill="none" />
      {lit && <path className="lantern__light" d="M14 16 C9 22 9 38 14 44" fill="none" strokeWidth="3" strokeLinecap="round" />}
      <rect x="11" y="48" width="18" height="5" rx="1.5" fill="#1b1b1f" stroke="#0f1830" strokeWidth="2" />
    </svg>
  )
}

// Seven lanterns, Monday to Sunday, lit on days with a finished session. For use on paper.
// `chime` (Home): the day's lantern glows audibly once a day, only if a tap already woke the audio (lib/sfx.js).
export default function WeekDots({ days = [], done = 0, goal = 5, chime = false }) {
  const t = useT()
  const names = dayNames()
  const today = weekdayIndex()
  const lit = Boolean(days[today])
  useEffect(() => {
    if (!chime || !lit) return
    const key = dayKey()
    if (lanternChimeDue(days, today, key) && sfx('lantern', { gesture: false })) markLanternHeard(key)
  }, [chime, lit])
  const reached = done >= goal
  return (
    <div className={`week${reached ? ' week--reached' : ''}`}>
      <ol className="week__days">
        {dayInitials().map((initial, i) => {
          const isDone = Boolean(days[i])
          const classes = ['week__day', isDone && 'week__day--done', i === today && 'week__day--today']
            .filter(Boolean)
            .join(' ')
          return (
            <li key={i} className={classes}>
              <Lantern lit={isDone} />
              <span className="week__initial" aria-hidden="true">
                {initial}
              </span>
              <span className="visually-hidden">
                {t('week.dayStatus', { day: names[i], status: t(isDone ? 'week.done' : 'week.notDone') })}
              </span>
            </li>
          )
        })}
      </ol>
      <p className="week__count">
        <strong>
          {done} / {goal}
        </strong>{' '}
        {t(reached ? 'week.reached' : 'week.sessions')}
        {reached && (
          <span className="week__seal" lang="ja" aria-hidden="true">
            達成
          </span>
        )}
      </p>
    </div>
  )
}
