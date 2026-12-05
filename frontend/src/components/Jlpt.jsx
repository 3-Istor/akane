// Pieces of the JLPT screens: the path of seals, an estimate with its range, one question.
import Art from './Art.jsx'
import { ChoiceMark, choiceClass, choiceState } from './Choice.jsx'
import { sfx } from '../lib/sfx.js'
import Seal from './Seal.jsx'
import { useT } from '../i18n/index.js'
import {
  ALL_SECTIONS,
  bandRange,
  cutPercent,
  formatHalves,
  parisDay,
  PATH,
  pathStatus,
  plusMinusLevels,
  SECTION_SEAL,
  statusParts,
  stemParts,
} from '../lib/jlpt.js'
import { formatDay } from '../lib/stats.js'
import './Jlpt.css'

const levelName = (t, code) => t(`jlpt.level.${code}`)

// "N5 solide, N4 en cours"
export function summaryText(t, estimate) {
  return statusParts(estimate)
    .map((p) => `${p.level} ${t(`jlpt.status.${p.status}`)}`)
    .join(', ')
}

// Four stone steps climbing to N2, each with its seal; Kon waits on the last step reached.
export function JlptPath({ estimate }) {
  const t = useT()
  const steps = pathStatus(estimate)
  // Before any estimate (or before N5), Kon waits at the foot of the first step.
  const konAt = estimate?.reached && estimate.reached !== 'pre_n5' ? estimate.reached : 'N5'
  return (
    <ol className="jlpt-path" aria-label={t('jlpt.pathLabel')}>
      {steps.map(({ level, status }, i) => (
        <li
          key={level}
          className={`jlpt-path__step jlpt-path__step--${status}${konAt === level && !estimate?.reached ? ' jlpt-path__step--foot' : ''}`} style={{ '--step': i }}>
          {konAt === level && <Art name="kon-a" className="jlpt-path__kon" decorative />}
          <Seal
            kanji={level}
            size="sm"
            locked={status === 'not_yet' || status === 'unmeasured'}
            className={`jlpt-path__seal${status === 'in_progress' ? ' seal--gold' : ''}`}
          />
          <span className="jlpt-path__stone" aria-hidden="true" />
          <span className="visually-hidden">{t('jlpt.stepLabel', { level, status: t(`jlpt.status.${status}`) })}</span>
        </li>
      ))}
    </ol>
  )
}

// The band N5 -> N2 with the 90 % range shaded and the estimate's point.
function Band({ estimate }) {
  const t = useT()
  const range = bandRange(estimate)
  if (!range) return null
  return (
    <div
      className="jlpt-band"
      role="img"
      aria-label={t('jlpt.bandLabel', {
        at: levelName(t, estimate.reached),
        low: levelName(t, estimate.low),
        high: levelName(t, estimate.high),
      })}
    >
      <div className="jlpt-band__track">
        <div className="jlpt-band__range" style={{ left: `${range.from}%`, width: `${Math.max(2, range.to - range.from)}%` }} />
        <div className="jlpt-band__point" style={{ left: `${range.at}%` }} />
        {PATH.map((level) => (
          <span key={level} className="jlpt-band__cut" style={{ left: `${cutPercent(level)}%` }} />
        ))}
      </div>
      <div className="jlpt-band__labels" aria-hidden="true">
        {PATH.map((level) => (
          <span key={level} style={{ left: `${cutPercent(level)}%` }}>
            {level}
          </span>
        ))}
      </div>
    </div>
  )
}

function RangeLine({ estimate }) {
  const t = useT()
  const low = levelName(t, estimate.low)
  const high = levelName(t, estimate.high)
  const pm = plusMinusLevels(estimate)
  return (
    <p className="jlpt-estimate__range">
      {estimate.low === estimate.high ? t('jlpt.rangeOne', { low }) : t('jlpt.range', { low, high })}
      {' · '}
      {t('jlpt.plusMinus', { n: pm, levels: formatHalves(pm) })}
      {' · '}
      {t('jlpt.questions', { n: estimate.n })}
    </p>
  )
}

function SectionRow({ section, estimate }) {
  const t = useT()
  const listening = section === 'listening'
  let text
  if (listening) text = t('jlpt.listeningUntested')
  else if (!estimate) text = t('jlpt.tooFew')
  else text = summaryText(t, estimate)
  return (
    <li className={`jlpt-section${listening || !estimate ? ' jlpt-section--quiet' : ''}`}>
      <Seal kanji={SECTION_SEAL[section]} size="sm" locked={listening || !estimate} />
      <span className="jlpt-section__text">
        <span className="jlpt-section__name">{t(`jlpt.section.${section}`)}</span>
        <span className="jlpt-section__status">{text}</span>
        {listening && <span className="jlpt-section__note">{t('jlpt.listeningDrillOnly')}</span>}
      </span>
    </li>
  )
}

// The whole estimate: summary, band, range, sections, and what it is not.
export function JlptEstimate({ result, finishedAt, titleId }) {
  const t = useT()
  const overall = result?.overall
  if (!overall) return null
  const day = finishedAt ? parisDay(finishedAt) : null
  return (
    <div className="jlpt-estimate">
      <p className="jlpt-estimate__summary" id={titleId}>
        {summaryText(t, overall)}
      </p>
      <Band estimate={overall} />
      <RangeLine estimate={overall} />
      {day && <p className="jlpt-estimate__date">{t('jlpt.on', { date: formatDay(day) })}</p>}
      {overall.beyond && <p className="jlpt-estimate__note">{t('jlpt.beyond')}</p>}
      <h3 className="jlpt-estimate__sub">{t('jlpt.sectionsTitle')}</h3>
      <ul className="jlpt-sections">
        {ALL_SECTIONS.map((s) => (
          <SectionRow key={s} section={s} estimate={result.sections?.[s] ?? null} />
        ))}
      </ul>
      <p className="jlpt-estimate__caveat">{t('jlpt.caveat')}</p>
    </div>
  )
}

function Stem({ item }) {
  const t = useT()
  return (
    <p className="jq__stem" lang="ja">
      {stemParts(item.stem, item.target).map((part, i) => {
        if (part.kind === 'target') return <u key={i} className="jq__target">{part.text}</u>
        if (part.kind === 'blank') return <span key={i} className="jq__blank" role="img" aria-label={t('jlpt.blank')} />
        if (part.kind === 'star') return <span key={i} className="jq__blank jq__blank--star">★</span>
        if (part.kind === 'gap') return <span key={i} className="jq__gap">（　　）</span>
        return <span key={i}>{part.text}</span>
      })}
    </p>
  )
}

// One question. selected: the chosen index or null; reveal: {answer, choice} once corrected.
// heard: a listening item, whose instruction the listening panel above already gives: only its question here.
export function JlptQuestion({ item, selected, onSelect, reveal = null, disabled = false, headingId, heard = false }) {
  const t = useT()
  return (
    <>
      <section className="card jq" aria-labelledby={headingId}>
        <p className="jq__ask" id={headingId}>
          {heard ? t('jlpt.listen.choose') : t(`jlpt.ask.${item.type}`)}
        </p>
        {item.passage && (
          <div className="jq__passage" lang="ja">
            {item.passage.split('\n').map((line, i) => (
              <p key={i}>{line}</p>
            ))}
          </div>
        )}
        {item.question && (
          <p className="jq__question" lang="ja">
            {item.question}
          </p>
        )}
        {item.stem && <Stem item={item} />}
      </section>
      <div className="jq__options" role="radiogroup" aria-label={t('jlpt.optionsLabel')}>
        {item.options.map((text, i) => {
          const state = choiceState({ answered: Boolean(reveal), chosen: reveal?.choice === i, right: reveal?.answer === i })
          const cls = ['jq__opt', choiceClass(state), selected === i && !reveal && 'jq__opt--on'].filter(Boolean).join(' ')
          return (
            <button
              key={i}
              type="button"
              role="radio"
              aria-checked={selected === i}
              className={cls}
              disabled={disabled || !!reveal}
              onClick={() => {
                if (selected !== i) sfx('tap')
                onSelect(i)
              }}
            >
              <span className="jq__num" aria-hidden="true">
                {i + 1}
              </span>
              <span className="jq__text" lang="ja">
                {text}
              </span>
              <ChoiceMark state={state} />
            </button>
          )
        })}
      </div>
    </>
  )
}
