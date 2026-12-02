import './RetainedHelp.css'

export const RETAINED_HELP =
  "Un mot est retenu quand tu t'en souviens encore après trois semaines. Ce chiffre monte doucement les premières semaines : c'est normal."

// The small "?" next to the "mots retenus" counter. It opens the explanation (HelpText) below.
export function HelpButton({ open, onToggle, controls }) {
  return (
    <button
      type="button"
      className={`help-btn${open ? ' help-btn--open' : ''}`}
      aria-expanded={open}
      aria-controls={controls}
      aria-label="Qu'est-ce qu'un mot retenu ?"
      onClick={onToggle}
    >
      <span aria-hidden="true">?</span>
    </button>
  )
}

export function HelpText({ id, open }) {
  return (
    <p id={id} className="help-text" hidden={!open}>
      {RETAINED_HELP}
    </p>
  )
}
