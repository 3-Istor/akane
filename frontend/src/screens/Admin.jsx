import { useEffect, useState } from 'react'
import { getMe } from '../api.js'
import { ScreenHead } from '../components/Screen.jsx'
import AdminNight from '../components/labo/AdminNight.jsx'
import AdminNightEval from '../components/labo/AdminNightEval.jsx'
import AdminUsage from '../components/labo/AdminUsage.jsx'
import { useT } from '../i18n/index.js'
import './Labo.css'

// Moi › Tableau de bord (#/moi/admin): usage, the night plans and what followed them, for the admins only. The
// backend refuses these data to anyone else (ADMIN_USER_IDS); this screen only says so rather than draw empty cards.
export default function Admin() {
  const t = useT()
  const [admin, setAdmin] = useState(null)

  useEffect(() => {
    let ignore = false
    getMe()
      .then((me) => !ignore && setAdmin(me?.is_admin === true))
      .catch(() => !ignore && setAdmin(false))
    return () => {
      ignore = true
    }
  }, [])

  return (
    <main className="labo admin-screen">
      <ScreenHead jp="管理" title={t('admin.title')} back="#/moi" backLabel={t('me.back')} />
      {admin === null && <p className="muted">{t('admin.loading')}</p>}
      {admin === false && <p className="muted">{t('admin.only')}</p>}
      {admin && <AdminUsage />}
      {admin && <AdminNight />}
      {admin && <AdminNightEval />}
    </main>
  )
}
