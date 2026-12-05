import { useEffect, useState } from 'react'
import { getAdminUsage } from '../../api.js'
import { has, useLanguage, useT } from '../../i18n/index.js'
import { percent, tooFewDays, topEvents, voteRows } from '../../lib/labo.js'

const DAYS = 30

// "lab_try:golden" -> "lab_try · L'erreur dorée" when the feature is a Labo card.
function eventLabel(t, { name, feature }) {
  if (!feature) return name
  const key = `lab.${feature}.name`
  return `${name} · ${has(key) ? t(key) : feature}`
}

function featureName(t, id) {
  const key = `lab.${id}.name`
  return has(key) ? t(key) : id
}

function UserCard({ user }) {
  const t = useT()
  const { language } = useLanguage()
  const top = topEvents(user.events, 3)
  const retention = percent(user.retention, language)
  return (
    <li className="admin-user">
      <p className="admin-user__name">{user.name || `#${user.id}`}</p>
      <dl className="admin-user__stats">
        <div>
          <dt>{t('admin.activeDays')}</dt>
          <dd>{user.active_days ?? 0}</dd>
        </div>
        <div>
          <dt>{t('admin.reviews')}</dt>
          <dd>{user.reviews ?? 0}</dd>
        </div>
        <div>
          <dt>{t('admin.retention')}</dt>
          <dd>{retention ?? <span className="admin-user__none">{t('admin.noRetention')}</span>}</dd>
        </div>
        <div>
          <dt>{t('admin.retained')}</dt>
          <dd>{user.retained_words ?? 0}</dd>
        </div>
        <div>
          <dt>{t('admin.retainedReadings')}</dt>
          <dd>{user.retained_readings ?? 0}</dd>
        </div>
      </dl>
      <div className="admin-user__events">
        <p className="admin__kicker">{t('admin.topEvents')}</p>
        {top.length > 0 ? (
          <ol className="admin-user__top">
            {top.map((e) => (
              <li key={e.key}>
                <span className="admin-user__event">{eventLabel(t, e)}</span>
                <span className="admin-user__count">{e.count}</span>
              </li>
            ))}
          </ol>
        ) : (
          <p className="admin-user__none">{t('admin.noEvents')}</p>
        )}
      </div>
      {tooFewDays(user) && <p className="admin-user__warn">{t('admin.tooFew')}</p>}
    </li>
  )
}

// The admin dashboard of the Labo. Shown only when /api/me says is_admin; the server checks again
// (403). A refusal hides the section; any other failure says so quietly.
export default function AdminUsage() {
  const t = useT()
  const [data, setData] = useState(null)
  const [state, setState] = useState('loading') // loading | ready | failed | hidden

  useEffect(() => {
    let ignore = false
    getAdminUsage(DAYS)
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

  if (state === 'hidden') return null
  const users = data?.users ?? []
  const votes = voteRows(data?.votes)

  return (
    <section className="card admin" aria-labelledby="admin-title">
      <h2 id="admin-title" className="admin__title">
        <span lang="ja" className="admin__title-jp" aria-hidden="true">
          帳
        </span>
        {t('admin.title')}
      </h2>
      <p className="admin__intro">{t('admin.intro', { days: data?.days ?? DAYS })}</p>
      {state === 'loading' && <p className="admin__note">{t('admin.loading')}</p>}
      {state === 'failed' && <p className="admin__note">{t('admin.failed')}</p>}
      {state === 'ready' && (
        <>
          <h3 className="admin__subtitle">{t('admin.users')}</h3>
          {users.length > 0 ? (
            <ul className="admin__users">
              {users.map((u) => (
                <UserCard key={u.id} user={u} />
              ))}
            </ul>
          ) : (
            <p className="admin__note">{t('admin.noUsers')}</p>
          )}
          <h3 className="admin__subtitle">{t('admin.votes')}</h3>
          {votes.length > 0 ? (
            <ul className="admin__votes">
              {votes.map((v) => (
                <li key={v.feature} className="admin-vote">
                  <span className="admin-vote__name">{featureName(t, v.feature)}</span>
                  <span className="admin-vote__bar" aria-hidden="true">
                    <span className="admin-vote__like" style={{ flexGrow: v.like }} />
                    <span className="admin-vote__bof" style={{ flexGrow: v.bof }} />
                  </span>
                  <span className="admin-vote__counts">
                    {t('admin.likes', { n: v.like })} · {t('admin.bofs', { n: v.bof })}
                  </span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="admin__note">{t('admin.noVotes')}</p>
          )}
        </>
      )}
    </section>
  )
}
