import { useEffect, useState } from 'react'
import { deleteIdea, getIdeas, postIdea, setIdeaStatus, voteIdea } from '../api.js'
import Art from '../components/Art.jsx'
import Avatar from '../components/Avatar.jsx'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import VillageHead from '../components/VillageHead.jsx'
import { useT } from '../i18n/index.js'
import { errorMessage, sessionExpired } from '../lib/errors.js'
import { track } from '../lib/track.js'
import { IDEA_CATEGORIES, IDEA_MAX, IDEA_MOODS, IDEA_STATUSES, ideaScreen, publicName, since } from '../lib/village.js'
import './Village.css'

// A row of chips that behaves as a radio group; touching the chosen one again clears it.
function Chips({ id, label, options, value, onPick }) {
  return (
    <fieldset className="chips">
      <legend className="chips__legend" id={id}>
        {label}
      </legend>
      <div className="chips__row">
        {options.map((o) => (
          <button
            key={o.id}
            type="button"
            className={`chip${value === o.id ? ' chip--on' : ''}`}
            aria-pressed={value === o.id}
            onClick={() => onPick(value === o.id ? null : o.id)}
          >
            {o.emoji && (
              <span className="chip__emoji" aria-hidden="true">
                {o.emoji}
              </span>
            )}
            {o.label}
          </button>
        ))}
      </div>
    </fieldset>
  )
}

function Idea({ idea, admin, onChange, onRemove, onError }) {
  const t = useT()
  const [busy, setBusy] = useState(false)
  const [confirming, setConfirming] = useState(false)
  const mood = IDEA_MOODS.find((m) => m.id === idea.mood)

  const run = async (fn) => {
    if (busy) return
    setBusy(true)
    try {
      await fn()
    } catch (error) {
      onError(error)
    } finally {
      setBusy(false)
    }
  }
  const vote = () => run(async () => onChange(await voteIdea(idea.id, !idea.voted)))
  const status = (value) => run(async () => onChange(await setIdeaStatus(idea.id, value)))
  const remove = () => run(async () => (await deleteIdea(idea.id), onRemove(idea.id)))

  return (
    <li className={`card idea idea--${idea.status}`}>
      <div className="idea__top">
        <Avatar size={40} {...idea.author.avatar} />
        <p className="idea__who">
          <span className="idea__name">{idea.mine ? t('ideas.mine') : publicName(idea.author)}</span>
          <span className="idea__when">{since(idea.created_at)}</span>
        </p>
        <span className={`idea__status idea__status--${idea.status}`}>{t(`ideas.status.${idea.status}`)}</span>
      </div>
      <p className="idea__body">
        {mood && (
          <span className="idea__mood" role="img" aria-label={t(`ideas.mood.${mood.id}`)}>
            {mood.emoji}{' '}
          </span>
        )}
        {idea.body}
      </p>
      <div className="idea__foot">
        {idea.category && <span className="idea__tag">{t(`ideas.category.${idea.category}`)}</span>}
        {idea.screen && <span className="idea__tag idea__tag--soft">{t('ideas.from', { screen: idea.screen })}</span>}
        <span className="idea__spacer" />
        {idea.mine ? (
          <span className="idea__votes">+{idea.votes}</span>
        ) : (
          <button
            type="button"
            className={`idea__vote${idea.voted ? ' idea__vote--on' : ''}`}
            aria-pressed={idea.voted}
            aria-label={t('ideas.voteLabel', { n: idea.votes })}
            onClick={vote}
            disabled={busy}
          >
            +1 <span className="idea__vote-n">{idea.votes}</span>
          </button>
        )}
      </div>
      {(admin || idea.can_delete) && (
        <div className="idea__admin">
          {admin && (
            <label className="idea__select">
              <span>{t('ideas.setStatus')}</span>
              <select value={idea.status} onChange={(e) => status(e.target.value)} disabled={busy}>
                {IDEA_STATUSES.map((s) => (
                  <option key={s} value={s}>
                    {t(`ideas.status.${s}`)}
                  </option>
                ))}
              </select>
            </label>
          )}
          {idea.can_delete && (
            <button
              type="button"
              className={`msg__delete${confirming ? ' msg__delete--confirm' : ''}`}
              onClick={() => (confirming ? remove() : setConfirming(true))}
              onBlur={() => setConfirming(false)}
              disabled={busy}
            >
              {t(confirming ? 'ideas.deleteConfirm' : 'ideas.delete')}
            </button>
          )}
        </div>
      )}
    </li>
  )
}

export default function Ideas() {
  const t = useT()
  const [data, setData] = useState(null)
  const [banner, setBanner] = useState('')
  const [status, setStatus] = useState('')
  const [draft, setDraft] = useState({ body: '', category: null, mood: null })
  const [busy, setBusy] = useState(false)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let ignore = false
    getIdeas()
      .then((d) => !ignore && (setData(d), setBanner('')))
      .catch((error) => !ignore && setBanner(errorMessage(error)))
    return () => {
      ignore = true
    }
  }, [attempt])

  const replace = (idea) => setData((d) => ({ ...d, ideas: d.ideas.map((i) => (i.id === idea.id ? idea : i)) }))
  const drop = (id) => setData((d) => ({ ...d, ideas: d.ideas.filter((i) => i.id !== id) }))

  const submit = async (event) => {
    event.preventDefault()
    const body = draft.body.trim()
    if (!body || busy) return
    setBusy(true)
    setStatus('')
    try {
      const idea = await postIdea({
        body,
        ...(draft.category ? { category: draft.category } : {}),
        ...(draft.mood ? { mood: draft.mood } : {}),
        screen: ideaScreen(),
      })
      setData((d) => ({ ...(d ?? { is_admin: false }), ideas: [idea, ...(d?.ideas ?? [])] }))
      setDraft({ body: '', category: null, mood: null })
      setBanner('')
      setStatus(t('ideas.sent'))
      track('idea_post', { props: { category: draft.category ?? 'none' } })
    } catch (error) {
      setBanner(error?.status === 429 ? t('ideas.tooMany') : errorMessage(error))
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="village ideas">
      <VillageHead active="ideas" />

      <Banner
        action={
          banner === sessionExpired() ? (
            <Button variant="paper" size="sm" onClick={() => window.location.reload()}>
              {t('common.reload')}
            </Button>
          ) : banner && !data ? (
            <Button variant="paper" size="sm" onClick={() => setAttempt((n) => n + 1)}>
              {t('common.retry')}
            </Button>
          ) : null
        }
      >
        {banner}
      </Banner>

      <form className="card idea-form" onSubmit={submit}>
        <div className="idea-form__head">
          <Art name="kon-a" className="idea-form__kon" decorative />
          <div>
            <h2 className="idea-form__title">
              <span lang="ja" aria-hidden="true">意見箱</span> {t('ideas.title')}
            </h2>
            <p className="idea-form__intro">{t('ideas.intro')}</p>
          </div>
        </div>
        <label className="idea-form__field">
          <span className="profile__label">{t('ideas.label')}</span>
          <textarea
            className="idea-form__text"
            rows={4}
            maxLength={IDEA_MAX}
            value={draft.body}
            placeholder={t('ideas.placeholder')}
            onChange={(e) => {
              setStatus('')
              setDraft((d) => ({ ...d, body: e.target.value }))
            }}
          />
        </label>
        <Chips
          id="idea-category"
          label={t('ideas.category')}
          options={IDEA_CATEGORIES.map((c) => ({ id: c, label: t(`ideas.category.${c}`) }))}
          value={draft.category}
          onPick={(category) => setDraft((d) => ({ ...d, category }))}
        />
        <Chips
          id="idea-mood"
          label={t('ideas.mood')}
          options={IDEA_MOODS.map((m) => ({ id: m.id, emoji: m.emoji, label: t(`ideas.mood.${m.id}`) }))}
          value={draft.mood}
          onPick={(mood) => setDraft((d) => ({ ...d, mood }))}
        />
        <Button type="submit" variant="primary" block disabled={busy || !draft.body.trim()}>
          {t('ideas.send')}
        </Button>
        <p className="idea-form__status" aria-live="polite">
          {status}
        </p>
      </form>

      <section className="village__section" aria-labelledby="ideas-list">
        <h2 id="ideas-list" className="village__heading">
          {t('ideas.list')}
        </h2>
        {!data && !banner && <p className="muted">{t('ideas.loading')}</p>}
        {data && data.ideas.length === 0 && <p className="muted">{t('ideas.empty')}</p>}
        {data && data.ideas.length > 0 && (
          <ul className="ideas__list">
            {data.ideas.map((idea) => (
              <Idea
                key={idea.id}
                idea={idea}
                admin={data.is_admin}
                onChange={replace}
                onRemove={drop}
                onError={(error) => setBanner(errorMessage(error))}
              />
            ))}
          </ul>
        )}
      </section>
    </main>
  )
}
