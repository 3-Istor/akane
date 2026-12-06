import { useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { request } from '../../api.js'
import texts from '../../i18n/calendrier.js'
import { addTexts, getLanguage, useT } from '../../i18n/index.js'
import Icon from '../Icon.jsx'
import ListenWord from '../ListenWord.jsx'
import './CalendarSheet.css'

addTexts(texts)

const FOCUSABLE = 'a[href], button:not([disabled]), [tabindex]:not([tabindex="-1"])'

const dayName = (iso) =>
  new Intl.DateTimeFormat(getLanguage() === 'en' ? 'en-GB' : 'fr-FR', { day: 'numeric', month: 'long', timeZone: 'UTC' })
    .format(new Date(`${iso}T12:00:00Z`))
    .replace(/^1 /, getLanguage() === 'en' ? '1 ' : '1er ')

// "Du 1er au 7 juillet", "Du 28 décembre au 7 janvier": the month once when both days share it.
export function span(start, end) {
  const a = dayName(start)
  return { start: start.slice(0, 7) === end.slice(0, 7) ? a.split(' ')[0] : a, end: dayName(end) }
}

// Le calendrier d'Akane, the "?" sheet: what a festival is, how it is lived, two or three facts, its words (with a 🔊
// when Akane has their audio) and the sources; or, for the almanac line, the sekki and kō of the day and what they are.
// Texts written for Akane from the sources listed (backend/content/calendrier.json, GET /api/calendar/{key}). A sheet
// over Home: the page underneath is inert while it is open, Escape or the close button gives the focus back.
export default function CalendarSheet({ entry, today = null, onClose }) {
  const t = useT()
  const [sheet, setSheet] = useState(null)
  const [failed, setFailed] = useState(false)
  const rootRef = useRef(null)
  const panelRef = useRef(null)
  const closeRef = useRef(null)
  const back = useRef(typeof document !== 'undefined' ? document.activeElement : null)

  useEffect(() => {
    let ignore = false
    request('GET', `/calendar/${encodeURIComponent(entry)}`)
      .then((data) => !ignore && setSheet(data))
      .catch(() => !ignore && setFailed(true))
    return () => {
      ignore = true
    }
  }, [entry])

  useEffect(() => {
    const previous = back.current
    const made = [...document.body.children].filter((el) => el !== rootRef.current && !el.inert)
    made.forEach((el) => {
      el.inert = true
    })
    closeRef.current?.focus()
    return () => {
      made.forEach((el) => {
        el.inert = false
      })
      if (previous?.isConnected) previous.focus({ preventScroll: true })
    }
  }, [])

  const onKeyDown = (e) => {
    e.stopPropagation()
    if (e.key === 'Escape') onClose()
    if (e.key !== 'Tab') return
    const items = [...(panelRef.current?.querySelectorAll(FOCUSABLE) ?? [])]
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

  const name = sheet?.name ?? ''
  // The day's sekki and kō under every sheet: a festival's too, since the almanac line then shows the festival.
  const day = sheet?.sekki && sheet?.ko ? sheet : today
  return createPortal(
    <div ref={rootRef} className="cal-sheet" onKeyDown={onKeyDown}>
      <div className="cal-sheet__scrim" onClick={onClose} aria-hidden="true" />
      <div ref={panelRef} className="cal-sheet__panel" role="dialog" aria-modal="true" aria-label={t('calsheet.label', { name })}>
        <div className="cal-sheet__bar">
          <span className="cal-sheet__seal" lang="ja" aria-hidden="true">
            暦
          </span>
          <button ref={closeRef} type="button" className="cal-sheet__close" aria-label={t('calsheet.close')} onClick={onClose}>
            <Icon name="close" size={22} />
          </button>
        </div>
        {!sheet && <p className="cal-sheet__wait" role="status">{failed ? t('calsheet.error') : t('calsheet.loading')}</p>}
        {sheet && (
          <article className="cal-sheet__body">
            <header className="cal-sheet__head">
              <h2 className="cal-sheet__jp" lang="ja">
                <ruby>
                  {sheet.jp}
                  <rt>{sheet.reading}</rt>
                </ruby>
              </h2>
              <p className="cal-sheet__name">{sheet.name}</p>
              {sheet.dates && (
                <p className="cal-sheet__dates">
                  {sheet.dates.start === sheet.dates.end
                    ? t('calsheet.day', { day: dayName(sheet.dates.day) })
                    : t('calsheet.span', span(sheet.dates.start, sheet.dates.end))}
                </p>
              )}
            </header>
            {day?.sekki && day?.ko && (
              <dl className="cal-sheet__today" aria-label={t('calsheet.today')}>
                <div>
                  <dt>{t('calsheet.sekki')}</dt>
                  <dd>
                    <span lang="ja">{day.sekki.jp}</span> <span lang="ja" className="cal-sheet__reading">{day.sekki.reading}</span> · {day.sekki.name}
                  </dd>
                </div>
                <div>
                  <dt>{t('calsheet.ko')}</dt>
                  <dd>
                    <span lang="ja">{day.ko.jp}</span> <span lang="ja" className="cal-sheet__reading">{day.ko.reading}</span> · {day.ko.name} (
                    {t('calsheet.koSpan', span(day.ko.start, day.ko.end))})
                  </dd>
                </div>
              </dl>
            )}
            <p className="cal-sheet__what">{sheet.what}</p>
            <h3 className="cal-sheet__h">{t(sheet.kind === 'almanac' ? 'calsheet.howAlmanac' : 'calsheet.how')}</h3>
            <p>{sheet.how}</p>
            <h3 className="cal-sheet__h">{t('calsheet.facts')}</h3>
            <ul className="cal-sheet__facts">
              {sheet.facts.map((fact) => (
                <li key={fact}>{fact}</li>
              ))}
            </ul>
            <h3 className="cal-sheet__h">{t('calsheet.words')}</h3>
            <ul className="cal-sheet__words">
              {sheet.words.map((w) => (
                <li key={w.jp}>
                  <span lang="ja" className="cal-sheet__word">
                    <ruby>
                      {w.jp}
                      <rt>{w.reading}</rt>
                    </ruby>
                  </span>
                  <span className="cal-sheet__meaning">{w.meaning}</span>
                  <ListenWord slug={w.slug} word={w.jp} />
                </li>
              ))}
            </ul>
            <h3 className="cal-sheet__h">{t('calsheet.sources')}</h3>
            <ul className="cal-sheet__sources">
              {sheet.sources.map((s) => (
                <li key={s.url}>
                  <a href={s.url} target="_blank" rel="noopener noreferrer">
                    {s.label}
                  </a>
                </li>
              ))}
            </ul>
          </article>
        )}
      </div>
    </div>,
    document.body,
  )
}
