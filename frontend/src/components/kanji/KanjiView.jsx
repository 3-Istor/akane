import { useCallback, useEffect, useState } from 'react'
import { getKanji } from '../../api.js'
import { useT } from '../../i18n/index.js'
import { errorMessage } from '../../lib/errors.js'
import { familyCount, uniqueKun } from '../../lib/kanji.js'
import { track } from '../../lib/track.js'
import Art from '../Art.jsx'
import Icon from '../Icon.jsx'
import ListenWord, { useWordIndex } from '../ListenWord.jsx'
import { useAudioState } from '../SpeakerButton.jsx'
import { playSequence, playSpoken, stop, wordUrl } from '../../lib/audio.js'
import { ChoiceMark, ChoiceVerdict, choiceClass, choiceState } from '../Choice.jsx'
import { sfx, sfxVerdict } from '../../lib/sfx.js'
import { KanjiOrigin } from '../origins/Origin.jsx'
import Credits from './Credits.jsx'
import StrokePlayer from './StrokePlayer.jsx'
import TracePad from './TracePad.jsx'
import './Kanji.css'

// 'は.れる' -> は and its okurigana れる, drawn lighter.
function Kun({ value }) {
  const [stem, tail] = value.replace(/^-|-$/g, '').split('.')
  return (
    <span className="kanji-kun" lang="ja">
      {stem}
      {tail && <span className="kanji-kun__tail">{tail}</span>}
    </span>
  )
}

// Kon asks the reading of a new kanji whose sound family is already known: a guess, then the answer.
function Guess({ guess, on, onAnswer }) {
  const t = useT()
  const [choice, setChoice] = useState(undefined) // undefined: not answered; null: "I don't know"
  const answered = choice !== undefined
  const answer = (value) => {
    if (answered) return
    setChoice(value)
    if (value === null) sfx('tap')
    else sfxVerdict(on.includes(value))
    onAnswer(value)
  }
  const ok = choice != null && on.includes(choice)
  const familyRead = choice != null && !ok && choice === guess.reading
  return (
    <section className="kanji-guess" aria-labelledby="kanji-guess-title">
      <Art name={choice === undefined ? 'kon-a' : ok ? 'kon-correct' : 'kon-again'} className="kanji-guess__kon" decorative />
      <div className="kanji-guess__body">
        <h3 id="kanji-guess-title" className="kanji-guess__ask">
          {t('kanji.guess.ask')}
        </h3>
        <p className="kanji-guess__clue">
          {t('kanji.guess.clue', { known: guess.known.join('、'), family: guess.family })}
        </p>
        <div className="kanji-guess__choices" role="group" aria-labelledby="kanji-guess-title">
          {guess.choices.map((c) => {
            const state = choiceState({ answered, chosen: c === choice, right: on.includes(c) })
            return (
              <button
                key={c}
                type="button"
                className={`kanji-guess__choice ${choiceClass(state)}`}
                lang="ja"
                aria-disabled={answered ? true : undefined}
                onClick={() => answer(c)}
              >
                {c}
                <ChoiceMark state={state} />
              </button>
            )
          })}
          {!answered && (
            <button type="button" className="kanji-ctl kanji-ctl--quiet" onClick={() => answer(null)}>
              {t('kanji.guess.skip')}
            </button>
          )}
        </div>
        <ChoiceVerdict right={choice == null ? null : ok} answer={on.join('、')} className="kanji-guess__result">
          {ok
            ? t('kanji.guess.right', { reading: on.join('、') })
            : t(familyRead ? 'kanji.guess.exception' : 'kanji.guess.answer', { reading: on.join('、') })}
        </ChoiceVerdict>
        {choice === null && (
          <p className="kanji-guess__result" role="status">
            {t('kanji.guess.answer', { reading: on.join('、') })}
          </p>
        )}
      </div>
    </section>
  )
}

function Components({ items, onOpen }) {
  const t = useT()
  const [open, setOpen] = useState(null)
  if (!items.length) return <p className="kanji-note">{t('kanji.atomic')}</p>
  const shown = items.find((c) => c.char === open)
  return (
    <>
      <ul className="kanji-parts">
        {items.map((c, i) => (
          <li key={c.char} className="kanji-parts__item">
            {i > 0 && (
              <span className="kanji-parts__plus" aria-hidden="true">
                +
              </span>
            )}
            <button
              type="button"
              className={`kanji-chip${c.phonetic ? ' kanji-chip--sound' : ''}${open === c.char ? ' kanji-chip--open' : ''}`}
              aria-expanded={open === c.char}
              onClick={() => setOpen(open === c.char ? null : c.char)}
            >
              <span className="kanji-chip__char" lang="ja">
                {c.char}
              </span>
              <span className="kanji-chip__meaning">{c.meaning}</span>
              {c.phonetic && <span className="kanji-chip__badge">{t('kanji.soundBadge')}</span>}
            </button>
          </li>
        ))}
      </ul>
      {shown && (
        <p className="kanji-part-detail">
          <span lang="ja">{shown.char}</span>
          {shown.original && (
            <>
              {' '}
              {t('kanji.variantOf')} <span lang="ja">{shown.original}</span>
            </>
          )}
          {' : '}
          {shown.meaning}. {shown.phonetic ? t('kanji.givesSound') : t('kanji.givesMeaning')}
          {shown.page && (
            <>
              {' '}
              <button type="button" className="kanji-link" onClick={() => onOpen(shown.page)}>
                {t('kanji.seePage')}
              </button>
            </>
          )}
          {shown.lesson && (
            <>
              {' '}
              <a className="kanji-link" href={`#/atelier/${encodeURIComponent(shown.char)}`}>
                {t('kanji.atelierLink')}
              </a>
            </>
          )}
        </p>
      )}
    </>
  )
}

// A member shows its main reading: the one the family is counted on (聞 shows ブン in the family of 門).
const shownReading = (member) => member.on[0] ?? ''

function Family({ family, current, onOpen }) {
  const t = useT()
  const { same, near, other, total } = familyCount(family)
  const steady = (same + near) / total >= 0.75
  return (
    <section className="kanji-family">
      <h3 className="kanji-family__title">
        {t(family.role === 'head' ? 'kanji.family.head' : 'kanji.family.member', {
          char: family.phonetic,
          meaning: family.phonetic_meaning,
        })}
      </h3>
      <p className="kanji-family__count">
        <strong>{t('kanji.family.same', { n: same, total })}</strong>{' '}
        <span lang="ja" className="kanji-family__reading">
          {family.reading}
        </span>
        {near > 0 && (
          <>
            {', '}
            {t('kanji.family.near', { n: near })}{' '}
            <span lang="ja">{family.near_readings.join('、')}</span>
          </>
        )}
        {other > 0 && <>{', '}{t('kanji.family.other', { n: other })}</>}.
      </p>
      <ul className="kanji-family__members">
        {family.members.map((m) => {
          const label = `${m.char}, ${m.on.join(', ')}, ${m.meaning}`
          const body = (
            <>
              <span className="kanji-member__char" lang="ja">
                {m.char}
              </span>
              <span className="kanji-member__on" lang="ja">
                {shownReading(m)}
              </span>
              {m.met && <span className="kanji-member__met" aria-hidden="true" />}
            </>
          )
          const classes = `kanji-member kanji-member--${m.match}${m.char === current ? ' kanji-member--current' : ''}`
          return (
            <li key={m.char}>
              {m.in_akane && m.char !== current ? (
                <button type="button" className={classes} aria-label={t('kanji.openMember', { label })} onClick={() => onOpen(m.char)}>
                  {body}
                </button>
              ) : (
                <span className={classes} aria-label={label} role="img">
                  {body}
                </span>
              )}
            </li>
          )
        })}
      </ul>
      <p className="kanji-note">{t(steady ? 'kanji.family.steady' : 'kanji.family.loose')}</p>
    </section>
  )
}

// "Écouter les mots": the kanji's first words that have their audio (8 at most, the learner's own first), one after
// the other (a bare reading has no audio). A second tap stops them.
const LISTEN_ALL = 8
function ListenAll({ words }) {
  const t = useT()
  const index = useWordIndex()
  const state = useAudioState()
  const urls = words.filter((w) => index?.has(w.slug)).slice(0, LISTEN_ALL).map((w) => wordUrl(w.slug))
  if (urls.length === 0) return null
  const playing = state.status === 'playing' && urls.includes(state.url)
  return (
    <button
      type="button"
      className={`kanji-listen${playing ? ' kanji-listen--playing' : ''}`}
      aria-pressed={playing}
      onClick={() => (playing ? stop() : playSequence(urls, { player: playSpoken }))}
    >
      <Icon name="speaker" size={18} />
      <span>{t(playing ? 'kanji.listenStop' : 'kanji.listenWords', { n: urls.length })}</span>
    </button>
  )
}

// One kanji: big, in ink; its components; Akane's words that use it; its sound families; the stroke
// order and the tracing pad. `onOpen(char)` opens another kanji (a component, a family member).
// `compact` (Labo demo) leaves out the words.
export default function KanjiView({ char, onOpen, compact = false, titleId }) {
  const t = useT()
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [tracing, setTracing] = useState(false)
  const [guessed, setGuessed] = useState(false)

  useEffect(() => {
    let ignore = false
    setData(null)
    setError('')
    setTracing(false)
    setGuessed(false)
    getKanji(char)
      .then((body) => !ignore && setData(body))
      .catch((e) => !ignore && setError(e?.status === 404 ? t('kanji.unknown') : errorMessage(e)))
    return () => {
      ignore = true
    }
  }, [char]) // eslint-disable-line react-hooks/exhaustive-deps

  const onTraced = useCallback(
    ({ strokes, hints }) => track('kanji_trace', { feature: 'kanji', props: { strokes, hints } }),
    [],
  )

  if (error) return <p className="kanji-error" role="alert">{error}</p>
  if (!data) return <p className="kanji-note">{t('kanji.loading')}</p>

  const guess = data.guess && !guessed ? data.guess : null
  const member = data.families.find((f) => f.role === 'member')
  const onGuess = (value) => {
    track('kanji_guess', { feature: 'kanji', props: { ok: value != null && data.on.includes(value), skipped: value == null, family: data.guess.family } })
  }

  return (
    <article className="kanji-view">
      <header className="kanji-hero">
        <div className={`kanji-hero__paper${data.met ? ' kanji-hero__paper--met' : ''}`}>
          <span className="kanji-hero__char" lang="ja" id={titleId}>
            {data.char}
          </span>
        </div>
        <div className="kanji-hero__text">
          <p className="kanji-hero__meaning">{data.meaning}</p>
          <dl className="kanji-readings">
            {data.on.length > 0 && (
              <div>
                <dt>{t('kanji.on')}</dt>
                <dd lang="ja">{guess ? <span className="kanji-readings__hidden">{t('kanji.guess.hidden')}</span> : data.on.join('、')}</dd>
              </div>
            )}
            {data.kun.length > 0 && (
              <div>
                <dt>{t('kanji.kun')}</dt>
                <dd>
                  {uniqueKun(data.kun).slice(0, 4).map((k, i) => (
                    <span key={k}>
                      {i > 0 && '、'}
                      <Kun value={k} />
                    </span>
                  ))}
                </dd>
              </div>
            )}
          </dl>
          <p className="kanji-hero__strokes">{t('kanji.strokes', { n: data.strokes.length })}</p>
          {/* While Kon waits for a guess, the words heard would give the reading away. */}
          {!compact && !guess && <ListenAll words={data.words} />}
        </div>
      </header>

      {data.guess && member && (guess || guessed) && (
        <Guess
          key={data.char}
          guess={{ ...data.guess, reading: member.reading }}
          on={data.on}
          onAnswer={(value) => {
            onGuess(value)
            setGuessed(true)
          }}
        />
      )}

      <section className="kanji-section" aria-labelledby={`parts-${data.char}`}>
        <h2 id={`parts-${data.char}`} className="kanji-section__title">
          {t('kanji.parts')}
        </h2>
        <Components items={data.components} onOpen={onOpen} />
      </section>

      {/* Pourquoi ce kanji ? History from Wiktionary, folded: kept apart from any mnemonic. */}
      <KanjiOrigin origin={data.origin} />

      {!compact && (
        <section className="kanji-section" aria-labelledby={`words-${data.char}`}>
          <h2 id={`words-${data.char}`} className="kanji-section__title">
            {t('kanji.words')}
          </h2>
          <ul className="kanji-words">
            {data.words.map((w) => (
              <li key={w.slug} className={`kanji-word${w.status ? ` kanji-word--${w.status}` : ''}`}>
                <span className="kanji-word__jp" lang="ja">
                  {w.jp}
                </span>
                {/* While Kon waits for a guess, a word's reading would give the answer away. */}
                {!guess && (
                  <span className="kanji-word__reading" lang="ja">
                    {w.reading}
                  </span>
                )}
                <span className="kanji-word__meaning">{w.meaning}</span>
                {w.status && <span className="kanji-word__status">{t(`kanji.status.${w.status}`)}</span>}
                {!guess && <ListenWord slug={w.slug} word={w.jp} className="kanji-word__listen" />}
              </li>
            ))}
          </ul>
        </section>
      )}

      {data.families.length > 0 && !guess && (
        <section className="kanji-section" aria-labelledby={`fam-${data.char}`}>
          <h2 id={`fam-${data.char}`} className="kanji-section__title">
            {t('kanji.families')}
          </h2>
          {data.families.map((f) => (
            <Family key={f.phonetic} family={f} current={data.char} onOpen={onOpen} />
          ))}
        </section>
      )}

      <section className="kanji-section" aria-labelledby={`order-${data.char}`}>
        <h2 id={`order-${data.char}`} className="kanji-section__title">
          {t('kanji.order')}
        </h2>
        <StrokePlayer key={`player-${data.char}`} char={data.char} strokes={data.strokes} />
        {tracing ? (
          <TracePad key={`trace-${data.char}`} char={data.char} strokes={data.strokes} onDone={onTraced} />
        ) : (
          <div className="kanji-trace-offer">
            <button type="button" className="btn btn--paper btn--md btn--block" onClick={() => setTracing(true)}>
              <span>{t('kanji.trace.open')}</span>
              <span className="btn__sub">{t('kanji.trace.openSub')}</span>
            </button>
          </div>
        )}
      </section>

      <Credits />
    </article>
  )
}
