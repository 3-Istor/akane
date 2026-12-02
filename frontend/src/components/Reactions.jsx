import { useState } from 'react'
import { react } from '../api.js'
import { useT } from '../i18n/index.js'
import { track } from '../lib/track.js'
import { reactionRow } from '../lib/village.js'

// The reactions under an activity: the ones received, and on someone else's activity a "+" that opens the
// six to choose from. Each one toggles (aria-pressed). On one's own activity they are only read.
export default function Reactions({ activity, own, onError }) {
  const t = useT()
  const [list, setList] = useState(activity.reactions ?? [])
  const [busy, setBusy] = useState(false)
  const [open, setOpen] = useState(false)
  const row = reactionRow(list)
  const shown = open && !own ? row : row.filter((r) => r.count > 0)
  if (own && shown.length === 0) return null

  const toggle = async (id) => {
    if (busy) return
    setBusy(true)
    try {
      const out = await react(activity.id, id)
      setList(out.reactions)
      setOpen(false)
      track('village_react', { props: { reaction: id } })
    } catch {
      onError?.()
    } finally {
      setBusy(false)
    }
  }

  return (
    <ul className={`reactions${own ? ' reactions--own' : ''}`} aria-label={t('village.reactions')}>
      {shown.map((r) => {
        const label = t('village.reactButton', { label: t(`reaction.${r.id}`), n: r.count })
        const face = r.kana ? (
          <span lang="ja" className="reaction__word" aria-hidden="true">
            {r.kana}
          </span>
        ) : (
          <span className="reaction__emoji" aria-hidden="true">
            {r.emoji}
          </span>
        )
        return (
          <li key={r.id}>
            {own ? (
              <span className="reaction reaction--still" role="img" aria-label={label}>
                {face}
                <span className="reaction__count" aria-hidden="true">{r.count}</span>
              </span>
            ) : (
              <button
                type="button"
                className={`reaction${r.mine ? ' reaction--mine' : ''}`}
                aria-pressed={r.mine}
                aria-label={label}
                onClick={() => toggle(r.id)}
              >
                {face}
                {r.count > 0 && <span className="reaction__count" aria-hidden="true">{r.count}</span>}
              </button>
            )}
          </li>
        )
      })}
      {!own && (
        <li>
          <button
            type="button"
            className="reaction reaction--add"
            aria-expanded={open}
            aria-label={t(open ? 'village.reactClose' : 'village.react')}
            onClick={() => setOpen((v) => !v)}
          >
            <span aria-hidden="true">{open ? '×' : '+'}</span>
          </button>
        </li>
      )}
    </ul>
  )
}
