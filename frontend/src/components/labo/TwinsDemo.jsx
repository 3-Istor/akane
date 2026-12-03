import { useState } from 'react'
import { useT } from '../../i18n/index.js'
import { demoRound, localResult } from '../../lib/twins.js'
import Button from '../Button.jsx'
import TwinsRound from '../twins/TwinsRound.jsx'

// Les jumeaux on the three meals (朝ご飯, 昼ご飯, 晩ご飯): judged here, nothing is sent, no card changes.
export default function TwinsDemo({ onTry }) {
  const t = useT()
  const [round, setRound] = useState(0)
  const [done, setDone] = useState(false)
  const submit = async (answers) => {
    onTry?.()
    return localResult(answers)
  }
  const again = () => {
    setDone(false)
    setRound((n) => n + 1)
  }
  return (
    <div className="demo demo--twins">
      {done ? (
        <Button variant="paper" size="sm" className="demo__again" onClick={again}>
          {t('demo.again')}
        </Button>
      ) : (
        <TwinsRound key={round} round={demoRound(t)} submit={submit} doneLabel={t('demo.again')} onDone={again} />
      )}
    </div>
  )
}
