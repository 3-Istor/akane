import { DAY_INITIALS, DAY_NAMES, weekdayIndex } from '../lib/week.js'

// Seven dots, Monday to Sunday, filled on days with a finished session. For use on paper.
export default function WeekDots({ days = [], done = 0, goal = 5 }) {
  const today = weekdayIndex()
  const reached = done >= goal
  return (
    <div className="week">
      <ol className="week__days">
        {DAY_INITIALS.map((initial, i) => {
          const isDone = Boolean(days[i])
          const classes = ['week__day', isDone && 'week__day--done', i === today && 'week__day--today']
            .filter(Boolean)
            .join(' ')
          return (
            <li key={i} className={classes}>
              <span className="week__dot" aria-hidden="true" />
              <span className="week__initial" aria-hidden="true">
                {initial}
              </span>
              <span className="visually-hidden">
                {DAY_NAMES[i]} : {isDone ? 'séance faite' : 'pas de séance'}
              </span>
            </li>
          )
        })}
      </ol>
      <p className="week__count">
        <strong>
          {done} / {goal}
        </strong>{' '}
        {reached ? 'cette semaine, objectif atteint' : 'séances cette semaine'}
      </p>
    </div>
  )
}
