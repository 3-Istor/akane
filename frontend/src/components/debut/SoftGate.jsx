import { useT } from '../../i18n/index.js'
import { useKanaKnown } from '../../lib/kanaApi.js'
import './texts.js'
import './Debut.css'

// The soft gate of the advanced parts (débutants): for a learner on le chemin des kana who does not read every
// hiragana yet, one quiet line on top, "S'ouvre quand tu lis les hiragana", and the way to the kana. Never a wall:
// the screen under it works as always. Nothing for anyone else.
export default function SoftGate() {
  const t = useT()
  const known = useKanaKnown()
  if (!known?.path || known.hiragana_done) return null
  return (
    <p className="soft-gate" role="note">
      <span className="soft-gate__seal" lang="ja" aria-hidden="true">
        あ
      </span>
      <span>
        {t('debut.gate')} <a href="#/kana">{t('debut.gateLink')}</a>
      </span>
    </p>
  )
}
