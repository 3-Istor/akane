import './Seal.css'

// A hanko: the achievement's kanji in a vermilion square, set slightly askew. Locked: a grey
// outline. `stamp` plays the stamping move once (none under reduced motion).
export default function Seal({ kanji, locked = false, size = 'md', stamp = false, className = '' }) {
  const classes = ['seal', `seal--${size}`, locked && 'seal--locked', stamp && 'seal--stamp', className]
    .filter(Boolean)
    .join(' ')
  return (
    <span className={classes} lang="ja" aria-hidden="true">
      {kanji}
    </span>
  )
}
