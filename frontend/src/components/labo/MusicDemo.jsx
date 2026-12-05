import { useT } from '../../i18n/index.js'
import { MusicPanel } from '../MusicControl.jsx'

// The music sheet itself (it says the music is coming until a track is installed). Nothing here touches the reviews.
export default function MusicDemo({ onTry }) {
  const t = useT()
  return (
    <div className="demo demo--music" onClickCapture={() => onTry?.()}>
      <p className="demo__tip">{t('demo.music.intro')}</p>
      <MusicPanel />
    </div>
  )
}
