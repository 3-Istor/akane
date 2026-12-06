import { useEffect, useRef, useState } from 'react'
import Button from '../Button.jsx'
import { useT } from '../../i18n/index.js'
import { toRomaji } from '../../lib/romaji.js'
import KanaSound from './KanaSound.jsx'

// A trick's **sound keyword** in bold.
export function Trick({ text }) {
  return (
    <>
      {text.split('**').map((part, i) => (i % 2 ? <strong key={i}>{part}</strong> : part))}
    </>
  )
}

// One kana taught: the kana big on its paper card, its sound (and the file when there is one), the trick ("Astuce",
// a picture-and-sound sentence for a hiragana), or for a katakana its hiragana beside it and what tells them apart.
export function KanaCard({ k, script }) {
  const t = useT()
  return (
    <figure className={`kana-card kana-card--${script}`}>
      <div className="kana-card__face">
        <span className="kana-card__kana" lang="ja">
          {k.k}
        </span>
        {k.pair && (
          <span className="kana-card__pair" lang="ja" aria-label={t('kana.pairWith', { pair: k.pair })}>
            {k.pair}
          </span>
        )}
      </div>
      <figcaption className="kana-card__caption">
        <span className="kana-card__sound">{t('kana.sound', { r: k.r })}</span>
        <KanaSound id={k.audio} k={k.k} />
      </figcaption>
      {k.trick && (
        <p className="kana-card__trick">
          <span className="kana-card__tag">{t('kana.trick')}</span> <Trick text={k.trick} />
        </p>
      )}
      {k.note && <p className="kana-card__note">{k.note}</p>}
    </figure>
  )
}

// A new row: its rule (dakuten, yōon, small っ...) then each kana one by one, then "À toi".
export default function KanaLesson({ lesson, onDone }) {
  const t = useT()
  const [i, setI] = useState(0)
  const head = useRef(null)
  useEffect(() => {
    head.current?.focus({ preventScroll: true })
  }, [i])
  const rule = lesson.kind === 'rule'
  const kana = lesson.kana
  const last = rule || i >= kana.length - 1
  return (
    <section className="kana-lesson" aria-labelledby="kana-lesson-title">
      <p className="kana-lesson__kicker">{t('kana.newRow')}</p>
      <h2 id="kana-lesson-title" className="kana-lesson__title" lang="ja" tabIndex={-1} ref={head}>
        {rule ? kana[0].k : kana.map((k) => k.k).join(' ')}
      </h2>
      {lesson.note && (i === 0 || rule) && <p className="kana-lesson__note">{lesson.note}</p>}
      {rule ? (
        <ul className="kana-lesson__examples">
          {kana[0].examples.map((jp) => (
            <li key={jp}>
              <span lang="ja">{jp}</span> <span className="kana-lesson__latn">{toRomaji(jp)}</span>
            </li>
          ))}
        </ul>
      ) : (
        <KanaCard key={kana[i].k} k={kana[i]} script={lesson.script} />
      )}
      {last && lesson.words?.length > 0 && (
        <div className="kana-lesson__words">
          <p className="kana-lesson__words-title">{t('kana.words')}</p>
          <ul>
            {lesson.words.map((w) => (
              <li key={w.jp}>
                <span lang="ja">{w.jp}</span> <span className="kana-lesson__latn">{w.r}</span> · {w.meaning}
              </li>
            ))}
          </ul>
        </div>
      )}
      {!rule && kana.length > 1 && (
        <p className="kana-lesson__dots" aria-hidden="true">
          {kana.map((k, n) => (
            <span key={k.k} className={n === i ? 'is-on' : ''} />
          ))}
        </p>
      )}
      <Button variant="primary" block onClick={() => (last ? onDone() : setI((n) => n + 1))}>
        {t(last ? 'kana.ready' : 'kana.next')}
      </Button>
    </section>
  )
}
