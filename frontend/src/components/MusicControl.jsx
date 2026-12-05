// Background music: the small round button of a header (beside the bell of the soft sounds) and the compact sheet it
// opens (on/off, a track or all at random, volume, the credits of the track heard). The player itself lives in
// lib/music.js, above the screens, so the music goes on from one screen to the next.
import { useEffect, useRef, useState, useSyncExternalStore } from 'react'
import { createPortal } from 'react-dom'
import { useT } from '../i18n/index.js'
import { chooseTrack, getMusicState, loadTracks, setMusicOn, setMusicVolume, subscribeMusic } from '../lib/music.js'
import Icon from './Icon.jsx'
import './MusicControl.css'
import './SoundToggle.css'

export function useMusic() {
  return useSyncExternalStore(subscribeMusic, getMusicState, getMusicState)
}

// The credits of a track, as its licence asks: title, artist, licence, link.
export function MusicCredit({ track }) {
  const t = useT()
  if (!track) return null
  return (
    <p className="music-credit">
      <span className="music-credit__label">{t('music.credit')}</span> {track.credit}{' '}
      <a href={track.source} target="_blank" rel="noreferrer noopener">
        {t('music.source')}
      </a>
    </p>
  )
}

// What the sheet holds; also the Labo's demo.
export function MusicPanel() {
  const t = useT()
  const m = useMusic()
  useEffect(() => {
    loadTracks()
  }, [])
  if (m.available === null) return <p className="music-panel__note">{t('music.loading')}</p>
  if (!m.available) return <p className="music-panel__note">{t('music.coming')}</p>
  const shown = m.current ?? m.tracks.find((x) => x.id === m.choice) ?? null
  return (
    <div className="music-panel">
      <button
        type="button"
        className={`music-panel__switch${m.on ? ' music-panel__switch--on' : ''}`}
        aria-pressed={m.on}
        onClick={() => setMusicOn(!m.on)}
      >
        <span className="music-panel__knob" aria-hidden="true" />
        {t(m.on ? 'music.on' : 'music.off')}
      </button>
      {m.on && m.status === 'waiting' && <p className="music-panel__note">{t('music.waiting')}</p>}
      {m.on && m.listening && <p className="music-panel__note">{t('music.listening')}</p>}

      <fieldset className="music-panel__tracks">
        <legend>{t('music.track')}</legend>
        {[{ id: 'shuffle', title: t('music.shuffle') }, ...m.tracks].map((x) => (
          <label key={x.id} className={`music-panel__track${m.choice === x.id ? ' music-panel__track--on' : ''}`}>
            <input type="radio" name="music-track" value={x.id} checked={m.choice === x.id} onChange={() => chooseTrack(x.id)} />
            <span>
              {x.title}
              {x.artist && <span className="music-panel__artist"> · {x.artist}</span>}
              {m.on && m.current?.id === x.id && m.status === 'playing' && <span className="music-panel__now"> {t('music.now')}</span>}
            </span>
          </label>
        ))}
      </fieldset>

      <label className="music-panel__volume">
        <span>{t('music.volume')}</span>
        <input
          type="range"
          min="0"
          max="100"
          step="5"
          value={Math.round(m.volume * 100)}
          onChange={(e) => setMusicVolume(Number(e.target.value) / 100)}
          aria-valuetext={`${Math.round(m.volume * 100)} %`}
        />
      </label>
      <p className="music-panel__note">{t('music.duckNote')}</p>
      {shown && <MusicCredit track={shown} />}
    </div>
  )
}

const FOCUSABLE = 'a[href], button:not([disabled]), input:not([disabled]), [tabindex]:not([tabindex="-1"])'

export function MusicSheet({ onClose }) {
  const t = useT()
  const panelRef = useRef(null)
  const closeRef = useRef(null)
  const back = useRef(typeof document !== 'undefined' ? document.activeElement : null)
  useEffect(() => {
    const previous = back.current
    closeRef.current?.focus()
    return () => previous?.isConnected && previous.focus?.({ preventScroll: true })
  }, [])
  const onKeyDown = (e) => {
    e.stopPropagation() // the session rates cards with 1 to 4: keys typed here never reach it
    if (e.key === 'Escape') onClose()
    if (e.key !== 'Tab' || !panelRef.current) return
    const items = [...panelRef.current.querySelectorAll(FOCUSABLE)]
    if (!items.length) return
    const active = document.activeElement
    if (e.shiftKey && active === items[0]) {
      e.preventDefault()
      items.at(-1).focus()
    } else if (!e.shiftKey && active === items.at(-1)) {
      e.preventDefault()
      items[0].focus()
    }
  }
  return createPortal(
    <div className="music-sheet" onKeyDown={onKeyDown}>
      <div className="music-sheet__scrim" onClick={onClose} aria-hidden="true" />
      <div ref={panelRef} className="music-sheet__panel" role="dialog" aria-modal="true" aria-labelledby="music-sheet-title">
        <div className="music-sheet__bar">
          <h2 id="music-sheet-title" className="music-sheet__title">
            {t('music.title')}
          </h2>
          <button ref={closeRef} type="button" className="music-sheet__close" aria-label={t('music.close')} onClick={onClose}>
            <Icon name="close" size={22} />
          </button>
        </div>
        <MusicPanel />
      </div>
    </div>,
    document.body,
  )
}

// tone: 'indigo' on the session's night ground, 'paper' on the story's page (as the bell).
export default function MusicControl({ tone = 'indigo', className = '' }) {
  const t = useT()
  const m = useMusic()
  const [open, setOpen] = useState(false)
  const on = m.on && m.available !== false
  return (
    <>
      <button
        type="button"
        className={`sound-toggle sound-toggle--${tone}${on ? '' : ' sound-toggle--off'} ${className}`.trim()}
        aria-haspopup="dialog"
        aria-expanded={open}
        aria-label={t('music.button')}
        title={t(on ? 'music.buttonOn' : 'music.buttonOff')}
        onClick={() => setOpen(true)}
      >
        <Icon name={on ? 'music' : 'music-off'} size={22} />
      </button>
      {open && <MusicSheet onClose={() => setOpen(false)} />}
    </>
  )
}
