import { forwardRef, useEffect } from 'react'
import { bind, unbind } from 'wanakana'
import Button from '../components/Button.jsx'
import { ChoiceMark } from '../components/Choice.jsx'
import MidDot from '../components/MidDot.jsx'
import SpeakerButton from '../components/SpeakerButton.jsx'
import ListenWord from '../components/ListenWord.jsx'
import { KanjiButtons } from '../components/kanji/KanjiSheet.jsx'
import { Romaji as RomajiHint } from '../components/debut/Lazy.jsx'
import { WordOrigin } from '../components/origins/LazyOrigin.jsx'
import { exampleUrl } from '../lib/audio.js'
import { splitExample } from '../lib/example.js'
import { useT } from '../i18n/index.js'
import { kanjiIn } from '../lib/kanji.js'
import { isGolden, verdictLabel } from '../lib/review.js'
import './ReviewCard.css'

// Big word sizes down with its length so it never overflows a 375px card.
function wordSize(jp) {
  const len = [...(jp ?? '')].length || 1
  return `${Math.max(36, Math.min(80, Math.floor(250 / len)))}px`
}

function Example({ item }) {
  const t = useT()
  const parts = splitExample(item.example_jp, item.jp)
  if (parts.length === 0) return null
  return (
    <div className="review-card__example">
      <div className="review-card__example-row">
        <p lang="ja" className="review-card__example-jp">
          {parts.map((part, i) =>
            part.hit ? (
              <span key={i} className="review-card__hit">
                {part.text}
              </span>
            ) : (
              part.text
            ),
          )}
        </p>
        <SpeakerButton url={exampleUrl(item.slug)} label={t('card.listenExample')} size="sm" />
      </div>
      {item.example_fr && <p className="review-card__example-fr">{item.example_fr}</p>}
    </div>
  )
}

// The reading, big on the back of a reading card.
function readingSize(reading) {
  const len = [...(reading ?? '')].length || 1
  return `${Math.max(30, Math.min(56, Math.floor(220 / len)))}px`
}

// Only words written with kanji have a reading worth peeking at.
export function canPeek(item) {
  return Boolean(item?.reading && item.reading !== item.jp)
}

// The typed reading: romaji turns into hiragana as it is typed (WanaKana). Uncontrolled, as WanaKana
// writes into the field itself; Enter hands the value to onSubmit, with {sure} for Shift + Enter.
const ReadingInput = forwardRef(function ReadingInput({ id, label, onSubmit, describedBy }, ref) {
  useEffect(() => {
    const input = ref.current
    if (!input) return undefined
    bind(input, { IMEMode: 'toHiragana' })
    input.focus({ preventScroll: true })
    return () => unbind(input)
  }, [ref])
  const t = useT()
  const onKeyDown = (event) => {
    if (event.key !== 'Enter' || event.nativeEvent.isComposing) return
    event.preventDefault()
    event.stopPropagation()
    const value = event.currentTarget.value.trim()
    if (value) onSubmit(value, { sure: event.shiftKey })
  }
  return (
    <div className="review-card__type">
      <label htmlFor={id} className="review-card__type-label">
        {label ?? t('card.typeLabel')}
      </label>
      <input
        ref={ref}
        id={id}
        className="review-card__input"
        type="text"
        lang="ja"
        autoComplete="off"
        autoCapitalize="off"
        autoCorrect="off"
        spellCheck={false}
        enterKeyHint="done"
        maxLength={40}
        aria-describedby={describedBy}
        onKeyDown={onKeyDown}
      />
    </div>
  )
})

// Verdict of a typed reading, on the back of a reading card.
function Verdict({ answer }) {
  const t = useT()
  if (!answer?.verdict) return null
  const { verdict, typed, firstTyped } = answer
  return (
    <>
      <p className={`review-card__verdict review-card__verdict--${verdict}`} role="status">
        {verdict !== 'close' && <ChoiceMark state={verdict === 'correct' ? 'ok' : 'ko'} />}
        <strong>{verdictLabel(verdict)}</strong>
        {verdict === 'wrong' && (
          <>
            {' '}
            <span className="visually-hidden">{t('card.youTyped')} </span>
            <del lang="ja" className="review-card__typed">
              {typed}
            </del>
          </>
        )}
        {verdict === 'close' && (
          <>
            {' '}
            <span className="review-card__typed-close">
              {t('card.youTyped')} <span lang="ja">{typed}</span>
            </span>
          </>
        )}
      </p>
      {firstTyped && firstTyped !== typed && (
        <p className="review-card__first-try">
          {t('card.firstTry')}{' '}
          <del lang="ja">{firstTyped}</del>
        </p>
      )}
    </>
  )
}

// The golden error: a wrong reading typed while sure. The back turns gold and says why it matters.
function GoldenNote() {
  const t = useT()
  return (
    <p className="review-card__golden" role="status">
      <span className="review-card__golden-seal" lang="ja" aria-hidden="true">
        金
      </span>
      <span className="review-card__golden-text">
        <strong>{t('card.goldenTitle')}</strong>
        <span><MidDot text={t('card.golden')} /></span>
      </span>
    </p>
  )
}

// A press on Sure or Guessing must not take the focus from the field: on a phone the keyboard would
// close, and could not be reopened by script once the hint check comes back.
const keepFieldFocus = (event) => event.preventDefault()

// Sure or Guessing, under the field when the golden error is on: both judge the typed reading.
function SureChoice({ onChoose, busy, helpId, showHelp }) {
  const t = useT()
  return (
    <div className="review-card__sure" role="group" aria-label={t('card.sureGroup')}>
      <div className="review-card__sure-buttons">
        <Button
          variant="primary"
          className="review-card__sure-btn"
          aria-keyshortcuts="Shift+Enter"
          aria-disabled={busy || undefined}
          onMouseDown={keepFieldFocus}
          onClick={() => onChoose(true)}
        >
          <MidDot text={t('card.sure')} />
        </Button>
        <Button
          variant="paper"
          className="review-card__sure-btn"
          aria-keyshortcuts="Enter"
          aria-disabled={busy || undefined}
          onMouseDown={keepFieldFocus}
          onClick={() => onChoose(false)}
        >
          {t('card.guess')}
        </Button>
      </div>
      {showHelp && (
        <p id={helpId} className="review-card__sure-help">
          {t('card.sureHelp')}
        </p>
      )}
    </div>
  )
}

// One review card, of kind "meaning" or "reading".
// Meaning, front: the word only, and a "Reading" button that shows its reading without turning it.
// Reading, front: the word, "How do you read it?", and the typing field (shown at once on a computer,
// behind "Type" on a phone). Back: reading, meaning, example, and the verdict when the answer was typed.
// The card is the reveal control until it is turned; keys are handled by the session screen. Buttons
// and the field sit next to the card, not inside it, so interactive elements never nest.
// Being tested (Labo): `askSure` puts Sure / Guessing under the field (golden error, onTyped gets
// `confident`), and `hintCode` shows a hint on the front before a second try. `onKanji(char)` (switch `kanji`)
// offers "Voir le kanji" under a turned card.
const ReviewCard = forwardRef(function ReviewCard(
  {
    card,
    revealed,
    onReveal,
    stamped,
    peek,
    onPeek,
    typing,
    onStartTyping,
    onTyped,
    inputRef,
    answer,
    askSure = false,
    hintCode = null,
    checking = false,
    keyboard = false,
    onKanji = null,
  },
  ref,
) {
  const t = useT()
  const { item, is_new: isNew } = card
  const reading = card.kind === 'reading'
  const front = !revealed
  // `pos` comes from the server in the request's language.
  const label = reading
    ? t(isNew ? 'card.newReading' : 'card.review')
    : revealed
      ? [item.pos, isNew ? t('card.new') : null].filter(Boolean).join(' · ')
      : t(isNew ? 'card.newWord' : 'card.review')
  const peekable = front && !reading && canPeek(item)
  const hint = t(reading && typing ? 'card.hintTyping' : 'card.hint')
  const golden = reading && revealed && isGolden(answer)
  const fieldId = `reading-${card.card_id}`
  // Sure or Guessing: the field is read here, as WanaKana owns its value.
  const choose = (confident) => {
    const value = inputRef?.current?.value.trim() ?? ''
    // Still inside the tap: the field keeps (or gets back) the focus, so a second try can be typed at once.
    inputRef?.current?.focus({ preventScroll: true })
    if (!value) return
    onTyped(value, { sure: confident })
  }
  return (
    <div className={`review-card-wrap${reading ? ' review-card-wrap--reading' : ''}`}>
      <div
        ref={ref}
        className={`card review-card${revealed ? ' review-card--revealed' : ''}${golden ? ' review-card--golden' : ''}`}
        role={front ? 'button' : undefined}
        tabIndex={front ? 0 : -1}
        aria-label={
          front
            ? reading
              ? t('card.ariaReading', { jp: item.jp })
              : t('card.ariaMeaning', { word: `${item.jp}${peek && peekable ? `, ${item.reading}` : ''}` })
            : undefined
        }
        onClick={front ? onReveal : undefined}
      >
        {stamped && (
          <div className="review-card__stamp" lang="ja" aria-hidden="true">
            覚
          </div>
        )}
        <span className="review-card__label">
          {reading && <span className="review-card__chip">{t('card.readingChip')}</span>}
          {label}
        </span>
        {peekable && (
          <p className={`review-card__peek${peek ? ' review-card__peek--shown' : ''}`} lang="ja" aria-hidden={!peek}>
            {item.reading}
          </p>
        )}
        <div
          className={`review-card__word${peekable ? ' review-card__word--peekable' : ''}${
            reading && revealed ? ' review-card__word--small' : ''
          }`}
          lang="ja"
          style={reading && revealed ? undefined : { fontSize: wordSize(item.jp) }}
        >
          {item.jp}
        </div>
        {front && reading && <p className="review-card__question">{t('card.howRead')}</p>}
        {front && reading && hintCode && (
          <p className="review-card__hint-box" role="status">
            <strong>{t('card.hintTitle')}</strong> {t(`hint.${hintCode}`)}
          </p>
        )}
        {front ? (
          <p className="review-card__hint">{hint}</p>
        ) : (
          <div className="review-card__back">
            {/* Audio only on the back: heard before the turn, the word would give the answer away. */}
            <div className="review-card__reading-row">
              <p
                className={`review-card__reading${reading ? ' review-card__reading--big' : ''}`}
                lang="ja"
                style={reading ? { fontSize: readingSize(item.reading) } : undefined}
              >
                {item.reading}
              </p>
              <ListenWord slug={item.slug} word={item.jp} size="md" />
            </div>
            {reading && <Verdict answer={answer} />}
            {golden && <GoldenNote />}
            <hr className="review-card__rule" />
            <p className="review-card__meaning">{item.meaning_fr}</p>
            <Example item={item} />
          </div>
        )}
      </div>
      {revealed && onKanji && <KanjiButtons chars={kanjiIn(item.jp)} word={item.jp} onOpen={onKanji} className="review-card__kanji" />}
      {revealed && <WordOrigin slug={item.slug} className="review-card__origin" />}
      {/* Débutants: the rōmaji crutch of the word (its reading once turned), only on le chemin des kana. */}
      <RomajiHint key={`${card.card_id}-${revealed}`} text={revealed ? item.reading : item.jp} className="review-card__romaji" />
      {peekable && (
        <button
          type="button"
          className="review-card__peek-btn"
          aria-pressed={Boolean(peek)}
          aria-keyshortcuts="L"
          onClick={onPeek}
        >
          {t('card.peek')}
        </button>
      )}
      {front && reading && typing && (
        <div className="review-card__answer" aria-busy={checking || undefined}>
          <ReadingInput
            key={card.card_id}
            id={fieldId}
            ref={inputRef}
            label={hintCode ? t('card.secondTry') : undefined}
            describedBy={askSure && keyboard ? `${fieldId}-help` : undefined}
            onSubmit={onTyped}
          />
          {askSure && <SureChoice onChoose={choose} busy={checking} helpId={`${fieldId}-help`} showHelp={keyboard} />}
          {checking && (
            <p className="visually-hidden" role="status">
              {t('card.checking')}
            </p>
          )}
        </div>
      )}
      {front && reading && !typing && (
        <div className="review-card__type-offer">
          <span className="review-card__type-note">{t('card.inYourHead')}</span>
          <button type="button" className="btn btn--paper btn--sm" onClick={onStartTyping}>
            <span>{t('card.type')}</span>
          </button>
        </div>
      )}
    </div>
  )
})

export default ReviewCard
