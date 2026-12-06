import { useEffect, useState } from 'react'
import { getMe, getNews, markNewsSeen, updateSettings } from '../api.js'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import Icon from '../components/Icon.jsx'
import { ScreenHead } from '../components/Screen.jsx'
import { addTexts, getLanguage, useT } from '../i18n/index.js'
import texts from '../i18n/news.js'
import { errorMessage } from '../lib/errors.js'
import { firstVisit } from '../lib/motion.js'
import { settleLevelOffer } from '../lib/kanaApi.js'
import { actionFor, byVersion, forgetHomeCount, formatNewsDay, patchKeptHomeMe } from '../lib/news.js'
import { parsePath } from '../router.js'
import './News.css'

addTexts(texts)

// Les nouveautés (#/nouveautes, under Moi): what changes in Akane, version by version, each entry with a way to try
// it, a Labo switch when it is a test, and an offer when the account allows it. Opening the screen marks every entry
// seen on the server (POST /api/news/seen), so Home's line and Moi's count go away on every device; the entries new to
// the learner keep their mark for this visit. Design: docs/superpowers/specs/2026-12-06-nouveautes-design.md.

const routeName = (href) => parsePath(href).name
const routeExists = (href) => routeName(href) !== 'notFound'

function LabSwitch({ id, on, busy, failed, onChange }) {
  const t = useT()
  const labelId = `news-switch-${id}`
  return (
    <div className="news__switch">
      <span id={labelId} className="news__switch-label">
        {t('news.switch')}
      </span>
      <button
        type="button"
        role="switch"
        aria-checked={on}
        aria-labelledby={labelId}
        className={`news__toggle${on ? ' news__toggle--on' : ''}`}
        disabled={busy}
        onClick={() => onChange(!on)}
      >
        <span className="news__track" aria-hidden="true" />
        <span className="news__state">{t(on ? 'news.switchOn' : 'news.switchOff')}</span>
      </button>
      {failed && (
        <p className="news__failed" role="status">
          {t('news.switchFailed')}
        </p>
      )}
    </div>
  )
}

export function Entry({ entry, me, flag, onFlag, onAction, acting }) {
  const t = useT()
  const action = actionFor(entry, me, routeName)
  const link = entry.link && routeExists(entry.link) ? entry.link : null
  return (
    <article className={`card news__entry news__entry--${entry.kind}`} aria-labelledby={`news-${entry.id}`}>
      <p className="news__meta">
        <span className={`news__chip news__chip--${entry.kind}`}>{t(`news.kind.${entry.kind}`)}</span>
        {entry.new && <span className="news__new">{t('news.new')}</span>}
      </p>
      <h3 id={`news-${entry.id}`} className="news__title">
        {entry.title_fr}
      </h3>
      <p className="news__text">{entry.text_fr}</p>
      {(link || action) && (
        <div className="news__actions">
          {link && (
            <a href={link} className="news__try" data-vt={`news-${entry.id}`}>
              {t('news.try')}
              <Icon name="chevron-right" size={18} />
            </a>
          )}
          {action && (
            <button
              type="button"
              className="news__try news__try--offer"
              disabled={acting}
              onClick={() => onAction?.(entry.action)}
            >
              {t(action.label)}
              <Icon name="chevron-right" size={18} />
            </button>
          )}
        </div>
      )}
      {entry.labo && flag && <LabSwitch id={entry.id} {...flag} onChange={(on) => onFlag(entry.labo, on)} />}
    </article>
  )
}

export default function News() {
  const t = useT()
  const [news, setNews] = useState(null)
  const [me, setMe] = useState(null)
  const [banner, setBanner] = useState('')
  const [attempt, setAttempt] = useState(0)
  const [pending, setPending] = useState({}) // flag id -> {busy, failed}
  const [stagger] = useState(() => firstVisit('news'))

  useEffect(() => {
    let ignore = false
    getNews()
      .then((data) => {
        if (ignore) return
        setNews(data)
        setBanner('')
        // Seen once shown: the marks stay for this visit, the counts go away everywhere.
        if (data.unseen > 0) {
          markNewsSeen()
            .then(() => forgetHomeCount())
            .catch(() => {})
        }
      })
      .catch((error) => !ignore && setBanner(errorMessage(error)))
    getMe()
      .then((data) => !ignore && setMe(data))
      .catch(() => {})
    return () => {
      ignore = true
    }
  }, [attempt])

  const onFlag = async (id, on) => {
    setPending((p) => ({ ...p, [id]: { busy: true, failed: false } }))
    try {
      const data = await updateSettings({ flags: { [id]: on } })
      setMe(data)
      setPending((p) => ({ ...p, [id]: { busy: false, failed: false } }))
    } catch {
      setPending((p) => ({ ...p, [id]: { busy: false, failed: true } }))
    }
  }

  // level_offer: answered as Home's card answers it; the offer leaves this screen and Home's kept answer at once.
  const [acting, setActing] = useState(false)
  const onAction = async (id) => {
    if (id !== 'level_offer' || acting) return
    setActing(true)
    await settleLevelOffer('accept', () => {
      patchKeptHomeMe({ level_offer: false })
      setMe((m) => (m ? { ...m, level_offer: false } : m))
    })
    setActing(false)
  }

  const flagOf = (id) => (me?.flags && id in me.flags ? { on: me.flags[id] === true, ...(pending[id] ?? {}) } : null)
  const lang = getLanguage()
  const blocks = byVersion(news?.entries)

  return (
    <main className="news">
      <ScreenHead jp="新" title={t('news.title')} back="#/moi" backLabel={t('me.back')} />
      <p className="news__intro">{t('news.intro')}</p>

      <Banner
        action={
          <Button variant="paper" size="sm" onClick={() => setAttempt((n) => n + 1)}>
            {t('common.retry')}
          </Button>
        }
      >
        {banner}
      </Banner>

      {!news && !banner && <p className="muted">{t('news.loading')}</p>}
      {news && blocks.length === 0 && <p className="muted">{t('news.empty')}</p>}

      <div className={`news__list${stagger ? ' stagger' : ''}`}>
        {blocks.map((block, i) => (
          <section key={block.version} className="news__version" style={{ '--i': i }} aria-labelledby={`news-v-${i}`}>
            <h2 id={`news-v-${i}`} className="news__version-head">
              <span>{t('news.version', { version: block.version })}</span>
              <span className="news__version-day">{formatNewsDay(block.date, lang)}</span>
            </h2>
            {block.entries.map((entry) => (
              <Entry
                key={entry.id}
                entry={entry}
                me={me}
                flag={entry.labo ? flagOf(entry.labo) : null}
                onFlag={onFlag}
                onAction={onAction}
                acting={acting}
              />
            ))}
          </section>
        ))}
      </div>
    </main>
  )
}
