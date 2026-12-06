// Le monde, les voisins (PR 4): the sheet of the neighbours (the six emotes, who is here with the way to them and to
// their open house, "Voyager discrètement" and "Ouvrir ma maison aux visites", the way to la place for words), and
// the card of a traveller one touched. No free text anywhere in the world: signs only.
import { useEffect, useRef } from 'react'
import Avatar from '../Avatar.jsx'
import Icon from '../Icon.jsx'
import { EMOTES, emoteUrl } from '../../monde/emotes.js'
import { travellerName } from '../../monde/presence.js'
import { useMondeT as useT } from '../../monde/strings.js'

export function EmoteRow({ onEmote, busy = false, autoFocus = false }) {
  const t = useT()
  const first = useRef(null)
  useEffect(() => {
    if (autoFocus) first.current?.focus({ preventScroll: true })
  }, [autoFocus])
  return (
    <ul className="monde-emotes" aria-label={t('monde.emotesTitle')}>
      {EMOTES.map((id, i) => (
        <li key={id}>
          <button type="button" ref={i === 0 ? first : undefined} className="monde-emote" onClick={() => onEmote(id)} disabled={busy} aria-label={t(`monde.emote.${id}`)} title={t(`monde.emote.${id}`)}>
            <img src={emoteUrl(id)} alt="" width="44" height="44" />
          </button>
        </li>
      ))}
    </ul>
  )
}

function Toggle({ id, on, label, note, onChange, busy }) {
  return (
    <div className="monde-toggle">
      <button type="button" id={id} role="switch" aria-checked={on} aria-describedby={`${id}-note`} className="monde-toggle__switch" onClick={() => onChange(!on)} disabled={busy}>
        <span className="monde-toggle__knob" aria-hidden="true" />
        <span className="monde-toggle__label">{label}</span>
      </button>
      <p id={`${id}-note`} className="monde-toggle__note">
        {note}
      </p>
    </div>
  )
}

export function NeighboursSheet({ travellers, settings, busy, onEmote, onJoin, onVisit, onSetting, onClose }) {
  const t = useT()
  return (
    <section className="monde-sheet monde-neighbours" aria-labelledby="monde-neighbours-title">
      <div className="monde-sheet__head">
        <h2 id="monde-neighbours-title" className="monde-sheet__title">
          <span lang="ja">となり</span>
          <span className="monde-sheet__who">{t('monde.neighbours')}</span>
        </h2>
        <button type="button" className="monde-sheet__close" aria-label={t('monde.close')} onClick={onClose}>
          <Icon name="close" size={20} />
        </button>
      </div>
      <h3 className="monde-neighbours__sub">{t('monde.emotesTitle')}</h3>
      <EmoteRow onEmote={onEmote} busy={busy === 'emote'} autoFocus />
      {settings?.hidden && <p className="monde-sheet__note monde-sheet__note--soft">{t('monde.discreetBadge')}</p>}

      <h3 className="monde-neighbours__sub">{t('monde.hereTitle')}</h3>
      {travellers.length === 0 ? (
        <p className="monde-sheet__note monde-sheet__note--soft">{t('monde.nobody')}</p>
      ) : (
        <ul className="monde-neighbours__list">
          {travellers.map((tr) => (
            <li key={tr.id} className="monde-neighbour">
              <Avatar character={tr.avatar?.character} bandana={tr.avatar?.bandana} hex={tr.avatar?.hex} accessory={tr.avatar?.accessory} background={null} size={40} bare />
              <span className="monde-neighbour__name">{travellerName(tr, t('monde.traveller'))}</span>
              <span className="monde-neighbour__actions">
                <button type="button" className="monde-chip" onClick={() => onJoin(tr)}>
                  {t('monde.join')}
                </button>
                {tr.house && (
                  <button type="button" className="monde-chip monde-chip--house" onClick={() => onVisit(tr)}>
                    {t('monde.visit')}
                  </button>
                )}
              </span>
            </li>
          ))}
        </ul>
      )}

      <Toggle id="monde-discreet" on={Boolean(settings?.hidden)} label={t('monde.discreet')} note={t('monde.discreetNote')} busy={busy === 'hidden'} onChange={(on) => onSetting({ hidden: on })} />
      <Toggle id="monde-house-public" on={Boolean(settings?.house_public)} label={t('monde.housePublic')} note={t('monde.housePublicNote')} busy={busy === 'house_public'} onChange={(on) => onSetting({ house_public: on })} />
      <p className="monde-sheet__note monde-neighbours__place">
        {t('monde.talkAtPlace')}{' '}
        <a href="#/village/place">{t('monde.talkLink')}</a>
      </p>
    </section>
  )
}

export function TravellerSheet({ traveller, busy, onEmote, onJoin, onVisit, onClose }) {
  const t = useT()
  const name = travellerName(traveller, t('monde.traveller'))
  return (
    <section className="monde-sheet monde-traveller" aria-labelledby="monde-traveller-title">
      <div className="monde-sheet__head">
        <h2 id="monde-traveller-title" className="monde-sheet__title">
          {name}
        </h2>
        <button type="button" className="monde-sheet__close" aria-label={t('monde.close')} onClick={onClose}>
          <Icon name="close" size={20} />
        </button>
      </div>
      <div className="monde-traveller__body">
        <Avatar character={traveller.avatar?.character} bandana={traveller.avatar?.bandana} hex={traveller.avatar?.hex} accessory={traveller.avatar?.accessory} background={null} size={64} bare />
        <div className="monde-traveller__links">
          <a className="monde-chip" href={`#/village/${traveller.id}`}>
            {t('monde.profile')}
          </a>
          {traveller.house && (
            <button type="button" className="monde-chip monde-chip--house" onClick={() => onVisit(traveller)}>
              {t('monde.visit')}
            </button>
          )}
          <button type="button" className="monde-chip" onClick={() => onJoin(traveller)}>
            {t('monde.join')}
          </button>
        </div>
      </div>
      <h3 className="monde-neighbours__sub">{t('monde.emotesTitle')}</h3>
      <EmoteRow onEmote={onEmote} busy={busy === 'emote'} autoFocus />
    </section>
  )
}
