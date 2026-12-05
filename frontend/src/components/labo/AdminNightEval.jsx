import { useEffect, useState } from 'react'
import { adminNightTracesUrl, getAdminNightEval } from '../../api.js'
import { useLanguage, useT } from '../../i18n/index.js'
import { daysAgo, followedKey, isSmall, share, shortDay, trend } from '../../lib/nightplan.js'

// A rate with its counts, "pas de données" when there is nothing, and a note when the sample is small.
function Rate({ ok, n }) {
  const t = useT()
  const { language } = useLanguage()
  const text = share(ok, n, language)
  if (!text) return <span className="admin-eval__none">{t('admin.eval.none')}</span>
  return (
    <>
      {text}
      {isSmall(n) && <span className="admin-eval__small"> {t('admin.eval.small')}</span>}
    </>
  )
}

// La boucle de nuit, evaluation: the outcome of past plans by version of the agent's instructions, then one row per
// plan, and the link to the traces export. Admins only; the server checks again (403 hides it).
export default function AdminNightEval() {
  const t = useT()
  const { language } = useLanguage()
  const [data, setData] = useState(null)
  const [state, setState] = useState('loading') // loading | ready | failed | hidden

  useEffect(() => {
    let ignore = false
    getAdminNightEval()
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
  return (
    <section className="card admin admin-eval" aria-labelledby="admin-eval-title">
      <h2 id="admin-eval-title" className="admin__title">
        <span lang="ja" className="admin__title-jp" aria-hidden="true">
          験
        </span>
        {t('admin.eval.title')}
      </h2>
      <p className="admin__intro">{t('admin.eval.intro', { days: data?.outcome_days ?? 4 })}</p>
      {state === 'loading' && <p className="admin__note">{t('admin.loading')}</p>}
      {state === 'failed' && <p className="admin__note">{t('admin.failed')}</p>}
      {state === 'ready' && data.versions.length === 0 && <p className="admin__note">{t('admin.eval.empty')}</p>}
      {state === 'ready' && data.versions.length > 0 && (
        <>
          <p className="admin-eval__caveat">{t('admin.eval.caveat')}</p>
          <div className="admin-eval__scroll">
            <table className="admin-eval__table">
              <caption className="admin__subtitle">{t('admin.eval.byVersion')}</caption>
              <thead>
                <tr>
                  <th scope="col">{t('admin.eval.version')}</th>
                  <th scope="col">{t('admin.eval.plans')}</th>
                  <th scope="col">{t('admin.eval.followed')}</th>
                  <th scope="col">{t('admin.eval.focus')}</th>
                  <th scope="col">{t('admin.eval.others')}</th>
                  <th scope="col">{t('admin.eval.wrong')}</th>
                  <th scope="col">{t('admin.eval.story')}</th>
                  <th scope="col">{t('admin.eval.disagree')}</th>
                </tr>
              </thead>
              <tbody>
                {data.versions.map((v) => (
                  <tr key={v.prompt_version}>
                    <th scope="row">{v.prompt_version === '?' ? t('admin.eval.unknown') : v.prompt_version}</th>
                    <td>{t('admin.eval.planCount', { complete: v.complete, n: v.plans })}</td>
                    <td>
                      <Rate ok={v.followed} n={v.complete} />
                    </td>
                    <td>
                      <Rate ok={v.focus_ok} n={v.focus_n} />
                    </td>
                    <td>
                      <Rate ok={v.others_ok} n={v.others_n} />
                    </td>
                    <td>{trend(v.wrong_before, v.wrong_after)}</td>
                    <td>
                      <Rate ok={v.story_read} n={v.story_planned} />
                    </td>
                    <td>{v.findings ? `${v.disagree ?? 0}/${v.findings}` : t('admin.eval.none')}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <details className="admin-eval__plans">
            <summary>{t('admin.eval.perPlan', { n: data.plans.length })}</summary>
            <div className="admin-eval__scroll">
              <table className="admin-eval__table">
                <thead>
                  <tr>
                    <th scope="col">{t('admin.eval.day')}</th>
                    <th scope="col">{t('admin.eval.learner')}</th>
                    <th scope="col">{t('admin.eval.version')}</th>
                    <th scope="col">{t('admin.eval.followed')}</th>
                    <th scope="col">{t('admin.eval.focus')}</th>
                    <th scope="col">{t('admin.eval.others')}</th>
                    <th scope="col">{t('admin.eval.wrong')}</th>
                    <th scope="col">{t('admin.eval.story')}</th>
                  </tr>
                </thead>
                <tbody>
                  {data.plans.map((p) => (
                    <tr key={p.plan_id} className={p.complete ? undefined : 'admin-eval__open'}>
                      <th scope="row">{shortDay(p.day, language) ?? p.day}</th>
                      <td>{p.name}</td>
                      <td>{p.prompt_version === '?' ? t('admin.eval.unknown') : p.prompt_version}</td>
                      <td>{t(followedKey(p))}</td>
                      <td>{share(p.focus.ok, p.focus.n, language) ?? t('admin.eval.none')}</td>
                      <td>{share(p.others.ok, p.others.n, language) ?? t('admin.eval.none')}</td>
                      <td>{trend(p.wrong_before, p.wrong_after)}</td>
                      <td>{p.story ? t(p.story.read ? 'admin.eval.yes' : 'admin.eval.no') : t('admin.eval.none')}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </details>
        </>
      )}
      {state !== 'loading' && (
        <p className="admin-eval__export">
          <a href={adminNightTracesUrl(daysAgo(28))} target="_blank" rel="noopener noreferrer" className="link-action">
            {t('admin.eval.export')}
          </a>
          <span className="admin__note"> {t('admin.eval.exportNote')}</span>
        </p>
      )}
    </section>
  )
}
