import { useEffect, useMemo, useRef, useState } from 'react'
import { getAchievements, getProfile, saveProfile } from '../api.js'
import Art, { ArtImg } from '../components/Art.jsx'
import Avatar from '../components/Avatar.jsx'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import Icon from '../components/Icon.jsx'
import Seal from '../components/Seal.jsx'
import { backgroundScene, bandanaHex, groupAchievements, lockedChoices, profileBody, profileSaveError, sceneCrop, unlockedFirst } from '../lib/avatar.js'
import { errorMessage, SESSION_EXPIRED } from '../lib/errors.js'
import { frenchDate } from '../lib/stats.js'
import { announceUnlocked } from '../lib/unlocked.js'
import { dayKey } from '../lib/universe.js'
import './Profile.css'

// The profile for the avatar; seals caught up from past progress come with it and are shown.
export async function loadProfile() {
  const profile = await getProfile()
  announceUnlocked(profile?.unlocked)
  return profile
}

// The grid of seals (its `unlocked` is normally empty, the profile has caught up already).
async function loadAchievements() {
  const data = await getAchievements()
  announceUnlocked(data?.unlocked)
  return data?.achievements ?? []
}

function draftOf(profile) {
  return {
    nickname: profile.nickname ?? '',
    character: profile.character,
    bandana: profile.bandana,
    accessory: profile.accessory ?? null,
    background: profile.background,
  }
}

const sameDraft = (a, b) => JSON.stringify(profileBody(a)) === JSON.stringify(profileBody(b))

function Tile({ selected, entry, onPick, children, wide = false }) {
  const locked = entry && !entry.unlocked
  return (
    <li className="tiles__item" role="none">
      <button
        type="button"
        role="radio"
        aria-checked={selected}
        tabIndex={selected ? 0 : -1}
        className={`tile${selected ? ' tile--on' : ''}${locked ? ' tile--locked' : ''}${wide ? ' tile--wide' : ''}`}
        onClick={onPick}
      >
        <span className="tile__thumb" aria-hidden="true">
          {children}
          {locked && (
            <span className="tile__lock">
              <Icon name="lock" size={14} strokeWidth={2.6} />
            </span>
          )}
        </span>
        <span className="tile__label">{entry ? entry.label_fr : 'Aucun'}</span>
        {locked && <span className="tile__unlock">Débloqué par : {entry.unlock_title_fr}</span>}
      </button>
    </li>
  )
}

function Picker({ id, title, children }) {
  const row = useRef(null)
  // The chosen tile is in view when the page opens, without scrolling the page itself.
  useEffect(() => {
    const el = row.current
    const on = el?.querySelector('.tile--on')
    if (!el || !on) return
    const item = on.parentElement
    if (item.offsetLeft + item.offsetWidth > el.clientWidth) el.scrollLeft = item.offsetLeft - el.clientWidth / 2 + item.offsetWidth / 2
  }, [])
  // Arrow keys move the choice along the row, like any radio group.
  const onKeyDown = (event) => {
    const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[event.key]
    if (!step) return
    const radios = [...row.current.querySelectorAll('[role="radio"]')]
    const at = radios.indexOf(document.activeElement)
    if (at === -1) return
    event.preventDefault()
    const target = radios[(at + step + radios.length) % radios.length]
    target.focus()
    target.click()
    target.scrollIntoView({ block: 'nearest', inline: 'nearest' })
  }
  return (
    <section className="picker" aria-labelledby={`picker-${id}`}>
      <h3 id={`picker-${id}`} className="picker__title">
        {title}
      </h3>
      <ul className="tiles" ref={row} role="radiogroup" aria-labelledby={`picker-${id}`} onKeyDown={onKeyDown}>
        {children}
      </ul>
    </section>
  )
}

function SealDetail({ achievement }) {
  const date = achievement.unlocked_at ? frenchDate(dayKey(new Date(achievement.unlocked_at))) : null
  return (
    <div className="seal-detail" aria-live="polite">
      <p className="seal-detail__title">{achievement.title_fr}</p>
      <p>{achievement.description_fr}</p>
      <p className="seal-detail__meta">{date ? `Obtenu le ${date}` : 'Pas encore obtenu'}</p>
      {achievement.unlocks?.length > 0 && (
        <p className="seal-detail__meta">Débloque : {achievement.unlocks.map((u) => u.label_fr).join(', ')}</p>
      )}
    </div>
  )
}

function Achievements({ list }) {
  const [open, setOpen] = useState(null)
  const groups = useMemo(() => groupAchievements(list), [list])
  const got = list.filter((a) => a.unlocked_at).length
  return (
    <section className="card achievements" aria-labelledby="achievements-title">
      <h2 id="achievements-title" className="achievements__title">
        <span lang="ja">判子</span> <span className="achievements__title-fr">Tes succès</span>
        <span className="achievements__count">
          {got} / {list.length}
        </span>
      </h2>
      {groups.map((g) => {
        const selected = g.items.find((a) => a.key === open)
        return (
          <div key={g.group} className="achievements__group">
            <h3 className="achievements__group-title">{g.title}</h3>
            <ul className="achievements__grid">
              {g.items.map((a) => (
                <li key={a.key}>
                  <button
                    type="button"
                    className={`achievement${a.unlocked_at ? '' : ' achievement--locked'}${open === a.key ? ' achievement--open' : ''}`}
                    aria-expanded={open === a.key}
                    onClick={() => setOpen((k) => (k === a.key ? null : a.key))}
                  >
                    <Seal kanji={a.kanji} locked={!a.unlocked_at} />
                    <span className="achievement__title">{a.title_fr}</span>
                    <span className="visually-hidden">{a.unlocked_at ? ', obtenu' : ', pas encore obtenu'}</span>
                  </button>
                </li>
              ))}
            </ul>
            {selected && <SealDetail achievement={selected} />}
          </div>
        )
      })}
    </section>
  )
}

export default function Profile() {
  const [profile, setProfile] = useState(null)
  const [achievements, setAchievements] = useState(null)
  const [draft, setDraft] = useState(null)
  const [banner, setBanner] = useState('')
  const [status, setStatus] = useState('')
  const [busy, setBusy] = useState(false)
  const [attempt, setAttempt] = useState(0)
  const now = useMemo(() => new Date(), [])

  useEffect(() => {
    let ignore = false
    loadProfile()
      .then((p) => {
        if (ignore) return
        setProfile(p)
        setDraft(draftOf(p))
        setBanner('')
        // After the profile, so the catch-up is already done and announced once.
        return loadAchievements().then((a) => !ignore && setAchievements(a))
      })
      .catch((error) => !ignore && setBanner(errorMessage(error)))
    return () => {
      ignore = true
    }
  }, [attempt])

  const catalog = profile?.catalog
  const locked = draft ? lockedChoices(draft, catalog) : []
  const changed = draft && profile ? !sameDraft(draft, draftOf(profile)) : false
  const pick = (kind, id) => {
    setStatus('')
    setDraft((d) => ({ ...d, [kind]: id }))
  }

  const save = async (event) => {
    event?.preventDefault()
    if (!draft || locked.length > 0 || busy) return
    setBusy(true)
    setStatus('')
    try {
      const saved = await saveProfile(profileBody(draft))
      setProfile(saved)
      setDraft(draftOf(saved))
      setBanner('')
      setStatus("C'est enregistré.")
    } catch (error) {
      setBanner(error?.status === 422 ? profileSaveError(error.detail) : errorMessage(error))
    } finally {
      setBusy(false)
    }
  }

  const publicName = draft ? draft.nickname.trim() || profile.display_name : ''
  const hex = draft ? bandanaHex(draft.bandana, catalog?.bandanas) : undefined

  return (
    <main className="profile">
      <header className="profile__head">
        <a href="#/" className="profile__back" aria-label="Retour à l'accueil">
          <Icon name="chevron-left" size={22} />
        </a>
        <div className="profile__title">
          <span lang="ja" className="profile__title-jp" aria-hidden="true">
            名札
          </span>
          <h1 className="profile__title-fr">Ton profil</h1>
        </div>
      </header>

      <Banner
        action={
          banner === SESSION_EXPIRED ? (
            <Button variant="paper" size="sm" onClick={() => window.location.reload()}>
              Recharger
            </Button>
          ) : banner && !profile ? (
            <Button variant="paper" size="sm" onClick={() => setAttempt((n) => n + 1)}>
              Réessayer
            </Button>
          ) : null
        }
      >
        {banner}
      </Banner>

      {!profile && !banner && <p className="muted">On ouvre ton armoire…</p>}

      {profile && draft && (
        <form className="profile__form" onSubmit={save}>
          <section className="profile__hero" aria-label="Ton avatar">
            <Avatar
              size={160}
              character={draft.character}
              bandana={draft.bandana}
              hex={hex}
              accessory={draft.accessory}
              background={draft.background}
              now={now}
              label={`Ton avatar : ${catalog.characters.find((c) => c.id === draft.character)?.label_fr ?? draft.character}`}
            />
            <p className="profile__name">{publicName}</p>
            {locked.length > 0 && (
              <div className="profile__preview" role="status">
                <p className="profile__preview-title">
                  <Icon name="lock" size={16} /> Pas encore débloqué
                </p>
                {locked.map((c) => (
                  <p key={c.kind}>
                    {c.label_fr} · Débloqué par : {c.unlock_title_fr}
                  </p>
                ))}
              </div>
            )}
          </section>

          <section className="card profile__card">
            <label className="profile__field">
              <span className="profile__label">Ton nom dans le village</span>
              <input
                className="profile__input"
                type="text"
                value={draft.nickname}
                placeholder={profile.display_name}
                maxLength={40}
                autoComplete="nickname"
                onChange={(e) => {
                  setStatus('')
                  setDraft((d) => ({ ...d, nickname: e.target.value }))
                }}
              />
              <span className="profile__hint">Vide : ton nom de compte, {profile.display_name}.</span>
            </label>

            <Picker id="character" title="Personnage">
              {unlockedFirst(catalog.characters).map((c) => (
                <Tile key={c.id} entry={c} selected={draft.character === c.id} onPick={() => pick('character', c.id)}>
                  <span className="tile__character" style={{ '--bandana': hex }}>
                    <Art name={`avatar-${c.id}`} decorative />
                  </span>
                </Tile>
              ))}
            </Picker>

            <Picker id="bandana" title="Foulard">
              {unlockedFirst(catalog.bandanas).map((b) => (
                <Tile key={b.id} entry={b} selected={draft.bandana === b.id} onPick={() => pick('bandana', b.id)}>
                  <span className="tile__swatch" style={{ background: bandanaHex(b.id, catalog.bandanas) }} />
                </Tile>
              ))}
            </Picker>

            <Picker id="accessory" title="Accessoire">
              <Tile selected={draft.accessory === null} onPick={() => pick('accessory', null)}>
                <span className="tile__none" />
              </Tile>
              {unlockedFirst(catalog.accessories).map((a) => (
                <Tile key={a.id} entry={a} selected={draft.accessory === a.id} onPick={() => pick('accessory', a.id)}>
                  <Art name={`acc-${a.id}`} className="tile__acc" decorative />
                </Tile>
              ))}
            </Picker>

            <Picker id="background" title="Décor">
              {unlockedFirst(catalog.backgrounds).map((b) => (
                <Tile key={b.id} entry={b} selected={draft.background === b.id} onPick={() => pick('background', b.id)}>
                  <ArtImg name={backgroundScene(b.id, now)} viewBox={sceneCrop(backgroundScene(b.id, now))} className="tile__scene" />
                </Tile>
              ))}
            </Picker>

            <div className="profile__save">
              <Button type="submit" variant="primary" block disabled={busy || locked.length > 0 || !changed}>
                {busy ? 'On enregistre…' : 'Enregistrer'}
              </Button>
              <p className="profile__status" aria-live="polite">
                {locked.length > 0 ? 'Choisis ce qui est débloqué pour enregistrer.' : status}
              </p>
            </div>
          </section>
        </form>
      )}

      {achievements && achievements.length > 0 && <Achievements list={achievements} />}

      {/* Required by the voice's terms (VOICEVOX) */}
      <p className="profile__credit">
        Voix : VOICEVOX:<span lang="ja">四国めたん</span>
      </p>
    </main>
  )
}
