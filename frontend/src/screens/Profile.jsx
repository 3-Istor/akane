import { useEffect, useMemo, useRef, useState } from 'react'
import { getAchievements, getMe, saveProfile, updateSettings } from '../api.js'
import Art, { ArtImg } from '../components/Art.jsx'
import Avatar from '../components/Avatar.jsx'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import Icon from '../components/Icon.jsx'
import Seal from '../components/Seal.jsx'
import { backgroundScene, bandanaHex, groupAchievements, lockedChoices, profileBody, profileSaveError, sceneCrop, unlockedFirst } from '../lib/avatar.js'
import { setLanguage, useLanguage, useT } from '../i18n/index.js'
import { errorMessage, sessionExpired } from '../lib/errors.js'
import { formatDay } from '../lib/stats.js'
import { announceUnlocked } from '../lib/unlocked.js'
import { loadProfile } from '../lib/profile.js'
import { dayKey } from '../lib/universe.js'
import { MusicPanel } from '../components/MusicControl.jsx'
import { toggleSound, useSoundEnabled } from '../components/SoundToggle.jsx'
import './Profile.css'

// The profile for the avatar; seals caught up from past progress come with it and are shown.
export { loadProfile }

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
  const t = useT()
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
        <span className="tile__label">{entry ? entry.label_fr : t('profile.none')}</span>
        {locked && (
          <span className="tile__unlock">
            <span className="visually-hidden">{t('profile.unlockedByPrefix')} </span>
            {entry.unlock_title_fr}
          </span>
        )}
      </button>
    </li>
  )
}

function Picker({ id, title, children }) {
  const grid = useRef(null)
  // Arrow keys move the choice through the grid in reading order, like any radio group.
  const onKeyDown = (event) => {
    const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[event.key]
    if (!step) return
    const radios = [...grid.current.querySelectorAll('[role="radio"]')]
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
      <ul className="tiles" ref={grid} role="radiogroup" aria-labelledby={`picker-${id}`} onKeyDown={onKeyDown}>
        {children}
      </ul>
    </section>
  )
}

function SealDetail({ achievement }) {
  const t = useT()
  const date = achievement.unlocked_at ? formatDay(dayKey(new Date(achievement.unlocked_at))) : null
  return (
    <div className="seal-detail" aria-live="polite">
      <p className="seal-detail__title">{achievement.title_fr}</p>
      <p>{achievement.description_fr}</p>
      <p className="seal-detail__meta">{date ? t('profile.earnedOn', { date }) : t('profile.notEarned')}</p>
      {achievement.unlocks?.length > 0 && (
        <p className="seal-detail__meta">{t('profile.unlocks', { list: achievement.unlocks.map((u) => u.label_fr).join(', ') })}</p>
      )}
    </div>
  )
}

function Achievements({ list }) {
  const t = useT()
  const [open, setOpen] = useState(null)
  const groups = useMemo(() => groupAchievements(list), [list])
  const got = list.filter((a) => a.unlocked_at).length
  return (
    <section className="card achievements" aria-labelledby="achievements-title">
      <h2 id="achievements-title" className="achievements__title">
        <span lang="ja">判子</span> <span className="achievements__title-fr">{t('achievements.title')}</span>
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
                    <span className="visually-hidden">{t(a.unlocked_at ? 'achievements.earned' : 'achievements.notEarned')}</span>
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

const LANGUAGE_CHOICES = [
  { value: null, label: 'profile.languageDevice' },
  { value: 'fr', label: 'profile.languageFr', lang: 'fr' },
  { value: 'en', label: 'profile.languageEn', lang: 'en' },
]

// "Langue / Language": applied at once, saved with the profile (null: the device's language).
function LanguagePicker({ setting, onPick, busy }) {
  const t = useT()
  return (
    <section className="card profile__language" aria-labelledby="language-title">
      <h2 id="language-title" className="picker__title">
        {t('profile.language')}
      </h2>
      <div className="language-choice" role="radiogroup" aria-labelledby="language-title">
        {LANGUAGE_CHOICES.map((c) => (
          <button
            key={c.label}
            type="button"
            role="radio"
            lang={c.lang}
            aria-checked={setting === c.value}
            className={`language-choice__btn${setting === c.value ? ' language-choice__btn--on' : ''}`}
            onClick={() => onPick(c.value)}
            disabled={busy}
          >
            {t(c.label)}
          </button>
        ))}
      </div>
    </section>
  )
}

// "Ma séance": the day's due cards served at most (about 15 minutes at 60); the others stay due for the next days.
const DUE_CAPS = [30, 60, 100, 0]

function SessionCapSetting() {
  const t = useT()
  const [cap, setCap] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  useEffect(() => {
    let ignore = false
    getMe()
      .then((me) => !ignore && setCap(me?.session_due_cap ?? 60))
      .catch(() => !ignore && setCap(60))
    return () => {
      ignore = true
    }
  }, [])
  const pick = async (value) => {
    if (value === cap || busy) return
    const previous = cap
    setCap(value)
    setBusy(true)
    try {
      const me = await updateSettings({ session_due_cap: value })
      setCap(me?.session_due_cap ?? value)
      setError('')
    } catch (e) {
      setCap(previous)
      setError(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }
  return (
    <section className="card profile__cap" aria-labelledby="cap-title">
      <h2 id="cap-title" className="picker__title">
        {t('profile.cap.title')}
      </h2>
      <div className="language-choice language-choice--four" role="radiogroup" aria-labelledby="cap-title" aria-describedby="cap-note">
        {DUE_CAPS.map((value) => (
          <button
            key={value}
            type="button"
            role="radio"
            aria-checked={cap === value}
            className={`language-choice__btn${cap === value ? ' language-choice__btn--on' : ''}`}
            onClick={() => pick(value)}
            disabled={busy || cap === null}
          >
            {value ? t('profile.cap.n', { n: value }) : t('profile.cap.none')}
          </button>
        ))}
      </div>
      <p id="cap-note" className="profile__sound-note">
        {t('profile.cap.note')}
      </p>
      {error && <p className="profile__status" role="alert">{error}</p>}
    </section>
  )
}

// "Sons": the soft sounds of the app, on by default; the same switch as the bell of the session.
function SoundSetting() {
  const t = useT()
  const on = useSoundEnabled()
  return (
    <section className="card profile__sound" aria-labelledby="sound-title">
      <h2 id="sound-title" className="picker__title">
        {t('sfx.title')}
      </h2>
      <button
        type="button"
        className={`sound-switch${on ? ' sound-switch--on' : ''}`}
        aria-pressed={on}
        aria-describedby="sound-note"
        onClick={() => toggleSound(!on)}
      >
        <span className="sound-switch__track" aria-hidden="true" />
        <Icon name={on ? 'bell' : 'bell-off'} size={20} />
        {t('sfx.switch')}
      </button>
      <p id="sound-note" className="profile__sound-note">
        {t('sfx.note')}
      </p>
      <h3 className="picker__title profile__music-title">{t('music.title')}</h3>
      <MusicPanel />
    </section>
  )
}

export default function Profile() {
  const t = useT()
  const { setting: languageSetting } = useLanguage()
  const [languageBusy, setLanguageBusy] = useState(false)
  const [profile, setProfile] = useState(null)
  const [achievements, setAchievements] = useState(null)
  const [draft, setDraft] = useState(null)
  const [banner, setBanner] = useState('')
  const [status, setStatus] = useState('')
  const [busy, setBusy] = useState(false)
  const [attempt, setAttempt] = useState(0)
  const now = useMemo(() => new Date(), [])
  // La boucle de nuit: a learner an admin chose is told, quietly, that Kon prepares a session at night.
  const [nightPlan, setNightPlan] = useState(null)

  useEffect(() => {
    let ignore = false
    getMe()
      .then((me) => !ignore && setNightPlan(me?.ai_plan === true ? { on: me.flags?.night_plan !== false } : null))
      .catch(() => {})
    return () => {
      ignore = true
    }
  }, [])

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
      setStatus(t('profile.saved'))
    } catch (error) {
      setBanner(error?.status === 422 ? profileSaveError(error.detail) : errorMessage(error))
    } finally {
      setBusy(false)
    }
  }

  // The language changes at once; the profile keeps the choice, and its labels come back in it.
  const pickLanguage = async (value) => {
    if (value === languageSetting || !profile) return
    const previous = languageSetting
    setLanguage(value)
    setLanguageBusy(true)
    try {
      const saved = await saveProfile({ ...profileBody(draftOf(profile)), language: value })
      setProfile(saved)
      setBanner('')
      loadAchievements()
        .then(setAchievements)
        .catch(() => {})
    } catch (error) {
      setLanguage(previous) // the server kept the old choice: stay consistent with it
      setBanner(errorMessage(error))
    } finally {
      setLanguageBusy(false)
    }
  }

  const publicName = draft ? draft.nickname.trim() || profile.display_name : ''
  const hex = draft ? bandanaHex(draft.bandana, catalog?.bandanas) : undefined

  return (
    <main className="profile">
      <header className="profile__head">
        <a href="#/village" className="profile__back" aria-label={t('village.card.back')}>
          <Icon name="chevron-left" size={22} />
        </a>
        <div className="profile__title">
          <span lang="ja" className="profile__title-jp" aria-hidden="true">
            名札
          </span>
          <h1 className="profile__title-fr">{t('profile.title')}</h1>
        </div>
      </header>

      <Banner
        action={
          banner === sessionExpired() ? (
            <Button variant="paper" size="sm" onClick={() => window.location.reload()}>
              {t('common.reload')}
            </Button>
          ) : banner && !profile ? (
            <Button variant="paper" size="sm" onClick={() => setAttempt((n) => n + 1)}>
              {t('common.retry')}
            </Button>
          ) : null
        }
      >
        {banner}
      </Banner>

      {!profile && !banner && <p className="muted">{t('profile.loading')}</p>}

      {profile && draft && (
        <form className="profile__form" onSubmit={save}>
          <section className="profile__hero" aria-label={t('profile.avatar')}>
            <Avatar
              size={160}
              character={draft.character}
              bandana={draft.bandana}
              hex={hex}
              accessory={draft.accessory}
              background={draft.background}
              now={now}
              label={t('profile.avatarLabel', { name: catalog.characters.find((c) => c.id === draft.character)?.label_fr ?? draft.character })}
            />
            <p className="profile__name">{publicName}</p>
            {locked.length > 0 && (
              <div className="profile__preview" role="status">
                <p className="profile__preview-title">
                  <Icon name="lock" size={16} /> {t('profile.notUnlocked')}
                </p>
                {locked.map((c) => (
                  <p key={c.kind}>
                    {t('profile.lockedLine', { label: c.label_fr, title: c.unlock_title_fr })}
                  </p>
                ))}
              </div>
            )}
          </section>

          <section className="card profile__card">
            <label className="profile__field">
              <span className="profile__label">{t('profile.nameLabel')}</span>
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
              <span className="profile__hint">{t('profile.nameHint', { name: profile.display_name })}</span>
            </label>

            <Picker id="character" title={t('profile.character')}>
              {unlockedFirst(catalog.characters).map((c) => (
                <Tile key={c.id} entry={c} selected={draft.character === c.id} onPick={() => pick('character', c.id)}>
                  <span className="tile__character" style={{ '--bandana': hex }}>
                    <Art name={`avatar-${c.id}`} decorative />
                  </span>
                </Tile>
              ))}
            </Picker>

            <Picker id="bandana" title={t('profile.bandana')}>
              {unlockedFirst(catalog.bandanas).map((b) => (
                <Tile key={b.id} entry={b} selected={draft.bandana === b.id} onPick={() => pick('bandana', b.id)}>
                  <span className="tile__swatch" style={{ background: bandanaHex(b.id, catalog.bandanas) }} />
                </Tile>
              ))}
            </Picker>

            <Picker id="accessory" title={t('profile.accessory')}>
              <Tile selected={draft.accessory === null} onPick={() => pick('accessory', null)}>
                <span className="tile__none" />
              </Tile>
              {unlockedFirst(catalog.accessories).map((a) => (
                <Tile key={a.id} entry={a} selected={draft.accessory === a.id} onPick={() => pick('accessory', a.id)}>
                  <Art name={`acc-${a.id}`} className="tile__acc" decorative />
                </Tile>
              ))}
            </Picker>

            <Picker id="background" title={t('profile.background')}>
              {unlockedFirst(catalog.backgrounds).map((b) => (
                <Tile key={b.id} entry={b} selected={draft.background === b.id} onPick={() => pick('background', b.id)}>
                  <ArtImg name={backgroundScene(b.id, now)} viewBox={sceneCrop(backgroundScene(b.id, now))} className="tile__scene" />
                </Tile>
              ))}
            </Picker>

            <div className={`profile__save${changed || locked.length > 0 ? ' profile__save--pending' : ''}`}>
              <Button type="submit" variant="primary" block disabled={busy || locked.length > 0 || !changed}>
                {t(busy ? 'profile.saving' : 'profile.save')}
              </Button>
              <p className="profile__status" aria-live="polite">
                {locked.length > 0 ? t('profile.pickUnlocked') : status}
              </p>
            </div>
          </section>
        </form>
      )}

      {profile && <LanguagePicker setting={languageSetting} onPick={pickLanguage} busy={languageBusy} />}
      {profile && <SessionCapSetting />}
      {profile && <SoundSetting />}

      {achievements && achievements.length > 0 && <Achievements list={achievements} />}

      {nightPlan && (
        <p className="profile__night">
          <span lang="ja" className="profile__night-jp" aria-hidden="true">
            夜
          </span>
          <span>
            {t(nightPlan.on ? 'night.profileOn' : 'night.profileOff')}{' '}
            <a href="#/labo">{t('night.profileLink')}</a>
          </span>
        </p>
      )}

      {/* Required by the voice's terms (VOICEVOX) */}
      <p className="profile__credit">
        {t('common.voice')} VOICEVOX:<span lang="ja">四国めたん</span>
      </p>
    </main>
  )
}
