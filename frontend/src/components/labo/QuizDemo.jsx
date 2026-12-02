import { useState } from 'react'
import { getLanguage, useT } from '../../i18n/index.js'
import { ChoiceQuestion } from '../story/Lire.jsx'

// One guess of the pre-test, on a pretend word: right or wrong, the meaning shows and nothing counts.
const WORD = { jp: '傘', reading: 'かさ', answer: 1 }
const CHOICES = { fr: ['gare', 'parapluie', 'pluie'], en: ['station', 'umbrella', 'rain'] }

export default function QuizDemo({ onTry }) {
  const t = useT()
  const [round, setRound] = useState(0)
  const choices = CHOICES[getLanguage()] ?? CHOICES.fr

  return (
    <div className="demo demo--quiz">
      <p className="demo__tip">{t('demo.quiz.tip')}</p>
      <div className="demo-paper">
        <ChoiceQuestion
          id={`demo-quiz-${round}`}
          prompt={
            <>
              <p className="lire-word" lang="ja">
                <ruby>
                  {WORD.jp}
                  <rp>(</rp>
                  <rt>{WORD.reading}</rt>
                  <rp>)</rp>
                </ruby>
              </p>
              <p className="choice-q__question">{t('pretest.question')}</p>
            </>
          }
          choices={choices}
          answer={WORD.answer}
          onAnswer={() => onTry?.()}
          feedback={(chosen) =>
            `${t(chosen === WORD.answer ? 'pretest.right' : 'pretest.wrong')} ${t('pretest.answer', { meaning: choices[WORD.answer] })}`
          }
          nextLabel={t('demo.again')}
          onNext={() => setRound((r) => r + 1)}
        />
      </div>
    </div>
  )
}
