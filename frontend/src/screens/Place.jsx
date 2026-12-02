import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react'
import { deleteMessage, getPlace, postMessage } from '../api.js'
import Avatar from '../components/Avatar.jsx'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import Icon from '../components/Icon.jsx'
import Sticker from '../components/Sticker.jsx'
import VillageHead from '../components/VillageHead.jsx'
import { useT } from '../i18n/index.js'
import { errorMessage, sessionExpired } from '../lib/errors.js'
import { track } from '../lib/track.js'
import { lastId, MESSAGE_MAX, mergeMessages, POLL_MS, publicName, since, STICKERS } from '../lib/village.js'
import './Village.css'

const nearBottom = () => window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 160
const toBottom = () => window.scrollTo({ top: document.documentElement.scrollHeight })

function Message({ message, first, confirming, onAskDelete, onDelete }) {
  const t = useT()
  const name = message.mine ? t('village.you') : publicName(message.author)
  return (
    <li className={`msg${message.mine ? ' msg--mine' : ''}${first ? ' msg--first' : ''}`}>
      {!message.mine && (
        <span className="msg__avatar" aria-hidden="true">
          {first && <Avatar size={40} {...message.author.avatar} />}
        </span>
      )}
      <div className="msg__col">
        {first && (
          <p className="msg__meta">
            <span className="msg__name">{name}</span> <span className="msg__time">{since(message.created_at)}</span>
          </p>
        )}
        {!first && <span className="visually-hidden">{name}</span>}
        <div className="msg__line">
          {message.sticker && <Sticker id={message.sticker} size={112} className="msg__sticker" />}
          {message.body && <p className="msg__bubble">{message.body}</p>}
          {message.can_delete && (
            <button
              type="button"
              className={`msg__delete msg__delete--icon${confirming ? ' msg__delete--confirm' : ''}`}
              aria-label={confirming ? t('place.deleteConfirm') : t('place.deleteLabel', { name })}
              onClick={() => (confirming ? onDelete(message.id) : onAskDelete(message.id))}
              onBlur={() => confirming && onAskDelete(null)}
            >
              <Icon name="trash" size={15} />
              {confirming && <span>{t('place.deleteConfirm')}</span>}
            </button>
          )}
        </div>
      </div>
    </li>
  )
}

export default function Place() {
  const t = useT()
  const [messages, setMessages] = useState(null)
  const [banner, setBanner] = useState('')
  const [text, setText] = useState('')
  const [tray, setTray] = useState(false)
  const [sending, setSending] = useState(false)
  const [confirmId, setConfirmId] = useState(null)
  const held = useRef([])
  const cursor = useRef(null)
  const polling = useRef(false)
  const stick = useRef(true)
  const field = useRef(null)

  const apply = useCallback((page, scroll) => {
    stick.current = scroll || nearBottom()
    if (page.cursor) cursor.current = page.cursor
    held.current = mergeMessages(held.current, page)
    setMessages(held.current)
  }, [])

  const poll = useCallback(async () => {
    if (polling.current || document.visibilityState !== 'visible' || cursor.current === null) return
    polling.current = true
    try {
      apply(await getPlace(lastId(held.current), cursor.current), false)
    } catch (error) {
      if (error?.status === 401) setBanner(sessionExpired())
    } finally {
      polling.current = false
    }
  }, [apply])

  useEffect(() => {
    let ignore = false
    getPlace(0)
      .then((page) => !ignore && (apply(page, true), setBanner('')))
      .catch((error) => !ignore && setBanner(errorMessage(error)))
    // Asks for news every few seconds while the screen is in view; at once when it comes back.
    const timer = setInterval(poll, POLL_MS)
    const onVisible = () => document.visibilityState === 'visible' && poll()
    document.addEventListener('visibilitychange', onVisible)
    return () => {
      ignore = true
      clearInterval(timer)
      document.removeEventListener('visibilitychange', onVisible)
    }
  }, [apply, poll])

  useLayoutEffect(() => {
    if (messages && stick.current) toBottom()
  }, [messages])

  useEffect(() => {
    if (!tray) return
    const onKey = (e) => e.key === 'Escape' && setTray(false)
    document.addEventListener('keydown', onKey)
    return () => document.removeEventListener('keydown', onKey)
  }, [tray])

  const send = async (payload) => {
    if (sending) return
    setSending(true)
    try {
      const message = await postMessage(payload)
      apply({ messages: [message] }, true)
      setBanner('')
      track('place_post', { props: { sticker: Boolean(payload.sticker) } })
      return true
    } catch (error) {
      if (error?.status === 429) setBanner(t('place.tooFast'))
      else if (error?.status === 422) setBanner(t('place.tooLong'))
      else setBanner(errorMessage(error))
      return false
    } finally {
      setSending(false)
    }
  }

  const submit = async (event) => {
    event.preventDefault()
    const body = text.trim()
    if (!body || body.length > MESSAGE_MAX) return
    if (await send({ body })) {
      setText('')
      field.current?.focus()
    }
  }

  const sendSticker = async (id) => {
    setTray(false)
    await send({ sticker: id })
  }

  const remove = async (id) => {
    setConfirmId(null)
    try {
      await deleteMessage(id)
      apply({ deleted: [id] }, false)
    } catch (error) {
      setBanner(errorMessage(error))
    }
  }

  const left = MESSAGE_MAX - text.length
  return (
    <main className="village place">
      <VillageHead active="place" />
      <p className="village__note">{t('place.intro')}</p>

      <Banner
        action={
          banner === sessionExpired() ? (
            <Button variant="paper" size="sm" onClick={() => window.location.reload()}>
              {t('common.reload')}
            </Button>
          ) : null
        }
      >
        {banner}
      </Banner>

      {messages === null && !banner && <p className="muted">{t('place.loading')}</p>}
      {messages && messages.length === 0 && (
        <div className="place__empty">
          <Sticker id="kon-wave" size={120} decorative />
          <p className="muted">{t('place.empty')}</p>
        </div>
      )}
      {messages && messages.length > 0 && (
        <ol className="place__list" aria-label={t('place.messages')} aria-live="polite" aria-relevant="additions">
          {messages.map((m, i) => (
            <Message
              key={m.id}
              message={m}
              first={i === 0 || messages[i - 1].author.id !== m.author.id}
              confirming={confirmId === m.id}
              onAskDelete={setConfirmId}
              onDelete={remove}
            />
          ))}
        </ol>
      )}

      <div className="composer-spacer" aria-hidden="true" />
      <div className="composer">
        {tray && (
          <div className="tray" role="dialog" aria-label={t('place.stickersTitle')}>
            <ul className="tray__grid">
              {STICKERS.map((id) => (
                <li key={id}>
                  <button type="button" className="tray__btn" onClick={() => sendSticker(id)} disabled={sending}>
                    <Sticker id={id} size={64} />
                  </button>
                </li>
              ))}
            </ul>
          </div>
        )}
        <form className="composer__row" onSubmit={submit}>
          <button
            type="button"
            className={`composer__stickers${tray ? ' composer__stickers--on' : ''}`}
            aria-expanded={tray}
            aria-label={t(tray ? 'place.closeStickers' : 'place.stickers')}
            onClick={() => setTray((v) => !v)}
          >
            {tray ? <Icon name="close" size={22} /> : <Sticker id="kon-wave" size={36} decorative />}
          </button>
          <label className="composer__field">
            <span className="visually-hidden">{t('place.label')}</span>
            <textarea
              ref={field}
              rows={1}
              value={text}
              maxLength={MESSAGE_MAX}
              placeholder={t('place.placeholder')}
              onChange={(e) => setText(e.target.value)}
              onFocus={() => setTray(false)}
            />
          </label>
          <button type="submit" className="composer__send" disabled={sending || !text.trim()} aria-label={t('place.send')}>
            <Icon name="chevron-right" size={22} strokeWidth={3} />
          </button>
        </form>
        {left <= 100 && (
          <p className="composer__left" aria-live="polite">
            {t('place.left', { n: left })}
          </p>
        )}
      </div>
    </main>
  )
}
