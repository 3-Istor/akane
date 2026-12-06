import { useEffect, useState } from 'react'
import { getWordOrigin, getWordOriginIndex } from '../../api.js'
import { addTexts, useT } from '../../i18n/index.js'
import origins from '../../i18n/origins.js'
import './Origin.css'

addTexts(origins)

// "Pourquoi ce kanji ?" / "Pourquoi ce mot ?": the real history of a sign or a word, written from the English
// Wiktionary (backend/content/kanji/origins.json), folded by default. Labelled as history with its source, so it is
// never taken for a mnemonic.

// The texts are adapted from the English Wiktionary: CC BY-SA 4.0, credited with the licence and the page.
const LICENCE = 'https://creativecommons.org/licenses/by-sa/4.0/'

function Credit({ src }) {
  const t = useT()
  return (
    <p className="origin__credit">
      {t('origins.credit')}{' ('}
      <a href={LICENCE} target="_blank" rel="noopener noreferrer license">
        CC BY-SA 4.0
      </a>
      {'), via kaikki.org · '}
      <a href={src} target="_blank" rel="noopener noreferrer">
        {t('origins.source')}
      </a>
    </p>
  )
}

function Fold({ title, onOpen, children, className = '' }) {
  return (
    <details
      className={`origin ${className}`.trim()}
      onToggle={(e) => {
        if (e.currentTarget.open) onOpen?.()
      }}
    >
      <summary className="origin__summary">
        <span className="origin__title">{title}</span>
      </summary>
      <div className="origin__body">{children}</div>
    </details>
  )
}

function Kicker({ word = false }) {
  const t = useT()
  return (
    <p className="origin__kicker">
      <span className="origin__badge">{t('origins.history')}</span> {t(word ? 'origins.notMnemonicWord' : 'origins.notMnemonic')}
    </p>
  )
}

// On a kanji page and in the kanji sheet: `origin` comes with GET /api/kanji/<char> (null: nothing sure to tell).
export function KanjiOrigin({ origin }) {
  const t = useT()
  if (!origin) return null
  return (
    <Fold title={t('origins.whyKanji')}>
      <Kicker />
      <p className="origin__type">{t(`origins.type.${origin.type}`)}</p>
      {origin.parts.length > 0 && (
        <ul className="origin__parts">
          {origin.parts.map((p, i) => (
            <li
              key={`${p.char}-${i}`}
              className={`origin__part origin__part--${p.role}`}
              aria-label={t('origins.partAria', { char: p.char, meaning: p.meaning, role: t(`origins.role.${p.role}`) })}
            >
              <span lang="ja" className="origin__part-char" aria-hidden="true">
                {p.char}
              </span>
              <span className="origin__part-meaning" aria-hidden="true">
                {p.meaning}
              </span>
              <span className="origin__part-role" aria-hidden="true">
                {t(`origins.role.${p.role}`)}
              </span>
            </li>
          ))}
        </ul>
      )}
      <p className="origin__text">{origin.text}</p>
      {origin.variant && <p className="origin__note">{t('origins.variant', { char: origin.variant })}</p>}
      <Credit src={origin.src} />
    </Fold>
  )
}

// The slugs of the words with an explanation, asked once per visit (null while it comes, or when it failed).
export function useWordOrigins() {
  const [slugs, setSlugs] = useState(null)
  useEffect(() => {
    let ignore = false
    getWordOriginIndex()
      .then((body) => !ignore && setSlugs(new Set(body.words)))
      .catch(() => {})
    return () => {
      ignore = true
    }
  }, [])
  return slugs
}

// On a card's back, in a story's gloss and on Mon bilan's word page: drawn only when the word has an explanation,
// fetched when the fold is opened.
export function WordOrigin({ slug, className = '' }) {
  const t = useT()
  const slugs = useWordOrigins()
  const [data, setData] = useState(null)
  const [failed, setFailed] = useState(false)
  useEffect(() => {
    setData(null)
    setFailed(false)
  }, [slug])
  if (!slug || !slugs?.has(slug)) return null
  const load = () => {
    if (data) return
    setFailed(false)
    getWordOrigin(slug)
      .then(setData)
      .catch(() => setFailed(true))
  }
  return (
    <Fold key={slug} title={t('origins.whyWord')} onOpen={load} className={className}>
      <Kicker word />
      {data ? (
        <>
          {data.literal && <p className="origin__literal">{t('origins.literal', { literal: data.literal })}</p>}
          <p className="origin__text">{data.text}</p>
          <Credit src={data.src} />
        </>
      ) : (
        <p className="origin__note" role="status">
          {failed ? t('origins.failed') : t('origins.loading')}
        </p>
      )}
    </Fold>
  )
}
