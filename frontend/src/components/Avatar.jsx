import anchors from '../art/avatar-anchors.json'
import { ACCESSORY_SLOT, accessoryStyle, backgroundScene, bandanaHex, sceneCrop } from '../lib/avatar.js'
import Art, { ArtImg } from './Art.jsx'
import './Avatar.css'

// The learner's avatar, composed from layers in a 200x240 frame: the background scene cropped
// behind, the character (inlined so its neck cloth takes --bandana), and the accessory centred on
// the character's anchor for its slot. The scene is an image; a still character too, its --bandana written in (Art `vars`). size: 40 | 64 | 160 (width in px; height is 1.2 times).
// `label` exposes it to screen readers; without it, it is decorative. `bare`: no frame and no scene, the
// character standing on whatever is behind (the village square). `live`: the character breathes and blinks (one big
// avatar on a screen); otherwise it is drawn still, as avatars come by the dozen (village, lists, the corner of Home).
export default function Avatar({
  character = 'kon',
  bandana = 'vermillon',
  hex,
  accessory = null,
  background = 'sanctuaire',
  size = 64,
  label,
  now,
  bare = false,
  live = false,
  className = '',
}) {
  // background null: no scene, plain paper (the picker's small tiles).
  const scene = background && !bare ? backgroundScene(background, now ?? new Date()) : null
  const slot = accessory ? ACCESSORY_SLOT[accessory] : null
  const place = slot ? accessoryStyle(anchors, character, slot) : null
  const a11y = label ? { role: 'img', 'aria-label': label } : { 'aria-hidden': true }
  return (
    <span
      className={`avatar avatar--${size}${bare ? ' avatar--bare' : ''} ${className}`.trim()}
      style={{ '--bandana': hex ?? bandanaHex(bandana) }}
      {...a11y}
    >
      {scene && <ArtImg name={scene} viewBox={sceneCrop(scene)} className="avatar__scene" />}
      <Art
        name={`avatar-${character}`}
        className="avatar__character"
        decorative
        still={!live}
        tint={live ? (hex ?? bandanaHex(bandana)) : undefined}
        vars={live ? undefined : { '--bandana': hex ?? bandanaHex(bandana) }}
      />
      {place && (
        <span className="avatar__acc" style={place}>
          <Art name={`acc-${accessory}`} decorative still />
        </span>
      )}
    </span>
  )
}
