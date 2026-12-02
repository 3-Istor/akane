import { useT } from '../../i18n/index.js'
import { wordUrl } from '../../lib/audio.js'
import SpeakerButton from '../SpeakerButton.jsx'

const WORDS = [
  { slug: 'kitsune', jp: 'きつね', reading: 'きつね' },
  { slug: 'sakura', jp: '桜', reading: 'さくら' },
  { slug: 'matsuri', jp: '祭り', reading: 'まつり' },
]

// Three words of the app, with the same audio files and player as the cards.
export default function AudioDemo({ onTry }) {
  const t = useT()
  return (
    <div className="demo demo--audio">
      <p className="demo__tip">{t('demo.audio.intro')}</p>
      {/* The capture sees the first tap on any speaker; the buttons play as everywhere else. */}
      <ul className="demo-audio__list" onClickCapture={() => onTry?.()}>
        {WORDS.map((w) => (
          <li key={w.slug} className="demo-audio__word">
            <span className="demo-audio__jp" lang="ja">
              {w.jp}
            </span>
            <span className="demo-audio__text">
              {w.reading !== w.jp && (
                <span className="demo-audio__reading" lang="ja">
                  {w.reading}
                </span>
              )}
              <span className="demo-audio__meaning">{t(`demo.audio.${w.slug}`)}</span>
            </span>
            <SpeakerButton url={wordUrl(w.slug)} label={t('demo.audio.listen', { word: w.jp })} />
          </li>
        ))}
      </ul>
      {/* Required by the voice's terms (VOICEVOX) */}
      <p className="demo__credit">
        {t('common.voice')} VOICEVOX:<span lang="ja">四国めたん</span>
      </p>
    </div>
  )
}
