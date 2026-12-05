// One quiet line at the end of the day's flow (the session's end, a story's end):
// "Aujourd'hui : 24 min, dont séance 11, histoire 9". Active time only (lib/timeMeter.js); nothing under a minute,
// never a score. The details are in Mon bilan.
import { useEffect, useState } from 'react'
import { getTimeToday } from '../api.js'
import { useT } from '../i18n/index.js'
import { flushTime, mergeSeconds, pendingToday, todayParts } from '../lib/timeMeter.js'
import './TodayTime.css'

export function todayLine(t, parts) {
  if (!parts) return ''
  const names = parts.parts.map((p) => t('time.part', { activity: t(`time.activity.${p.activity}`), min: p.minutes }))
  if (parts.alone) return t('time.todayAlone', { min: parts.minutes, activity: t(`time.activity.${parts.parts[0].activity}`) })
  if (!names.length) return t('time.today', { min: parts.minutes })
  return t('time.todayParts', { min: parts.minutes, parts: names.join(', ') })
}

export default function TodayTime({ className = '', load = getTimeToday }) {
  const t = useT()
  const [parts, setParts] = useState(null)
  useEffect(() => {
    let ignore = false
    flushTime()
      .then(() => load())
      .then((today) => {
        if (!ignore) setParts(todayParts(mergeSeconds(today?.activities, pendingToday())))
      })
      .catch(() => {})
    return () => {
      ignore = true
    }
  }, [load])
  if (!parts) return null
  return <p className={`today-time ${className}`.trim()}>{todayLine(t, parts)}</p>
}
