import Art from './Art.jsx'
import Segments from './Segments.jsx'
import './KonTrail.css'

// The session's progress as a path to the shrine: Kon walks along the segments towards a small
// torii and reacts to each answer (`mood`: 'good' hops, 'again' tilts the head). `beat` changes
// on every answer so the same mood plays again.
export default function KonTrail({ total, done, current, label, mood, beat }) {
  const share = total > 0 ? Math.min(1, done / total) : 0
  return (
    <div className="kon-trail">
      <div className="kon-trail__path" aria-hidden="true">
        <span className="kon-trail__kon" style={{ left: `calc(${share * 100}% - ${share * 40}px)` }}>
          <span key={beat} className={`kon-trail__move${mood ? ` kon-trail__move--${mood}` : ''}`}>
            <Art name="kon-a" viewBox="22 4 156 136" decorative />
          </span>
        </span>
        <svg className="kon-trail__torii" viewBox="0 0 30 28" focusable="false">
          <path d="M2 5 Q15 1 28 5 L28 8 Q15 5 2 8 Z" fill="#1b1b1f" stroke="#0f1830" strokeWidth="1.6" />
          <path d="M5 12 H25" stroke="#0f1830" strokeWidth="5" />
          <path d="M5 12 H25" stroke="#c63a22" strokeWidth="2.6" />
          <path d="M8 7 V27 M22 7 V27" stroke="#0f1830" strokeWidth="5" />
          <path d="M8 7 V27 M22 7 V27" stroke="#c63a22" strokeWidth="2.6" />
        </svg>
      </div>
      <Segments total={total} done={done} current={current} label={label} />
    </div>
  )
}
