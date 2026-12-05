import { useEffect, useState } from 'react'
import { getVigil, postVigil } from '../api.js'
import Art from '../components/Art.jsx'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import Icon from '../components/Icon.jsx'
import WordFlip from '../components/WordFlip.jsx'
import { Lantern } from '../components/WeekDots.jsx'
import { useT } from '../i18n/index.js'
import { errorMessage } from '../lib/errors.js'
import { go } from '../router.js'
import { parisDay, saveNotTonight } from '../lib/vigil.js'
import './Vigil.css'

// La veillée de Kon (Labo flag vigil): the day's new and missed words, flipped through by lantern light,
// no rating. Saved at the end, so that they come first tomorrow morning.
export default function Vigil() {
  const t = useT()
  const [vigil, setVigil] = useState(null)
  const [step, setStep] = useState('loading') // loading | failed | closed | intro | words | done
  const [banner, setBanner] = useState('')
  const [saveFailed, setSaveFailed] = useState(false)

  useEffect(() => {
    let ignore = false
    getVigil()
      .then((data) => {
        if (ignore) return
        setVigil(data)
        setStep(data?.available && data.words?.length ? 'intro' : 'closed')
      })
      .catch((error) => {
        if (ignore) return
        setBanner(errorMessage(error))
        setStep('failed')
      })
    return () => {
      ignore = true
    }
  }, [])

  const finish = async () => {
    setStep('done')
    try {
      await postVigil()
    } catch {
      setSaveFailed(true)
    }
  }

  return (
    <main className="vigil">
      <div className="vigil__glow" aria-hidden="true" />
      <header className="vigil__head">
        <a href="#/" className="vigil__back" aria-label={t('common.backHome')}>
          <Icon name="chevron-left" size={22} />
        </a>
        <div className="vigil__title">
          <span lang="ja" className="vigil__title-jp">
            夜の復習
          </span>
          <h1 className="vigil__title-fr">{t('vigil.title')}</h1>
        </div>
        <span className="vigil__lantern" aria-hidden="true">
          <Lantern lit />
        </span>
      </header>

      <Banner>{banner}</Banner>

      {step === 'loading' && <p className="vigil__calm">{t('vigil.loading')}</p>}

      {step === 'closed' && (
        <div className="vigil__stack">
          <p className="vigil__calm">{t(`vigil.reason.${vigil?.reason ?? 'nothing'}`)}</p>
          {vigil?.reason === 'off' && (
            <a href="#/moi/experiences" className="link-action">
              {t('common.toLabo')}
            </a>
          )}
          <a href="#/" className="link-action">
            {t('common.backHome')}
          </a>
        </div>
      )}

      {step === 'intro' && (
        <div className="vigil__stack">
          <Art name="kon-a" className="vigil__kon" decorative />
          <p className="vigil__intro">{t('vigil.intro')}</p>
          <Button variant="primary" size="lg" block onClick={() => setStep('words')}>
            {t('vigil.begin')}
          </Button>
          <a href="#/" className="link-action" onClick={() => saveNotTonight(parisDay())}>
            {t('vigil.notTonight')}
          </a>
        </div>
      )}

      {step === 'words' && <WordFlip words={vigil.words} doneLabel={t('vigil.finish')} onDone={finish} />}

      {step === 'done' && (
        <div className="vigil__stack">
          <div className="vigil__moon" aria-hidden="true" />
          <Art name="kon-done" className="vigil__kon" decorative />
          <p className="vigil__done-title">
            <span lang="ja">おやすみ</span> · {t('vigil.doneTitle')}
          </p>
          <p className="vigil__calm" role="status">
            {saveFailed ? t('vigil.saveFailed') : t('vigil.doneText')}
          </p>
          <Button variant="paper" block onClick={() => go('/')}>
            {t('common.backHome')}
          </Button>
        </div>
      )}
    </main>
  )
}
