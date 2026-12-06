import { useState } from 'react'
import Button from '../Button.jsx'
import { useT } from '../../i18n/index.js'
import { answerLevelOffer } from '../../lib/kanaApi.js'
import { go } from '../../router.js'
import './texts.js'
import './Debut.css'

// The gentle offer to an existing account with little history (GET /api/me `level_offer`): tell one's real level and
// redo the placement, every card kept. Its own chunk (Home draws it lazily). `onAnswered` drops it from Home.
export default function LevelOffer({ onAnswered }) {
  const t = useT()
  const [busy, setBusy] = useState(false)
  const act = async (action) => {
    setBusy(true)
    try {
      await answerLevelOffer(action)
    } catch {
      // at worst it comes back on the next visit
    }
    onAnswered?.()
    if (action === 'accept') go('/placement')
  }
  return (
    <section className="card level-offer" aria-labelledby="level-offer-title">
      <h2 id="level-offer-title" className="level-offer__title">
        {t('debut.offerTitle')}
      </h2>
      <p>{t('debut.offerText')}</p>
      <div className="level-offer__actions">
        <Button variant="paper" size="sm" onClick={() => act('accept')} disabled={busy}>
          {t('debut.offerYes')}
        </Button>
        <button type="button" className="link-action" onClick={() => act('dismiss')} disabled={busy}>
          {t('debut.offerNo')}
        </button>
      </div>
    </section>
  )
}
