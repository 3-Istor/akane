// The expedition camp: a lantern-lit night camp drawn in blocks, in Akane's own colours (paper, vermilion, ink),
// a nod to block games with no logo and no character of any game. Decorative.
const SKY = '#1d2a4a'
const STARS = [[24, 14], [70, 30], [118, 10], [182, 22], [236, 12], [290, 30], [150, 38], [260, 46]]

function blocks(y, from, to, size, fill, shade) {
  const out = []
  for (let x = from; x < to; x += size) {
    out.push(<rect key={`${x}-${y}`} x={x} y={y} width={size} height={size} fill={(x / size) % 2 ? fill : shade} />)
  }
  return out
}

export default function Camp({ className = '' }) {
  return (
    <svg className={className} viewBox="0 0 320 160" aria-hidden="true" focusable="false" shapeRendering="crispEdges">
      <rect width="320" height="160" fill={SKY} />
      {STARS.map(([x, y]) => (
        <rect key={`${x}-${y}`} x={x} y={y} width="4" height="4" fill="#f3ead8" opacity="0.8" />
      ))}
      {/* the moon, a square of paper */}
      <rect x="262" y="18" width="24" height="24" fill="#fbeaa9" />
      <rect x="270" y="18" width="16" height="8" fill="#e9c24f" opacity="0.5" />
      {/* hills of blocks */}
      {blocks(104, 0, 120, 16, '#2a3a63', '#34446e')}
      {blocks(88, 16, 80, 16, '#2a3a63', '#34446e')}
      {blocks(96, 220, 320, 16, '#2a3a63', '#34446e')}
      {/* the ground: a row of earth under a row of grass */}
      {blocks(128, 0, 320, 16, '#4a3a2a', '#5b4834')}
      {blocks(144, 0, 320, 16, '#3a2e22', '#4a3a2a')}
      <rect x="0" y="124" width="320" height="6" fill="#3f6b3a" />
      {/* the tent: vermilion steps, an ink door */}
      <rect x="40" y="116" width="72" height="12" fill="#c63a22" />
      <rect x="48" y="104" width="56" height="12" fill="#c63a22" />
      <rect x="56" y="92" width="40" height="12" fill="#e2553c" />
      <rect x="68" y="80" width="16" height="12" fill="#e2553c" />
      <rect x="68" y="108" width="16" height="20" fill="#0f1830" />
      {/* the campfire: logs and flame blocks */}
      <rect x="150" y="122" width="36" height="6" fill="#5b4834" />
      <rect x="156" y="110" width="8" height="12" fill="#e2553c" />
      <rect x="164" y="102" width="8" height="20" fill="#e9c24f" />
      <rect x="172" y="110" width="8" height="12" fill="#c63a22" />
      <rect x="164" y="96" width="8" height="6" fill="#fbeaa9" />
      {/* the paper lantern on its pole */}
      <rect x="232" y="64" width="4" height="64" fill="#0f1830" />
      <rect x="236" y="64" width="16" height="4" fill="#0f1830" />
      <rect x="240" y="68" width="16" height="4" fill="#0f1830" />
      <rect x="238" y="72" width="20" height="28" fill="#c63a22" />
      <rect x="242" y="76" width="12" height="20" fill="#e9c24f" opacity="0.9" />
      <rect x="238" y="84" width="20" height="2" fill="#0f1830" opacity="0.5" />
      <rect x="240" y="100" width="16" height="4" fill="#0f1830" />
      {/* a chest of blocks by the tent */}
      <rect x="118" y="112" width="20" height="16" fill="#b8861a" />
      <rect x="118" y="118" width="20" height="2" fill="#4a3300" />
      <rect x="126" y="117" width="4" height="5" fill="#f3ead8" />
    </svg>
  )
}
