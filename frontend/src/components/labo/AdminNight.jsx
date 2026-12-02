import { useEffect, useState } from 'react'
import { getAdminNight, setAdminNight } from '../../api.js'
import { useLanguage, useT } from '../../i18n/index.js'
import { shortDay, tokens } from '../../lib/nightplan.js'

// One learner: the "Séance préparée la nuit" switch, whether the learner opted out, and what the stored runs say.
function NightRow({ user, busy, failed, onChange }) {
  const t = useT()
  const { language } = useLanguage()
  const labelId = `night-switch-${user.id}`
  const avg = tokens(user.avg_tokens, language)
  return (
    <li className="admin-user admin-night__user">
      <p className="admin-user__name">{user.name || `#${user.id}`}</p>
      <div className="lab-switch">
        <span id={labelId} className="lab-switch__label">
          {t('admin.night.switch')}
        </span>
        <button
          type="button"
          role="switch"
          aria-checked={user.ai_plan}
          aria-labelledby={labelId}
          className={`lab-switch__toggle${user.ai_plan ? ' lab-switch__toggle--on' : ''}`}
          disabled={busy}
          onClick={() => onChange(!user.ai_plan)}
        >
          <span className="lab-switch__knob" aria-hidden="true" />
          <span className="lab-switch__state" aria-hidden="true">
            {t(user.ai_plan ? 'lab.switchOn' : 'lab.switchOff')}
          </span>
        </button>
        {failed && (
          <p className="lab-switch__failed" role="status">
            {t('lab.switchFailed')}
          </p>
        )}
      </div>
      {user.ai_plan && user.opted_out && <p className="admin-user__warn">{t('admin.night.optedOut')}</p>}
      <p className="admin-night__runs">
        {user.plans > 0
          ? t('admin.night.runs', { n: user.plans, followed: user.followed })
          : t('admin.night.noRuns')}
        {avg && (
          <>
            {' · '}
            <strong>{t('admin.night.tokens', { n: avg })}</strong>
          </>
        )}
      </p>
      {user.last_rationale && (
        <p className="admin-night__why">
          <span className="admin__kicker">{t('admin.night.lastWhy', { day: shortDay(user.last_day, language) ?? user.last_day })}</span>
          <span>{user.last_rationale}</span>
        </p>
      )}
    </li>
  )
}

// La boucle de nuit, admin side: who gets a session prepared at night, and the estimated tokens per night.
// Shown with the usage dashboard; the server checks again (403 hides it).
export default function AdminNight() {
  const t = useT()
  const { language } = useLanguage()
  const [data, setData] = useState(null)
  const [state, setState] = useState('loading') // loading | ready | failed | hidden
  const [rows, setRows] = useState({}) // id -> {busy, failed}

  useEffect(() => {
    let ignore = false
    getAdminNight()
      .then((result) => {
        if (ignore) return
        setData(result)
        setState('ready')
      })
      .catch((error) => !ignore && setState(error?.status === 403 ? 'hidden' : 'failed'))
    return () => {
      ignore = true
    }
  }, [])

  const onChange = async (id, on) => {
    setRows((r) => ({ ...r, [id]: { busy: true, failed: false } }))
    try {
      const row = await setAdminNight(id, on)
      const fresh = await getAdminNight().catch(() => null)
      setData((d) => fresh ?? { ...d, users: d.users.map((u) => (u.id === id ? row : u)) })
      setRows((r) => ({ ...r, [id]: { busy: false, failed: false } }))
    } catch {
      setRows((r) => ({ ...r, [id]: { busy: false, failed: true } }))
    }
  }

  if (state === 'hidden') return null
  const total = tokens(data?.total_tokens_per_night ?? 0, language)
  return (
    <section className="card admin admin-night" aria-labelledby="admin-night-title">
      <h2 id="admin-night-title" className="admin__title">
        <span lang="ja" className="admin__title-jp" aria-hidden="true">
          夜
        </span>
        {t('admin.night.title')}
      </h2>
      <p className="admin__intro">{t('admin.night.intro')}</p>
      {state === 'loading' && <p className="admin__note">{t('admin.loading')}</p>}
      {state === 'failed' && <p className="admin__note">{t('admin.failed')}</p>}
      {state === 'ready' && (
        <>
          <p className="admin-night__total">{t('admin.night.total', { n: total })}</p>
          <ul className="admin__users">
            {data.users.map((u) => (
              <NightRow key={u.id} user={u} {...rows[u.id]} onChange={(on) => onChange(u.id, on)} />
            ))}
          </ul>
        </>
      )}
    </section>
  )
}
