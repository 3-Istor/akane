import { useT } from '../i18n/index.js'
import Art from './Art.jsx'

// A home-made sticker (src/art/sticker-<id>.svg). With `decorative`, the text around already says it.
export default function Sticker({ id, size = 96, decorative = false, className = '' }) {
  const t = useT()
  const a11y = decorative ? { 'aria-hidden': true } : { role: 'img', 'aria-label': t('place.sticker', { label: t(`sticker.${id}`) }) }
  return (
    <span className={`sticker ${className}`.trim()} style={{ width: size, height: size }} {...a11y}>
      <Art name={`sticker-${id}`} decorative still />
    </span>
  )
}
