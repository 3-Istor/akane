import { useState } from 'react'
import { useT } from '../../i18n/index.js'
import { judge } from '../../lib/scenes.js'
import { Feedback, Tiles } from '../../screens/Scene.jsx'
import Button from '../Button.jsx'
import '../../screens/Scenes.css'
import { sfxVerdict } from '../../lib/sfx.js'

// One task of the scene "Demander l'addition", judged here: nothing is sent, nothing is kept.
const OKAIKEI = { t: 'お会計', r: 'おかいけい' }
const ONEGAI = { t: 'お願いします', r: 'おねがいします' }
const TASK = {
  id: 'demo-addition',
  answers: [
    [OKAIKEI, { t: 'を' }, ONEGAI, { t: '。' }],
    [OKAIKEI, { t: '、' }, ONEGAI, { t: '。' }],
    [{ t: 'すみません' }, { t: '、' }, OKAIKEI, ONEGAI, { t: '。' }],
  ],
  distractors: [{ t: 'お金', r: 'おかね' }, { t: 'が' }],
  note: null,
}

export default function SpeakingDemo({ onTry }) {
  const t = useT()
  const [round, setRound] = useState(0)
  const [result, setResult] = useState(null)
  const check = (text) => {
    onTry?.()
    const verdict = { ...judge(text, TASK.answers), given: Boolean(text) }
    if (verdict.given) sfxVerdict(verdict.verdict !== 'wrong')
    setResult(verdict)
  }
  const again = () => {
    setResult(null)
    setRound((n) => n + 1)
  }
  return (
    <div className="demo demo--speaking">
      <p className="demo__text">{t('demo.speaking.text')}</p>
      <p className="demo-speaking__prompt">
        <strong>{t('demo.speaking.prompt')}</strong>
      </p>
      <Tiles key={round} task={TASK} onCheck={check} disabled={Boolean(result)} />
      {result && (
        <>
          <Feedback task={TASK} result={result} />
          <Button variant="paper" size="sm" onClick={again}>
            {t('demo.again')}
          </Button>
        </>
      )}
    </div>
  )
}
