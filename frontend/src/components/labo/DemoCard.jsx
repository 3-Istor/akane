import { useT } from '../../i18n/index.js'

// A small reading card for the demos, drawn like the real ones: the word on the front,
// its reading and meaning on the back. `tone`: null | 'golden'.
export default function DemoCard({ word, reading, meaning, back = false, tone = null, children }) {
  const t = useT()
  const classes = ['demo-card', back && 'demo-card--back', tone && `demo-card--${tone}`].filter(Boolean).join(' ')
  return (
    <div className={classes}>
      <span className="demo-card__label">
        <span className="demo-card__chip">{t('card.readingChip')}</span>
        {t('demo.cardLabel')}
      </span>
      <p className="demo-card__word" lang="ja">
        {word}
      </p>
      {back ? (
        <>
          <p className="demo-card__reading" lang="ja">
            {reading}
          </p>
          <p className="demo-card__meaning">{meaning}</p>
        </>
      ) : (
        <p className="demo-card__question">{t('card.howRead')}</p>
      )}
      {children}
    </div>
  )
}
