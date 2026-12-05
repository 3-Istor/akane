import { ScreenHead } from '../components/Screen.jsx'
import QuartersMap from '../components/quartiers/QuartersMap.jsx'
import { useT } from '../i18n/index.js'

// Les quartiers du sanctuaire in full screen (#/quartiers, under Moi): the same map as at the top of Moi.
export default function Quartiers() {
  const t = useT()
  return (
    <main className="quartiers">
      <ScreenHead jp="町" title={t('map.title')} back="#/moi" backLabel={t('map.back')} />
      <QuartersMap full />
    </main>
  )
}
