import { useEffect, useRef, useState } from 'react'
import { getMapDistrict } from '../../api.js'
import { useT } from '../../i18n/index.js'
import { errorMessage } from '../../lib/errors.js'
import { formatDay } from '../../lib/stats.js'
import { ArtImg } from '../Art.jsx'
import Button from '../Button.jsx'
import ListenWord from '../ListenWord.jsx'

const TABS = ['R', 'A', 'L', 'f', 'E', 'U']
const AVATARS = new Set(['tsuru', 'obaachan', 'saru', 'ken', 'kuma', 'kon', 'mike', 'shika', 'kero', 'yuki', 'gensan'])

function Resident({ id }) {
  // An image, always still (ArtImg): an avatar that blinks would repaint the zoomed map under the sheet at every frame.
  if (AVATARS.has(id)) return <ArtImg name={id === 'kon' ? 'kon-a' : `avatar-${id}`} className="qsheet__avatar" />
  // Suzu, the shrine's bell, cracked since last autumn.
  return (
    <span className="qsheet__avatar qsheet__avatar--suzu" aria-hidden="true">
      <svg viewBox="0 0 40 48">
        <path d="M20 2v8" stroke="#0f1830" strokeWidth="2.4" />
        <circle cx="20" cy="27" r="15" fill="#e9c24f" stroke="#0f1830" strokeWidth="2.4" />
        <path d="M8 30h24" stroke="#b8861a" strokeWidth="2" />
        <circle cx="20" cy="36" r="2.6" fill="#0f1830" />
        <path d="M18 13l4 6l-3 4l2 4" fill="none" stroke="#0f1830" strokeWidth="1.6" />
      </svg>
    </span>
  )
}

function Ring({ ring, t }) {
  // States are exclusive (services/map.py): the beads add up to the ring's words.
  const parts = [
    ['R', ring.R],
    ['A', ring.A],
    ['E', ring.E],
    ['L', ring.L],
    ['f', ring.f],
    ['U', ring.U],
  ]
  return (
    <li className={`qsheet__ring${ring.pale ? ' qsheet__ring--pale' : ''}`}>
      <span className="qsheet__ring-name">
        {t('map.ring', { n: ring.tier })} <span className="muted">· {t(`map.ring.${ring.tier}`)}</span>
      </span>
      <span className="qsheet__beads" aria-label={[
          t('map.label.retained', { n: ring.R, total: ring.total }),
          t('map.label.anchored', { n: ring.A }),
          t('map.label.learning', { n: ring.L }),
          ring.f ? t('map.label.fragile', { n: ring.f }) : null,
          ring.E ? t('map.label.faded', { n: ring.E }) : null,
        ]
          .filter(Boolean)
          .join(', ')}>
        {parts.flatMap(([k, n]) => Array.from({ length: n }, (_, i) => <span key={`${k}${i}`} className={`qsheet__bead qsheet__bead--${k}`} />))}
      </span>
    </li>
  )
}

function Word({ w }) {
  return (
    <li className="qsheet__word">
      <a href={`#/bilan/mot/${encodeURIComponent(w.slug)}`}>
        <span lang="ja" className="qsheet__word-jp">
          {w.jp}
        </span>
        {w.reading !== w.jp && (
          <span lang="ja" className="qsheet__word-reading">
            {w.reading}
          </span>
        )}
        <span className="qsheet__word-fr">{w.meaning_fr}</span>
      </a>
    </li>
  )
}

// The sheet of a district: its resident, its numbers, its rings, the word of the day, a curiosity, its words by
// state and one action (quartiers.md, section 5).
export default function DistrictSheet({ summary, onClose, onAction }) {
  const t = useT()
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [tab, setTab] = useState(null)
  const [meaning, setMeaning] = useState(false)
  const [gloss, setGloss] = useState(false)
  const panel = useRef(null)

  useEffect(() => {
    let ignore = false
    getMapDistrict(summary.id)
      .then((d) => !ignore && setData(d))
      .catch((e) => !ignore && setError(errorMessage(e)))
    return () => {
      ignore = true
    }
  }, [summary.id])

  useEffect(() => {
    panel.current?.focus()
    const onKey = (e) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  const d = data ?? summary
  const c = d.counts
  const words = data?.words
  const shownTab = tab ?? TABS.find((k) => words?.[k]?.length) ?? 'R'
  const wod = d.word_of_day
  const cur = d.curiosity
  const action = d.action

  return (
    <div className="qsheet">
      <div className="qsheet__scrim" onClick={onClose} aria-hidden="true" />
      <div ref={panel} tabIndex={-1} className="qsheet__panel" role="dialog" aria-modal="true" aria-labelledby="qsheet-title">
        <div className="qsheet__bar">
          <Resident id={d.resident} />
          <div className="qsheet__names">
            <h2 id="qsheet-title" className="qsheet__title">
              <ruby lang="ja">
                {d.name_jp}
                <rt>{d.name_reading}</rt>
              </ruby>{' '}
              <span className="qsheet__fr">{d.name_fr}</span>
            </h2>
            <p className="qsheet__line">
              <span lang="ja">「{d.line_jp}」</span> <span className="muted">{d.line_fr}</span>
            </p>
          </div>
          <button type="button" className="qsheet__close" onClick={onClose} aria-label={t('map.close')}>
            ×
          </button>
        </div>

        <p className="qsheet__counts">
          <strong>{t('map.label.retained', { n: c.R, total: c.total })}</strong>
          {c.A > 0 && <> · {t('map.label.anchored', { n: c.A })}</>}
          {c.L > 0 && <> · {t('map.label.learning', { n: c.L })}</>}
          {c.f > 0 && <> · {t('map.label.fragile', { n: c.f })}</>}
          {c.E > 0 && <> · {t('map.label.faded', { n: c.E })}</>}
        </p>
        <ul className="qsheet__rings">
          {d.tiers.map((r) => (
            <Ring key={r.tier} ring={r} t={t} />
          ))}
        </ul>
        {d.tiers.some((r) => r.pale) && <p className="qsheet__hint">{t('map.ringPale')}</p>}

        {action && (
          <div className="qsheet__action">
            {action.kind === 'revive' && (
              <>
                <Button onClick={() => onAction(action)}>{t('map.action.revive', { n: action.count })}</Button>
                <p className="qsheet__hint">{t('map.action.reviveSub')}</p>
              </>
            )}
            {action.kind === 'discover' && !action.active && (
              <>
                <Button onClick={() => onAction(action)}>{t('map.action.discover')}</Button>
                <p className="qsheet__hint">{t('map.action.discoverSub', { tier: action.tier })}</p>
              </>
            )}
            {action.kind === 'discover' && action.active && (
              <p className="qsheet__hint">
                {t('map.action.discoverActive', { date: formatDay(action.until) })}{' '}
                <button type="button" className="link-action" onClick={() => onAction(action)}>
                  {t('map.action.discoverStop')}
                </button>
              </p>
            )}
            {action.kind === 'memory' && (
              <>
                <Button variant="paper" onClick={() => onAction(action)}>
                  {t('map.action.memory')}
                </Button>
                <p className="qsheet__hint">{t('map.action.memorySub')}</p>
              </>
            )}
          </div>
        )}

        {wod && (
          <section className="qsheet__wod" aria-labelledby="qsheet-wod">
            <h3 id="qsheet-wod" className="qsheet__sub">
              {t('map.wordOfDay')} <span className="muted">· {t(`map.why.${wod.why}`)}</span>
            </h3>
            <div className="qsheet__wod-row">
              <button type="button" className="qsheet__wod-word" onClick={() => setMeaning((m) => !m)} aria-expanded={meaning}>
                <ruby lang="ja">
                  {wod.jp}
                  {wod.reading !== wod.jp && <rt>{wod.reading}</rt>}
                </ruby>
              </button>
              <ListenWord slug={wod.slug} word={wod.jp} />
            </div>
            {meaning ? <p className="qsheet__wod-fr">{wod.meaning_fr}</p> : <p className="qsheet__hint">{t('map.showMeaning')}</p>}
          </section>
        )}

        {cur && (
          <section className="qsheet__cur" aria-labelledby="qsheet-cur">
            <h3 id="qsheet-cur" className="qsheet__sub">
              {t('map.curiosity')}
            </h3>
            <p>{cur.text_fr}</p>
            {cur.jp && (
              <button type="button" className="qsheet__gloss" onClick={() => setGloss((g) => !g)} aria-expanded={gloss}>
                <span lang="ja">{cur.jp}</span>
                {gloss && (
                  <span className="qsheet__gloss-text">
                    <span lang="ja">{cur.reading}</span> · {cur.meaning_fr}
                  </span>
                )}
              </button>
            )}
          </section>
        )}

        {d.alleys?.length > 0 && (
          <ul className="qsheet__alleys">
            {d.alleys.map((a) => (
              <li key={a.id}>
                {t(`map.alley.${a.id}`)} · {t('map.label.retained', { n: a.R, total: a.total })}
              </li>
            ))}
          </ul>
        )}

        <section aria-labelledby="qsheet-words">
          <h3 id="qsheet-words" className="qsheet__sub">
            {t('map.words')}
          </h3>
          {error && <p className="muted">{error}</p>}
          {words && (
            <>
              <div className="qsheet__tabs" role="tablist">
                {TABS.map((k) => (
                  <button
                    key={k}
                    type="button"
                    role="tab"
                    aria-selected={shownTab === k}
                    className={`qsheet__tab${shownTab === k ? ' is-on' : ''}`}
                    onClick={() => setTab(k)}
                  >
                    {t(`map.tab.${k}`)} <span className="qsheet__tab-n">{words[k]?.length ?? 0}</span>
                  </button>
                ))}
              </div>
              {words[shownTab]?.length ? (
                <ul className="qsheet__words" role="tabpanel">
                  {words[shownTab].map((w) => (
                    <Word key={w.slug} w={w} />
                  ))}
                </ul>
              ) : (
                <p className="muted">{t('map.noWords')}</p>
              )}
            </>
          )}
        </section>
      </div>
    </div>
  )
}
