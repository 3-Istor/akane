import { useT } from '../../i18n/index.js'
import { hasKanaSound, playKana, useKanaSounds } from '../../lib/kanaApi.js'
import Icon from '../Icon.jsx'

// The kana's sound (VOICEVOX:四国めたん), only when its file is listed in /audio/kana/index.json: never a broken button.
export default function KanaSound({ id, k }) {
  const t = useT()
  const index = useKanaSounds()
  if (!hasKanaSound(index, id)) return null
  return (
    <button type="button" className="kana-sound" aria-label={t('kana.listen', { k })} onClick={() => playKana(id)}>
      <Icon name="speaker" size={22} />
    </button>
  )
}
