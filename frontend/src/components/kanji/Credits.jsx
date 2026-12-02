import { useT } from '../../i18n/index.js'

// Visible under every kanji page, the list and the Labo demo (CC BY-SA asks for attribution).
export default function Credits() {
  const t = useT()
  return (
    <p className="kanji-credits">
      {t('kanji.credits.strokes')}{' '}
      <a href="https://kanjivg.tagaini.net" target="_blank" rel="noopener noreferrer">
        KanjiVG
      </a>{' '}
      (Ulrich Apel, CC BY-SA 3.0). {t('kanji.credits.readings')}{' '}
      <a href="https://www.edrdg.org/edrdg/licence.html" target="_blank" rel="noopener noreferrer">
        KANJIDIC2, EDRDG
      </a>{' '}
      (CC BY-SA 4.0{t('kanji.credits.edited')}).
    </p>
  )
}
