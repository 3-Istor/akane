import { useEffect, useState } from 'react'
import { getAdminFeatures } from '../../api.js'
import { has, useT } from '../../i18n/index.js'

const DAYS = 30

function featureName(t, id) {
  const key = `lab.${id}.name`
  return has(key) ? t(key) : id
}

// Which features each learner really uses (GET /api/admin/features): the used ones by days, then the asleep and the
// never tried, by name. A feature nobody uses is something to show again, never to remove by itself.
export default function AdminFeatures() {
  const t = useT()
  const [data, setData] = useState(null)
  const [failed, setFailed] = useState(false)
  useEffect(() => {
    let ignore = false
    getAdminFeatures(DAYS)
      .then((d) => !ignore && setData(d))
      .catch(() => !ignore && setFailed(true))
    return () => {
      ignore = true
    }
  }, [])
  if (failed) return <p className="muted">{t('admin.failed')}</p>
  if (!data) return null
  const today = new Date().toISOString().slice(0, 10)
  const asleep = (f) => f.ever && f.days === 0 && f.last && (Date.parse(today) - Date.parse(f.last)) / 864e5 >= 14
  return (
    <section className="card admin-block" aria-labelledby="admin-features-title">
      <h2 id="admin-features-title" className="admin__title">
        {t('mesures.features.title')}
      </h2>
      <p className="muted">{t('mesures.features.intro', { days: data.window })}</p>
      <ul className="admin-features">
        {data.users.map((u) => {
          const used = u.features.filter((f) => f.days > 0)
          const never = u.features.filter((f) => !f.ever)
          const sleeping = u.features.filter(asleep)
          return (
            <li key={u.id} className="admin-user">
              <p className="admin-user__name">{u.name || `#${u.id}`}</p>
              <ol className="admin-features__used">
                {used.map((f) => (
                  <li key={f.id}>
                    <span>{featureName(t, f.id)}</span>
                    <span className="admin-features__bar" aria-hidden="true">
                      <span style={{ width: `${Math.round((f.days / data.window) * 100)}%` }} />
                    </span>
                    <span className="admin-user__count">{t('mesures.features.days', { n: f.days })}</span>
                  </li>
                ))}
              </ol>
              {sleeping.length > 0 && (
                <p className="admin-features__rest">
                  <strong>{t('mesures.features.dormant', { n: sleeping.length })}</strong> {sleeping.map((f) => featureName(t, f.id)).join(', ')}
                </p>
              )}
              {never.length > 0 && (
                <p className="admin-features__rest">
                  <strong>{t('mesures.features.never', { n: never.length })}</strong> {never.map((f) => featureName(t, f.id)).join(', ')}
                </p>
              )}
            </li>
          )
        })}
      </ul>
    </section>
  )
}
