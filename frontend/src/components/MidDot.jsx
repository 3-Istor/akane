import { Fragment } from 'react'

// Inclusive French writing ("Sûr·e"): the body font draws the middle dot so small that the word reads
// "Sûre". Each dot is drawn in a Latin font instead, with a little room around it.
export default function MidDot({ text }) {
  const parts = String(text ?? '').split('·')
  if (parts.length === 1) return text
  return parts.map((part, i) => (
    <Fragment key={i}>
      {i > 0 && <span className="middot">·</span>}
      {part}
    </Fragment>
  ))
}
