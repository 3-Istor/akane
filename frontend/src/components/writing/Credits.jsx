import { useT } from '../../i18n/index.js'

// Visible on every writing screen and in the Labo: KanjiCanvas's MIT licence asks for its copyright notice with
// a link back to its repository.
export default function WritingCredits() {
  const t = useT()
  return (
    <p className="writing-credits">
      {t('writing.credits')}{' '}
      <a href="http://github.com/asdfjkl/kanjicanvas" target="_blank" rel="noopener noreferrer">
        KanjiCanvas
      </a>{' '}
      (© 2019-2024 Dominik Klein, © 2020 Seth Clydesdale, {t('writing.creditsLicence')}).
    </p>
  )
}
