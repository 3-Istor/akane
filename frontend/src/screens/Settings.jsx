import { useEffect, useState } from 'react'
import { getMe, request, saveProfile, updateSettings } from '../api.js'
import Banner from '../components/Banner.jsx'
import Icon from '../components/Icon.jsx'
import { MusicPanel } from '../components/MusicControl.jsx'
import { EntryRow, ScreenHead } from '../components/Screen.jsx'
import { toggleSound, useSoundEnabled } from '../components/SoundToggle.jsx'
import SpeedControl from '../components/SpeedControl.jsx'
import { addTexts, getLanguage, setLanguage, useLanguage, useT } from '../i18n/index.js'
import ecrire from '../i18n/ecrire.js'
import { readAutoListen, saveAutoListen } from '../lib/audio.js'
import { profileBody } from '../lib/avatar.js'
import { errorMessage } from '../lib/errors.js'
import { loadProfile } from '../lib/profile.js'
import { readFurigana, saveFurigana } from '../lib/reader.js'
import { clampSetting } from '../lib/review.js'
import { INPUTS, readInput, saveInput } from '../lib/writing.js'
import { MINUTES as WRITING_MINUTES } from '../lib/writingPath.js'
import './Settings.css'

addTexts(ecrire)

// Réglages (Moi › Réglages): every setting of the app on one page, saved where it always was (the account for the
// language, the session and the sounds; the device for the reading, listening and writing habits). The Labo's test
// switches stay on each feature's card, in Expériences, with what it is and why.

// Le monde's two settings (the world's switch on only): its words here, not in i18n/ (the main chunk stays as it is).
const WORLD = {
  fr: {
    title: 'Le monde',
    hidden: 'Voyager discrètement',
    hiddenNote: 'Dans le village, les autres ne te voient pas ; toi, tu les vois.',
    house: 'Ouvrir ma maison aux visites',
    houseNote: "Les voisins voient comment tu l'as arrangée, jamais ton sac, tes quêtes ni tes mots.",
  },
  en: {
    title: 'The world',
    hidden: 'Travel discreetly',
    hiddenNote: "In the village, others don't see you; you still see them.",
    house: 'Open my house to visits',
    houseNote: 'Neighbours see how you arranged it, never your bag, your quests or your words.',
  },
}

// The same calls as monde/api.js, written here so the world's module stays in the world's chunk alone.
const getWorldSettings = () => request('GET', '/monde/settings')
const patchWorldSettings = (body) => request('PATCH', '/monde/settings', body)

function WorldSettings({ onError }) {
  const w = WORLD[getLanguage()] ?? WORLD.fr
  const [world, setWorld] = useState(null)
  const [busy, setBusy] = useState(false)
  useEffect(() => {
    let ignore = false
    getWorldSettings()
      .then((data) => !ignore && setWorld(data))
      .catch(() => {}) // switched off (403): no section
    return () => {
      ignore = true
    }
  }, [])
  if (!world) return null
  const change = async (body) => {
    if (busy) return
    setBusy(true)
    try {
      setWorld(await patchWorldSettings(body))
    } catch (error) {
      onError(errorMessage(error))
    } finally {
      setBusy(false)
    }
  }
  return (
    <Section id="monde" title={w.title}>
      <Switch id="settings-monde-hidden" on={world.hidden} label={w.hidden} note={w.hiddenNote} onChange={(on) => change({ hidden: on })} />
      <Switch id="settings-monde-house" on={world.house_public} label={w.house} note={w.houseNote} onChange={(on) => change({ house_public: on })} />
    </Section>
  )
}

// Maquette UX : le rappel du jour, une notification par jour au plus, à l'heure choisie, seulement si la séance n'est
// pas faite. Les heures où le serveur dort (1 h à 6 h) ne sont pas proposées.
function Reminder() {
  const [on, setOn] = useState(true)
  const [hour, setHour] = useState('07:30')
  const hours = []
  for (let h = 7; h <= 24; h++) for (const m of ['00', '30']) if (!(h === 24 && m === '30')) hours.push(`${String(h % 24).padStart(2, '0')}:${m}`)
  return (
    <Section id="reminder" title="Rappel du jour">
      <Switch id="settings-reminder" on={on} icon="bell" label="Me rappeler ma séance" note="Une notification par jour au plus, seulement si ta séance n'est pas faite. Kon passe une tête, jamais de série à sauver." onChange={setOn} />
      <label className="settings__sub" htmlFor="settings-reminder-hour">
        À quelle heure
      </label>
      <select id="settings-reminder-hour" className="settings__select" value={hour} onChange={(e) => setHour(e.target.value)} disabled={!on}>
        {hours.map((h) => (
          <option key={h} value={h}>
            {h.replace(':', ' h ')}
          </option>
        ))}
      </select>
      <p className="settings__note">De 7 h à minuit : entre 1 h et 6 h, Akane dort.</p>
    </Section>
  )
}

function Section({ id, title, children }) {
  return (
    <section className="card settings__card" aria-labelledby={`settings-${id}`}>
      <h2 id={`settings-${id}`} className="settings__title">
        {title}
      </h2>
      {children}
    </section>
  )
}

// A row of choices, the current one outlined in vermilion (role="radio").
function Choices({ label, labelledBy, options, value, onPick, disabled = false, describedBy }) {
  return (
    <div
      className={`settings-choice settings-choice--${options.length}`}
      role="radiogroup"
      aria-label={label}
      aria-labelledby={labelledBy}
      aria-describedby={describedBy}
    >
      {options.map((o) => (
        <button
          key={String(o.value)}
          type="button"
          role="radio"
          lang={o.lang}
          aria-checked={value === o.value}
          className={`settings-choice__btn${value === o.value ? ' settings-choice__btn--on' : ''}`}
          onClick={() => onPick(o.value)}
          disabled={disabled}
        >
          {o.label}
        </button>
      ))}
    </div>
  )
}

// One on/off switch (role="switch"), its knob sliding with a soft spring.
function Switch({ id, on, label, note, onChange, icon }) {
  return (
    <div className="settings-switch">
      <button
        type="button"
        role="switch"
        aria-checked={on}
        aria-describedby={note ? `${id}-note` : undefined}
        className={`settings-switch__btn${on ? ' settings-switch__btn--on' : ''}`}
        onClick={() => onChange(!on)}
      >
        <span className="settings-switch__track" aria-hidden="true" />
        {icon && <Icon name={icon} size={20} />}
        {label}
      </button>
      {note && (
        <p id={`${id}-note`} className="settings__note">
          {note}
        </p>
      )}
    </div>
  )
}

function Stepper({ id, label, value, min, max, onChange, busy }) {
  const t = useT()
  return (
    <div className="stepper">
      <span id={`${id}-label`} className="stepper__label">
        {label}
      </span>
      <div className="stepper__controls" role="group" aria-labelledby={`${id}-label`}>
        <button type="button" className="stepper__btn" aria-label={t('progress.oneLess', { label })} onClick={() => onChange(value - 1)} disabled={busy || value <= min}>
          −
        </button>
        <output className="stepper__value" aria-live="polite">
          {value}
        </output>
        <button type="button" className="stepper__btn" aria-label={t('progress.oneMore', { label })} onClick={() => onChange(value + 1)} disabled={busy || value >= max}>
          +
        </button>
      </div>
    </div>
  )
}

const LANGUAGES = [
  { value: null, label: 'profile.languageDevice' },
  { value: 'fr', label: 'profile.languageFr', lang: 'fr' },
  { value: 'en', label: 'profile.languageEn', lang: 'en' },
]
const DUE_CAPS = [30, 60, 100, 0]
const PER_DAY = [
  { key: 'new_per_day', label: 'progress.newPerDay', min: 0, max: 30 },
  { key: 'reading_per_day', label: 'progress.readingsPerDay', min: 0, max: 20 },
]

export default function Settings() {
  const t = useT()
  const { setting: language } = useLanguage()
  const sound = useSoundEnabled()
  const [me, setMe] = useState(null)
  const [profile, setProfile] = useState(null)
  const [busy, setBusy] = useState('')
  const [banner, setBanner] = useState('')
  const [furigana, setFurigana] = useState(readFurigana)
  const [autoListen, setAutoListen] = useState(readAutoListen)
  const [input, setInput] = useState(() => readInput())

  useEffect(() => {
    let ignore = false
    getMe()
      .then((data) => !ignore && setMe(data))
      .catch((error) => !ignore && setBanner(errorMessage(error)))
    // The language is saved with the profile (as it always was): without it, the choice still applies on this device.
    loadProfile()
      .then((p) => !ignore && setProfile(p))
      .catch(() => {})
    return () => {
      ignore = true
    }
  }, [])

  const save = async (key, body, apply) => {
    setBusy(key)
    try {
      const saved = await updateSettings(body)
      setMe((m) => ({ ...m, ...(saved && typeof saved === 'object' ? saved : body) }))
      setBanner('')
    } catch (error) {
      apply?.()
      setBanner(errorMessage(error))
    } finally {
      setBusy('')
    }
  }

  const pickLanguage = async (value) => {
    if (value === language) return
    const previous = language
    setLanguage(value)
    if (!profile) return
    setBusy('language')
    try {
      setProfile(await saveProfile({ ...profileBody(profile), language: value }))
      setBanner('')
    } catch (error) {
      setLanguage(previous)
      setBanner(errorMessage(error))
    } finally {
      setBusy('')
    }
  }

  const cap = me ? (me.session_due_cap ?? 60) : null
  const writingMinutes = me ? (me.writing_minutes ?? 15) : null

  return (
    <main className="settings">
      <ScreenHead jp="設定" title={t('settings.title')} back="#/moi" backLabel={t('me.back')} />
      <Banner>{banner}</Banner>

      <Reminder />

      <Section id="language" title={t('profile.language')}>
        <Choices
          labelledBy="settings-language"
          options={LANGUAGES.map((l) => ({ ...l, label: t(l.label) }))}
          value={language}
          onPick={pickLanguage}
          disabled={busy === 'language'}
        />
      </Section>

      <Section id="session" title={t('settings.session')}>
        <h3 id="settings-cap" className="settings__sub">
          {t('profile.cap.title')}
        </h3>
        <Choices
          labelledBy="settings-cap"
          describedBy="settings-cap-note"
          options={DUE_CAPS.map((n) => ({ value: n, label: n ? t('profile.cap.n', { n }) : t('profile.cap.none') }))}
          value={cap}
          onPick={(value) => value !== cap && save('cap', { session_due_cap: value })}
          disabled={busy === 'cap' || cap === null}
        />
        <p id="settings-cap-note" className="settings__note">
          {t('profile.cap.note')}
        </p>
        {PER_DAY.filter((s) => me?.[s.key] != null).map((s) => (
          <Stepper
            key={s.key}
            id={`setting-${s.key}`}
            label={t(s.label)}
            value={clampSetting(me[s.key], s.min, s.max)}
            min={s.min}
            max={s.max}
            busy={busy === s.key}
            onChange={(v) => {
              const next = clampSetting(v, s.min, s.max)
              if (next !== me[s.key]) save(s.key, { [s.key]: next })
            }}
          />
        ))}
        <p className="settings__note">{t('progress.nextSession')}</p>
      </Section>

      <Section id="sound" title={t('settings.sound')}>
        <Switch id="settings-sfx" on={sound} icon={sound ? 'bell' : 'bell-off'} label={t('sfx.switch')} note={t('sfx.note')} onChange={toggleSound} />
        <h3 className="settings__sub">{t('music.title')}</h3>
        <MusicPanel />
      </Section>

      <Section id="decor" title={t('settings.decor')}>
        <Switch
          id="settings-fete-decor"
          on={me?.flags?.fete_decor !== false}
          label={t('calendar.decor')}
          note={t('calendar.decorNote')}
          onChange={(on) => me && save('decor', { flags: { fete_decor: on } })}
        />
      </Section>

      <Section id="reading" title={t('settings.reading')}>
        <Switch
          id="settings-furigana"
          on={furigana}
          label={t('settings.furigana')}
          note={t('settings.furiganaNote')}
          onChange={(on) => {
            setFurigana(on)
            saveFurigana(on)
          }}
        />
        <Switch
          id="settings-auto"
          on={autoListen}
          label={t('session.autoListen')}
          note={t('settings.autoListenNote')}
          onChange={(on) => {
            setAutoListen(on)
            saveAutoListen(on)
          }}
        />
        <h3 className="settings__sub">{t('audio.speed')}</h3>
        <SpeedControl />
      </Section>

      <Section id="writing" title={t('settings.writing')}>
        <h3 id="settings-input" className="settings__sub">
          {t('writing.input.label')}
        </h3>
        <Choices
          labelledBy="settings-input"
          options={INPUTS.map((value) => ({ value, label: t(`writing.input.${value}`) }))}
          value={input}
          onPick={(value) => {
            setInput(value)
            saveInput(value)
          }}
        />
        <h3 id="settings-writing-minutes" className="settings__sub">
          {t('ecrire.settings.minutes')}
        </h3>
        <Choices
          labelledBy="settings-writing-minutes"
          describedBy="settings-writing-minutes-note"
          options={WRITING_MINUTES.map((n) => ({ value: n, label: n ? t('ecrire.settings.n', { n }) : t('ecrire.settings.never') }))}
          value={writingMinutes}
          onPick={(value) => value !== writingMinutes && save('writingMinutes', { writing_minutes: value })}
          disabled={busy === 'writingMinutes' || writingMinutes === null}
        />
        <p id="settings-writing-minutes-note" className="settings__note">
          {t('ecrire.settings.note')}
        </p>
      </Section>

      <WorldSettings onError={setBanner} />

      <h2 className="screen-section">{t('settings.tests')}</h2>
      <EntryRow href="#/moi/experiences" hanko="試" title={t('me.experiences')} sub={t('settings.testsSub')} />

      {/* Required by the voice's terms (VOICEVOX) */}
      <p className="settings__credit">
        {t('common.voice')} VOICEVOX:<span lang="ja">四国めたん</span>
      </p>
    </main>
  )
}
