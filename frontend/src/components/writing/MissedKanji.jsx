import { useEffect, useState } from 'react'
import { getMe, getWritingMisses } from '../../api.js'
import { useT } from '../../i18n/index.js'
import { flagsOf } from '../../lib/labo.js'

// The `writing` switch of the Labo (on by default, and while /api/me is on its way).
export function useWritingFlag() {
  const [on, setOn] = useState(true)
  useEffect(() => {
    let ignore = false
    getMe()
      .then((me) => !ignore && setOn(flagsOf(me).writing))
      .catch(() => {})
    return () => {
      ignore = true
    }
  }, [])
  return on
}

// The learner's own misses (GET /api/writing/misses), or null while loading or when writing is off.
export function useWritingMisses(on = true) {
  const [misses, setMisses] = useState(null)
  useEffect(() => {
    if (!on) return undefined
    let ignore = false
    getWritingMisses()
      .then((body) => !ignore && setMisses(body))
      .catch(() => {})
    return () => {
      ignore = true
    }
  }, [on])
  return on ? misses : null
}

export const practiseHref = (chars) => `#/ecrire/dictee?kanji=${encodeURIComponent(chars.slice(0, 10).join(','))}`

// "Les kanji que je rate": the kanji written wrong at least twice and not yet right three times in a row.
// Each opens its page (stroke order and the tracing pad); the button dictates words that contain them.
export default function MissedKanji({ misses, className = '', empty = true }) {
  const t = useT()
  const list = misses?.kanji ?? []
  if (!misses || (!list.length && !empty)) return null
  return (
    <section className={`card missed-kanji ${className}`.trim()} aria-labelledby="missed-kanji-title">
      <h2 id="missed-kanji-title" className="missed-kanji__title">
        {t('writing.missed.title')}
      </h2>
      {list.length ? (
        <>
          <ul className="missed-kanji__list">
            {list.map((k) => (
              <li key={k.char}>
                <a
                  href={`#/kanji/${encodeURIComponent(k.char)}?from=writing`}
                  className="missed-kanji__tile"
                  aria-label={t('writing.missed.aria', { char: k.char, meaning: k.meaning ?? '', n: k.misses })}
                >
                  <span lang="ja" className="missed-kanji__char">
                    {k.char}
                  </span>
                  <span className="missed-kanji__count">{t('writing.missed.count', { n: k.misses })}</span>
                </a>
              </li>
            ))}
          </ul>
          <p className="muted missed-kanji__hint">{t('writing.missed.hint')}</p>
          <a className="btn btn--primary btn--md btn--block" href={practiseHref(list.map((k) => k.char))}>
            <span>{t('writing.missed.practise')}</span>
          </a>
        </>
      ) : (
        <p className="muted">{t('writing.missed.none')}</p>
      )}
      {misses.kana?.length > 0 && (
        <p className="muted missed-kanji__kana">
          {t('writing.missed.kana')}{' '}
          <span lang="ja">{misses.kana.map((k) => k.char).join(' ')}</span>
        </p>
      )}
    </section>
  )
}
