// One item of Écrire, le parcours (docs/superpowers/specs/2026-12-06-ecrire-parcours-design.md): a kanji alone, a word,
// an expression or a sentence as GET /api/writing/today, /kanji and /expressions give them, written step by step
// (Exercise) under the prompt of its kind. Shared by the day's writing slot of the session and the writing screens.
import { useMemo } from 'react'
import Kana from '../Kana.jsx'
import SpeakerButton from '../SpeakerButton.jsx'
import StrokePlayer from '../kanji/StrokePlayer.jsx'
import Exercise from './Exercise.jsx'
import '../kanji/Kanji.css'
import './Writing.css'
import { addTexts, getLanguage, useT } from '../../i18n/index.js'
import ecrire from '../../i18n/ecrire.js'
import { wordUrl } from '../../lib/audio.js'

addTexts(ecrire)

// The exercise each kind is recorded as (POST /api/writing/attempts, events).
export const exerciseOf = (item) => (item.kind === 'sentence' ? 'copy' : 'dictation')

// The target Exercise writes: `round` tells two passes of one item apart (an item written again at the end).
export function targetOf(item, round = 0) {
  return {
    key: `${item.key}:${round}`,
    itemKey: item.key,
    kind: item.kind,
    stage: item.stage,
    intervals: item.intervals,
    mode: item.kind === 'sentence' ? 'copy' : 'dictation',
    text: item.text,
    tokens: item.tokens,
  }
}

// A word of the learner's with the kanji hidden behind an empty square (drawn in CSS: the fonts carry no box glyph).
function Hidden({ jp, char }) {
  const t = useT()
  return (
    <span lang="ja" className="writing-path__hidden">
      {[...jp].map((c, i) =>
        c === char ? <span key={i} className="writing-path__blank" role="img" aria-label={t('ecrire.kanji.blank')} lang={getLanguage()} /> : c,
      )}
    </span>
  )
}

// KANJIDIC's kun readings mark the okurigana with a dot and prefixes or suffixes with a dash: あ.げる, あま-.
const kunOf = (kun) => [...new Set(kun.map((r) => r.replaceAll('.', '').replaceAll('-', '')))].slice(0, 3).join('、')

function KanjiPrompt({ item, step, done }) {
  const t = useT()
  const k = item.kanji
  const show = step === 'trace' || done
  return (
    <section className="card writing-prompt writing-path" aria-live="polite">
      <p className="writing-prompt__step">{t('ecrire.kanji.label')}</p>
      <p className="writing-prompt__meaning">{k.meaning}</p>
      {show && k.strokes?.length > 0 && (
        <div className="writing-path__strokes">
          <StrokePlayer key={`${k.char}:${step}`} char={k.char} strokes={k.strokes} size={104} />
        </div>
      )}
      {(k.on.length > 0 || k.kun.length > 0) && (
        <p className="writing-path__readings">
          {k.on.length > 0 && (
            <span>
              <span className="writing-path__tag">{t('ecrire.kanji.on')}</span> <span lang="ja">{k.on.join('、')}</span>
            </span>
          )}
          {k.kun.length > 0 && (
            <span>
              <span className="writing-path__tag">{t('ecrire.kanji.kun')}</span> <span lang="ja">{kunOf(k.kun)}</span>
            </span>
          )}
        </p>
      )}
      {k.example && (
        <p className="writing-path__word">
          <span className="muted">{t('ecrire.kanji.inWord')} : </span>
          {show ? <span lang="ja">{k.example.jp}</span> : <Hidden jp={k.example.jp} char={k.char} />}{' '}
          <span lang="ja" className="muted">
            {k.example.reading}
          </span>{' '}
          · {k.example.meaning}
        </p>
      )}
      <p className="muted">{t(step === 'trace' ? 'ecrire.kanji.trace' : 'ecrire.kanji.recall')}</p>
    </section>
  )
}

function WordPrompt({ item }) {
  const t = useT()
  const kanaOk = item.tokens.some((tok) => tok.accept_kana)
  return (
    <section className="card writing-prompt" aria-live="polite">
      <div className="writing-prompt__row">
        {item.slug && <SpeakerButton url={wordUrl(item.slug)} label={t('writing.dictation.listen')} size="lg" />}
        <p className="writing-prompt__meaning">{item.meaning}</p>
      </div>
      <p className="muted">{t(kanaOk ? 'writing.dictation.kanaOk' : 'writing.dictation.write')}</p>
    </section>
  )
}

function ExpressionPrompt({ item, step, done }) {
  const t = useT()
  const x = item.expression
  // The note and the example hold the expression: shown while tracing and once answered, never while recalling.
  const show = step === 'trace' || done
  const kanaOk = item.tokens.some((tok) => tok.accept_kana)
  return (
    <section className="card writing-prompt writing-path" aria-live="polite">
      <p className="writing-prompt__step">{t(x.kind === 'mimetic' ? 'ecrire.expression.mimetic' : 'ecrire.expression.phrase')}</p>
      <p className="writing-prompt__meaning">{item.meaning}</p>
      {show && <p className="writing-path__note">{x.note}</p>}
      {show && (
        <div className="writing-path__example">
          <span className="muted">{t('ecrire.expression.example')}</span>
          <Kana segments={x.example} showFurigana className="writing-path__example-jp" />
          <span className="muted">{x.example_tr}</span>
        </div>
      )}
      <p className="muted">
        {t(step === 'trace' ? 'ecrire.expression.trace' : 'ecrire.expression.recall')}
        {kanaOk && step !== 'trace' ? ` ${t('ecrire.expression.kanaOk')}` : ''}
      </p>
    </section>
  )
}

function SentencePrompt({ item, step }) {
  const t = useT()
  // Without a translation, the sentence's reading in kana is the cue for writing it from memory.
  const cue = item.fr ?? item.tokens.map((tok) => tok.r ?? tok.t).join('')
  return (
    <section className="card writing-prompt" aria-live="polite">
      <p className="writing-prompt__step">{t(step === 'trace' ? 'writing.copy.trace' : 'ecrire.sentence.recall')}</p>
      <p className={item.fr ? 'writing-prompt__meaning' : 'writing-prompt__meaning writing-path__kana'} lang={item.fr ? undefined : 'ja'}>
        {cue}
      </p>
      {item.story_title && <p className="writing-prompt__from">{t('writing.from', { title: item.story_title })}</p>}
    </section>
  )
}

const PROMPTS = { kanji: KanjiPrompt, word: WordPrompt, expression: ExpressionPrompt, sentence: SentencePrompt }

export default function PathItem({ item, round = 0, input, onInput, onNext }) {
  const target = useMemo(() => targetOf(item, round), [item, round])
  const Prompt = PROMPTS[item.kind] ?? WordPrompt
  return (
    <Exercise key={target.key} target={target} exercise={exerciseOf(item)} input={input} onInput={onInput} onNext={onNext}>
      {(step, done) => <Prompt item={item} step={step} done={done} />}
    </Exercise>
  )
}
