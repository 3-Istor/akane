import { useEffect, useState } from 'react'
import { getAdminPerf } from '../../api.js'
import { useT } from '../../i18n/index.js'

const DAYS = 7

// How fast Akane is on the learners' own devices (GET /api/admin/perf, lib/rum.js): p50, p75 and p95 per measure
// and, for the API, per path, slowest first.
export default function AdminPerf() {
  const t = useT()
  const [data, setData] = useState(null)
  const [failed, setFailed] = useState(false)
  useEffect(() => {
    let ignore = false
    getAdminPerf(DAYS)
      .then((d) => !ignore && setData(d))
      .catch(() => !ignore && setFailed(true))
    return () => {
      ignore = true
    }
  }, [])
  if (failed) return <p className="muted">{t('admin.failed')}</p>
  if (!data) return null
  return (
    <section className="card admin-block" aria-labelledby="admin-perf-title">
      <h2 id="admin-perf-title" className="admin__title">
        {t('mesures.perf.title')}
      </h2>
      <p className="muted">{t('mesures.perf.intro', { days: data.window })}</p>
      {data.metrics.length === 0 ? (
        <p className="muted">{t('mesures.perf.none')}</p>
      ) : (
        <div className="admin-perf__scroll">
          <table className="admin-perf">
            <thead>
              <tr>
                <th scope="col">{t('mesures.perf.metric')}</th>
                <th scope="col">{t('mesures.perf.n')}</th>
                <th scope="col">p50</th>
                <th scope="col">p75</th>
                <th scope="col">p95</th>
              </tr>
            </thead>
            <tbody>
              {data.metrics.map((m) => (
                <tr key={`${m.metric} ${m.path ?? ''}`}>
                  <th scope="row">{t(`mesures.m.${m.metric}`, { path: m.path ?? '' })}</th>
                  <td>{m.n}</td>
                  <td>{m.p50}</td>
                  <td>{m.p75}</td>
                  <td>{m.p95}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}
