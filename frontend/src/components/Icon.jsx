const PATHS = {
  speaker: (
    <>
      <path d="M4 9v6h4l5 4V5L8 9z" />
      <path d="M16.5 8.5a5 5 0 0 1 0 7" />
    </>
  ),
  play: <path d="M8 5.5v13l10.5-6.5z" />,
  pause: (
    <>
      <path d="M9 5.5v13" />
      <path d="M15 5.5v13" />
    </>
  ),
  stop: <rect x="6.5" y="6.5" width="11" height="11" rx="1.5" />,
  restart: (
    <>
      <path d="M4.5 12a7.5 7.5 0 1 0 2.2-5.3" />
      <path d="M4.5 4.5v4h4" />
    </>
  ),
  more: (
    <>
      <path d="M6 12h.01" />
      <path d="M12 12h.01" />
      <path d="M18 12h.01" />
    </>
  ),
  'play-from': (
    <>
      <path d="M4 6.5v11l7-5.5z" />
      <path d="M14 8h6" />
      <path d="M14 12h6" />
      <path d="M14 16h6" />
    </>
  ),
  translate: (
    <>
      <path d="M3.5 6h9" />
      <path d="M8 4v2" />
      <path d="M5.5 6c.6 3 2.6 5.3 5.5 6.5" />
      <path d="M10.5 6c-.6 3-2.6 5.3-5.5 6.5" />
      <path d="M12.5 20l3.75-8 3.75 8" />
      <path d="M13.9 17h4.7" />
    </>
  ),
  check: <path d="M5 12.5l4.5 4.5L19 7.5" />,
  'chevron-left': <path d="M15 5l-7 7 7 7" />,
  'chevron-right': <path d="M9 5l7 7-7 7" />,
  book: (
    <>
      <path d="M12 6.5C10 5 7 4.5 4 5v13c3-.5 6 0 8 1.5 2-1.5 5-2 8-1.5V5c-3-.5-6 0-8 1.5z" />
      <path d="M12 6.5v13" />
    </>
  ),
  chart: (
    <>
      <path d="M4 20h16" />
      <path d="M7 16v-4" />
      <path d="M12 16V8" />
      <path d="M17 16V5" />
    </>
  ),
  lock: (
    <>
      <rect x="5" y="11" width="14" height="9.5" rx="2" />
      <path d="M8.5 11V8a3.5 3.5 0 0 1 7 0v3" />
    </>
  ),
  person: (
    <>
      <circle cx="12" cy="8.5" r="3.8" />
      <path d="M4.5 20c.8-3.8 3.8-6 7.5-6s6.7 2.2 7.5 6" />
    </>
  ),
  // A calligraphy brush over its stroke: the Pratiquer tab.
  brush: (
    <>
      <path d="M18.5 3.5l2 2-8.2 8.6-2.6-2.4z" />
      <path d="M9.7 11.7c-2.2-.2-3.8 1.2-4 3.3-.1 1.4-.8 2.4-2.2 3 2.6 1.6 6.9 1.1 8.3-1.6.7-1.3.6-2.6-.5-3.4" />
      <path d="M13.5 20.5h7" />
    </>
  ),
  // A round-bottomed flask with a bubble: the Labo.
  flask: (
    <>
      <path d="M9.5 3.5h5" />
      <path d="M10.5 3.5v5.2L5.6 17.4A2.2 2.2 0 0 0 7.5 20.5h9a2.2 2.2 0 0 0 1.9-3.1l-4.9-8.7V3.5" />
      <path d="M7.6 14.5h8.8" />
      <circle cx="11" cy="17.3" r="0.9" />
    </>
  ),
  // Two houses side by side, the taller one with its door: the village.
  village: (
    <>
      <path d="M2.5 13L7 9l3 2.6" />
      <path d="M4 12v8h6" />
      <path d="M9.5 9.5L15.5 4l6 5.5" />
      <path d="M11.5 8v12h8V8" />
      <path d="M14.2 20v-4.2h2.6V20" />
    </>
  ),
  trash: (
    <>
      <path d="M4.5 7h15" />
      <path d="M9.5 7V4.5h5V7" />
      <path d="M6.5 7l1 13h9l1-13" />
    </>
  ),
  close: <path d="M6 6l12 12M18 6L6 18" />,
  // A small shrine bell (suzu) for the soft sounds; with a stroke across when they are muted.
  bell: (
    <>
      <path d="M12 3.5v1.5" />
      <path d="M6.5 16.5c0-6 1.8-9.5 5.5-9.5s5.5 3.5 5.5 9.5z" />
      <path d="M4.5 16.5h15" />
      <path d="M10.2 19.2a2 2 0 0 0 3.6 0" />
    </>
  ),
  'bell-off': (
    <>
      <path d="M12 3.5v1.5" />
      <path d="M6.5 16.5c0-6 1.8-9.5 5.5-9.5s5.5 3.5 5.5 9.5z" />
      <path d="M4.5 16.5h15" />
      <path d="M10.2 19.2a2 2 0 0 0 3.6 0" />
      <path d="M4 4l16 16" />
    </>
  ),
  // Two quavers for the background music; with a stroke across when it is off.
  music: (
    <>
      <path d="M9 17.5V6l10-2v11.5" />
      <circle cx="6.5" cy="17.5" r="2.5" />
      <circle cx="16.5" cy="15.5" r="2.5" />
    </>
  ),
  'music-off': (
    <>
      <path d="M9 17.5V6l10-2v11.5" />
      <circle cx="6.5" cy="17.5" r="2.5" />
      <circle cx="16.5" cy="15.5" r="2.5" />
      <path d="M4 4l16 16" />
    </>
  ),
  home: (
    <>
      <path d="M4 11l8-7 8 7" />
      <path d="M6 9.5V20h12V9.5" />
      <path d="M10 20v-5h4v5" />
    </>
  ),
}

// Inline stroke icon. Decorative by default; pass `label` to expose it to assistive tech.
export default function Icon({ name, size = 20, strokeWidth = 2.2, label, className = '', ...rest }) {
  const a11y = label ? { role: 'img', 'aria-label': label } : { 'aria-hidden': true }
  return (
    <svg
      className={`icon ${className}`.trim()}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={strokeWidth}
      strokeLinecap="round"
      strokeLinejoin="round"
      focusable="false"
      {...a11y}
      {...rest}
    >
      {PATHS[name]}
    </svg>
  )
}
