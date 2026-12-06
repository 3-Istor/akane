import { useEffect, useState } from 'react'
import Banner from '../Banner.jsx'
import { useT } from '../../i18n/index.js'
import { errorMessage } from '../../lib/errors.js'
import { getKanaTable } from '../../lib/kanaApi.js'
import { KanaCard } from './KanaLesson.jsx'

// The table of every kana, row by row, hiragana then katakana: those the learner reads inked, the others pale.
// A kana opens its card (sound, trick or its hiragana). Open to every learner, never a test.
export default function KanaTable() {
  const t = useT()
  const [data, setData] = useState(null)
  const [banner, setBanner] = useState('')
  const [open, setOpen] = useState(null)
  useEffect(() => {
    getKanaTable().then(setData, (e) => setBanner(errorMessage(e)))
  }, [])
  if (banner) return <Banner>{banner}</Banner>
  if (!data) return <p className="muted">{t('kana.loading')}</p>
  const read = new Set(data.read)
  return (
    <div className="kana-table">
      <p className="muted">{t(data.path ? 'kana.tableIntro' : 'kana.offPath')}</p>
      {['hira', 'kata'].map((script) => (
        <section key={script} aria-labelledby={`kana-table-${script}`}>
          <h2 id={`kana-table-${script}`} className="kana-table__title">
            {t(script === 'hira' ? 'kana.hira' : 'kana.kata')}
          </h2>
          {data.lessons
            .filter((l) => l.script === script && l.kind !== 'rule')
            .map((l) => (
              <div key={l.id} className="kana-table__row">
                {l.kana.map((k) => (
                  <button
                    key={k.k}
                    type="button"
                    className={`kana-table__cell${read.has(k.k) ? ' is-read' : ''}`}
                    aria-expanded={open?.k === k.k}
                    onClick={() => setOpen(open?.k === k.k ? null : { ...k, script })}
                  >
                    <span lang="ja">{k.k}</span>
                    <span className="kana-table__r">{k.r}</span>
                    {read.has(k.k) && <span className="visually-hidden"> ({t('kana.read')})</span>}
                  </button>
                ))}
              </div>
            ))}
        </section>
      ))}
      {open && (
        <div className="kana-table__sheet" role="region" aria-live="polite">
          <KanaCard k={open} script={open.script} />
        </div>
      )}
    </div>
  )
}
