// The look of right and wrong in every multiple-choice exercise (see lib/choice.js and
// theme/choice.css): a mark on each answered option, and one sentence that says it.
import { useT } from '../i18n/index.js'
import { nbsp } from '../lib/lire.js'
import Icon from './Icon.jsx'

export { choiceClass, choiceState } from '../lib/choice.js'

// At the end of an answered option: a check (right, or the right answer) or a cross (the wrong choice),
// with words for a screen reader, so colour is never the only sign.
export function ChoiceMark({ state }) {
  const t = useT()
  if (state !== 'ok' && state !== 'ko' && state !== 'answer') return null
  return (
    <span className={`choice__mark choice__mark--${state}`}>
      <Icon name={state === 'ko' ? 'close' : 'check'} size={16} strokeWidth={3.2} />
      <span className="visually-hidden">{` (${t(`choice.sr.${state}`)})`}</span>
    </span>
  )
}

// "Pas tout à fait, la réponse : …", the answer kept on one line (Japanese would break anywhere, 昼 | ご飯).
const SLOT = '\u0000'
function WrongLine({ t, answer }) {
  const [before, after = ''] = t('choice.wrong', { answer: SLOT }).split(SLOT)
  return (
    <>
      {nbsp(before)}
      <span className="choice-verdict__answer">{answer ?? ''}</span>
      {nbsp(after)}
    </>
  )
}

// "Juste" or "Pas tout à fait, la réponse : …", with the same mark. right: null before an answer
// (the live region is already there, empty, so the answer is announced). children: a line more.
// live={false} when a live region around it already announces it.
export function ChoiceVerdict({ right, answer, live = true, onIndigo = false, className = '', children }) {
  const t = useT()
  const answered = right === true || right === false
  const classes = [
    'choice-verdict',
    answered && `choice-verdict--${right ? 'ok' : 'ko'}`,
    onIndigo && 'choice-verdict--on-indigo',
    className,
  ]
    .filter(Boolean)
    .join(' ')
  return (
    <div className={classes} {...(live ? { role: 'status', 'aria-live': 'polite' } : {})}>
      {answered && (
        <>
          <p className="choice-verdict__line">
            <span className={`choice__mark choice__mark--${right ? 'ok' : 'ko'}`} aria-hidden="true">
              <Icon name={right ? 'check' : 'close'} size={15} strokeWidth={3.2} />
            </span>
            <span>{right ? nbsp(t('choice.right')) : <WrongLine t={t} answer={answer} />}</span>
          </p>
          {children && <p className="choice-verdict__more">{typeof children === 'string' ? nbsp(children) : children}</p>}
        </>
      )}
    </div>
  )
}
