import { useT } from '../i18n/index.js'
import './RetainedHelp.css'

// The small "?" next to the "mots retenus" counter. It opens the explanation (HelpText) below.
export function HelpButton({ open, onToggle, controls }) {
  const t = useT()
  return (
    <button
      type="button"
      className={`help-btn${open ? ' help-btn--open' : ''}`}
      aria-expanded={open}
      aria-controls={controls}
      aria-label={t('help.retainedButton')}
      onClick={onToggle}
    >
      <span aria-hidden="true">?</span>
    </button>
  )
}

export function HelpText({ id, open }) {
  const t = useT()
  return (
    <p id={id} className="help-text" hidden={!open}>
      {t('help.retained')}
    </p>
  )
}
