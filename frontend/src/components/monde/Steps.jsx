// Le monde: the bodies of the bottom sheet, one per kind of step (talk, choose, read, pick, give, listen, build),
// the end of a quest with its gifts and new words, and the bag. Everything here is DOM over the canvas, with
// furigana, a gloss per word and lib/choice.js's look; the server judges every answer (screens/Monde.jsx posts).
import { useEffect, useRef } from 'react'
import { useMondeT as useT } from '../../monde/strings.js'
import { playSpoken } from '../../lib/audio.js'
import { countsOf, objectSrc, units } from '../../monde/quest.js'
import Button from '../Button.jsx'
import { ChoiceMark, ChoiceVerdict, choiceClass } from '../Choice.jsx'
import Icon from '../Icon.jsx'
import Kana from '../Kana.jsx'
import ListenWord from '../ListenWord.jsx'
import MondeLine, { lineText, segsWithName, withName } from './MondeLine.jsx'

export const segText = (seg) => (seg ?? []).map((s) => s.t).join('')

// An object's picture (its drawing, or the furoshiki bundle when it has none or the file fails).
export function ObjectIcon({ item, size = 48, className = '' }) {
  return (
    <img
      src={objectSrc(item)}
      alt=""
      width={size}
      height={size}
      className={`monde-obj ${className}`}
      draggable="false"
      onError={(e) => {
        if (!e.currentTarget.src.endsWith('/furoshiki.svg')) e.currentTarget.src = '/monde/objets/furoshiki.svg'
      }}
    />
  )
}

// The lines a step said, one after the other (the replies under the question).
export function Lines({ lines, name, showTr, prefix, audioIndex }) {
  return (lines ?? []).map((line, i) => <MondeLine key={`${prefix}-${i}`} id={`${prefix}-${i}`} line={line} name={name} showTr={showTr} audioIndex={audioIndex} />)
}

function Verdict({ d, answerText }) {
  const t = useT()
  if (d.right) return <ChoiceVerdict right answer="" />
  if (d.revealed) return <ChoiceVerdict right={false} answer={answerText} />
  return (
    <p className="monde-sheet__again" role="status">
      {d.tried > 0 ? t('monde.again') : ''}
    </p>
  )
}

function NextButton({ onNext }) {
  const t = useT()
  return (
    <div className="monde-sheet__actions">
      <Button variant="primary" onClick={onNext} autoFocus>
        {t('monde.next')}
      </Button>
    </div>
  )
}

// ---------------------------------------------------------------- read: the sign at the crossroads

const ARROW_GLYPH = { n: '↑', s: '↓', e: '→', w: '←', ne: '↗', nw: '↖', se: '↘', sw: '↙' }

export function ReadBody({ d, sign, name, showTr, onAnswer, onNext, audioIndex }) {
  const t = useT()
  const state = (id) => {
    if (d.right) return id === d.right ? 'ok' : 'rest'
    if (d.wrong.includes(id)) return 'ko'
    if (d.revealed === id) return 'answer'
    return null
  }
  const revealed = sign.arrows.find((a) => a.id === d.revealed)
  return (
    <>
      <Lines lines={d.step.prompt} name={name} showTr={showTr} prefix={`p-${d.step.id}`} audioIndex={audioIndex} />
      {d.reply && (
        <div className="monde-reply">
          <Lines lines={d.reply} name={name} showTr={showTr} prefix={`r-${d.tried}`} audioIndex={audioIndex} />
        </div>
      )}
      <p className="monde-sheet__ask" id="monde-ask">
        {t('monde.readAsk')}
      </p>
      <div className="monde-sign" role="group" aria-labelledby="monde-ask">
        <span className="monde-sign__post" aria-hidden="true" />
        {sign.arrows.map((a, i) => {
          const st = state(a.id)
          return (
            <button
              key={a.id}
              type="button"
              className={`${choiceClass(st)} monde-sign__arrow monde-sign__arrow--${a.dir}`}
              onClick={() => onAnswer(a.id)}
              disabled={d.busy || Boolean(d.right) || d.wrong.includes(a.id)}
              autoFocus={i === 0}
            >
              <span className="monde-sign__glyph" aria-hidden="true">
                {ARROW_GLYPH[a.dir]}
              </span>
              <Kana segments={a.seg} className="monde-sign__jp" />
              {showTr && <span className="monde-sign__tr">{a.fr}</span>}
              <ChoiceMark state={st} />
            </button>
          )
        })}
      </div>
      <Verdict d={d} answerText={revealed ? segText(revealed.seg) : ''} />
      {d.right && <NextButton onNext={onNext} />}
    </>
  )
}

// ---------------------------------------------------------------- pick: take objects from a stall

export function PickBody({ d, items, name, showTr, onToggle, onAnswer, onNext, audioIndex }) {
  const t = useT()
  const all = units(d.step.board)
  const chosen = new Set(d.chosen)
  const revealed = d.revealed && typeof d.revealed === 'object' ? d.revealed : null
  const answerText = revealed
    ? Object.entries(revealed)
        .map(([obj, n]) => `${n} × ${segText(items[obj]?.seg)}`)
        .join(', ')
    : ''
  const shownAsAnswer = (u) => revealed && revealed[u.obj] && Number(u.key.split('#')[1]) < revealed[u.obj]
  return (
    <>
      <Lines lines={d.step.prompt} name={name} showTr={showTr} prefix={`p-${d.step.id}`} audioIndex={audioIndex} />
      {d.reply && (
        <div className="monde-reply">
          <Lines lines={d.reply} name={name} showTr={showTr} prefix={`r-${d.tried}`} audioIndex={audioIndex} />
        </div>
      )}
      <p className="monde-sheet__ask" id="monde-ask">
        {t('monde.pickAsk')}
      </p>
      <div className="monde-stall" role="group" aria-labelledby="monde-ask">
        {d.step.board.map(({ obj }) => (
          <div key={obj} className="monde-stall__crate">
            {all
              .filter((u) => u.obj === obj)
              .map((u) => {
                const taken = chosen.has(u.key)
                return (
                  <button
                    key={u.key}
                    type="button"
                    className={`monde-stall__unit${taken ? ' is-taken' : ''}${shownAsAnswer(u) ? ' is-answer' : ''}`}
                    aria-pressed={taken}
                    aria-label={segText(items[obj]?.seg)}
                    onClick={() => onToggle(u.key)}
                    disabled={d.busy || Boolean(d.right)}
                  >
                    <ObjectIcon item={items[obj]} size={40} />
                  </button>
                )
              })}
          </div>
        ))}
      </div>
      <p className="monde-basket" aria-live="polite">
        <span className="monde-basket__label">{t('monde.basket')}</span>
        {d.chosen.length === 0 ? (
          <span className="monde-basket__empty">{t('monde.basketEmpty')}</span>
        ) : (
          Object.entries(countsOf(d.chosen)).map(([obj, n]) => (
            <span key={obj} className="monde-basket__item">
              <ObjectIcon item={items[obj]} size={26} />
              <span lang="ja">× {n}</span>
            </span>
          ))
        )}
      </p>
      <Verdict d={d} answerText={answerText} />
      {d.right ? (
        <NextButton onNext={onNext} />
      ) : (
        <div className="monde-sheet__actions">
          <Button variant="primary" onClick={() => onAnswer(countsOf(d.chosen))} disabled={d.busy || d.chosen.length === 0}>
            {t('monde.pickGo')}
          </Button>
        </div>
      )}
    </>
  )
}

// ---------------------------------------------------------------- give: from the bag to an inhabitant

export function GiveBody({ d, items, inventory, name, showTr, onCount, onAnswer, onNext, audioIndex }) {
  const t = useT()
  const total = Object.values(d.counts).reduce((a, b) => a + b, 0)
  const answerText = d.revealed && typeof d.revealed === 'object' ? Object.entries(d.revealed).map(([obj, n]) => `${n} × ${segText(items[obj]?.seg)}`).join(', ') : ''
  return (
    <>
      <Lines lines={d.step.prompt} name={name} showTr={showTr} prefix={`p-${d.step.id}`} audioIndex={audioIndex} />
      {d.reply && (
        <div className="monde-reply">
          <Lines lines={d.reply} name={name} showTr={showTr} prefix={`r-${d.tried}`} audioIndex={audioIndex} />
        </div>
      )}
      {!d.right && (
        <>
          <p className="monde-sheet__ask" id="monde-ask">
            {t('monde.giveAsk')}
          </p>
          {inventory.length === 0 ? (
            <p className="monde-sheet__note monde-sheet__note--soft">{t('monde.bagEmpty')}</p>
          ) : (
            <ul className="monde-give" aria-labelledby="monde-ask">
              {inventory.map(({ item, n }) => {
                const c = d.counts[item] ?? 0
                const label = segText(items[item]?.seg)
                return (
                  <li key={item} className={`monde-give__row${c ? ' is-chosen' : ''}`}>
                    <ObjectIcon item={items[item]} size={36} />
                    <Kana segments={items[item]?.seg ?? []} className="monde-give__jp" />
                    <span className="monde-give__have">{t('monde.have', { n })}</span>
                    <span className="monde-give__stepper">
                      <button type="button" aria-label={t('monde.less', { name: label })} onClick={() => onCount(item, Math.max(0, c - 1))} disabled={d.busy || c === 0}>
                        −
                      </button>
                      <span aria-live="polite" className="monde-give__n">
                        {c}
                      </span>
                      <button type="button" aria-label={t('monde.more', { name: label })} onClick={() => onCount(item, Math.min(n, c + 1))} disabled={d.busy || c >= n}>
                        +
                      </button>
                    </span>
                  </li>
                )
              })}
            </ul>
          )}
        </>
      )}
      <Verdict d={d} answerText={answerText} />
      {d.right ? (
        <NextButton onNext={onNext} />
      ) : (
        <div className="monde-sheet__actions">
          <Button variant="primary" onClick={() => onAnswer(d.counts)} disabled={d.busy || total === 0}>
            {t('monde.giveGo')}
          </Button>
        </div>
      )}
    </>
  )
}

// ---------------------------------------------------------------- listen: Suzu says a word, touch the object

// Suzu's word: an opaque audio name the server gives (audio/monde/ecoute/<sound>.m4a, listed in the voices' index),
// never the word's slug, which would name the object; without the file, the word written in kana (`whisper`).
export const listenUrl = (step, index) => (step?.sound && index?.has?.(`ecoute/${step.sound}`) ? `/audio/monde/ecoute/${step.sound}.m4a` : null)

export function ListenBody({ d, items, name, showTr, onAnswer, onNext, audioIndex }) {
  const t = useT()
  const url = listenUrl(d.step, audioIndex)
  const audio = Boolean(url)
  const word = d.step.whisper ?? ''
  const played = useRef(false)
  const say = () => url && playSpoken(url)
  useEffect(() => {
    if (audio && !played.current) {
      played.current = true
      say()
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [audio])
  const state = (id) => {
    if (d.right) return id === d.right ? 'ok' : 'rest'
    if (d.wrong.includes(id)) return 'ko'
    if (d.revealed === id) return 'answer'
    return null
  }
  return (
    <>
      <Lines lines={d.step.prompt} name={name} showTr={showTr} prefix={`p-${d.step.id}`} audioIndex={audioIndex} />
      <div className="monde-suzu">
        {audio ? (
          <Button variant="paper" onClick={say}>
            <Icon name="bell" size={18} /> {t('monde.listenAgain')}
          </Button>
        ) : (
          <p className="monde-suzu__written">
            {t('monde.suzuWhispers')} <span lang="ja">{word}</span>
          </p>
        )}
      </div>
      {d.reply && (
        <div className="monde-reply">
          <Lines lines={d.reply} name={name} showTr={showTr} prefix={`r-${d.tried}`} audioIndex={audioIndex} />
        </div>
      )}
      <p className="monde-sheet__ask" id="monde-ask">
        {t('monde.listenAsk')}
      </p>
      <ul className="monde-board" aria-labelledby="monde-ask">
        {d.step.board.map(({ obj }, i) => {
          const st = state(obj)
          return (
            <li key={obj}>
              <button
                type="button"
                className={`${choiceClass(st)} monde-board__obj`}
                onClick={() => onAnswer(obj)}
                disabled={d.busy || Boolean(d.right) || d.wrong.includes(obj)}
                autoFocus={i === 0 && !audio}
                aria-label={d.right ? segText(items[obj]?.seg) : t('monde.objectN', { n: i + 1 })}
              >
                <ObjectIcon item={items[obj]} size={52} />
                {d.right && <Kana segments={items[obj]?.seg ?? []} className="monde-board__jp" />}
                <ChoiceMark state={st} />
              </button>
            </li>
          )
        })}
      </ul>
      <Verdict d={d} answerText={d.revealed ? segText(items[d.revealed]?.seg) : ''} />
      {d.right && <NextButton onNext={onNext} />}
    </>
  )
}

// ---------------------------------------------------------------- build: a sentence from tiles

export function BuildBody({ d, name, showTr, onTile, onUndo, onAnswer, onNext, audioIndex }) {
  const t = useT()
  const used = new Set(d.chosen)
  const text = d.chosen.map((i) => d.step.tiles[i]).join(' ')
  return (
    <>
      <Lines lines={d.step.prompt} name={name} showTr={showTr} prefix={`p-${d.step.id}`} audioIndex={audioIndex} />
      {d.reply && (
        <div className="monde-reply">
          <Lines lines={d.reply} name={name} showTr={showTr} prefix={`r-${d.tried}`} audioIndex={audioIndex} />
        </div>
      )}
      <p className="monde-sheet__ask" id="monde-ask">
        {t('monde.buildAsk')}
      </p>
      <p className={`monde-build__line${d.right ? ' is-right' : ''}`} lang="ja" aria-live="polite">
        {text || <span className="monde-build__placeholder">{t('monde.buildEmpty')}</span>}
      </p>
      {!d.right && (
        <div className="monde-build__tiles" role="group" aria-labelledby="monde-ask">
          {d.step.tiles.map((tile, i) => (
            <button key={`${tile}-${i}`} type="button" className="monde-build__tile" lang="ja" onClick={() => onTile(i)} disabled={d.busy || used.has(i)}>
              {tile}
            </button>
          ))}
        </div>
      )}
      <Verdict d={d} answerText={typeof d.revealed === 'string' ? d.revealed : ''} />
      {d.right ? (
        <NextButton onNext={onNext} />
      ) : (
        <div className="monde-sheet__actions monde-sheet__actions--split">
          <Button variant="paper" onClick={onUndo} disabled={d.busy || d.chosen.length === 0}>
            {t('monde.buildUndo')}
          </Button>
          <Button variant="primary" onClick={() => onAnswer(d.chosen.map((i) => d.step.tiles[i]).join(''))} disabled={d.busy || d.chosen.length === 0}>
            {t('monde.buildGo')}
          </Button>
        </div>
      )}
    </>
  )
}

// ---------------------------------------------------------------- the end of a quest

export function EndBody({ d, items, onAddWords, onClose }) {
  const t = useT()
  const gifts = (d.rewards ?? []).filter((r) => r.item)
  return (
    <>
      <p className="monde-end__title">
        <span lang="ja">{d.quest.title_jp}</span> · {d.quest.title_fr}
      </p>
      {gifts.length > 0 && (
        <>
          <p className="monde-sheet__ask">{t('monde.gifts')}</p>
          <ul className="monde-gifts">
            {gifts.map((g) => (
              <li key={g.item} className="monde-gifts__item">
                <ObjectIcon item={items[g.item]} size={56} className="monde-gifts__icon" />
                <span>
                  <Kana segments={items[g.item]?.seg ?? []} className="monde-gifts__jp" />
                  <span className="monde-gifts__fr">{items[g.item]?.fr}</span>
                </span>
                <ListenWord slug={items[g.item]?.word} word={segText(items[g.item]?.seg)} />
              </li>
            ))}
          </ul>
        </>
      )}
      {d.offer?.length > 0 && (
        <div className="monde-offer">
          <p className="monde-sheet__ask">{t('monde.offerTitle')}</p>
          {d.offer.map((w) => (
            <p key={w.slug} className="monde-offer__word">
              <span lang="ja" className="monde-offer__jp">
                {w.jp}
              </span>
              {w.reading !== w.jp && (
                <span lang="ja" className="monde-offer__reading">
                  {w.reading}
                </span>
              )}
              <span className="monde-offer__meaning">{w.meaning_fr}</span>
            </p>
          ))}
          {d.added ? (
            <p className="monde-sheet__note" role="status">
              {t('monde.offerDone', { n: d.added })}
            </p>
          ) : (
            <Button variant="primary" onClick={() => onAddWords(d.offer.map((w) => w.slug))} disabled={d.busy}>
              {t('monde.offerAdd', { n: d.offer.length })}
            </Button>
          )}
          <p className="monde-sheet__note monde-sheet__note--soft">{t('monde.offerWhy')}</p>
        </div>
      )}
      {d.text && <p className="monde-sheet__note">{d.text}</p>}
      <div className="monde-sheet__actions">
        <Button variant="paper" onClick={onClose} autoFocus={!d.offer?.length}>
          {t('monde.done')}
        </Button>
      </div>
    </>
  )
}

// ---------------------------------------------------------------- the bag

export function Bag({ inventory, items, words, secrets, onAddWords, onClose, busy }) {
  const t = useT()
  const first = useRef(null)
  useEffect(() => first.current?.focus(), [])
  const waiting = (words ?? []).filter((w) => !w.in_reviews)
  return (
    <div className="monde-sheet monde-bag" role="dialog" aria-modal="true" aria-labelledby="monde-bag-title">
      <div className="monde-sheet__head">
        <h2 id="monde-bag-title" className="monde-sheet__title">
          <span lang="ja">かばん</span>
          <span className="monde-sheet__who">{t('monde.bag')}</span>
        </h2>
        <button ref={first} type="button" className="monde-sheet__close" aria-label={t('monde.close')} onClick={onClose}>
          ×
        </button>
      </div>
      {inventory.length === 0 ? (
        <p className="monde-sheet__note monde-sheet__note--soft">{t('monde.bagEmpty')}</p>
      ) : (
        <ul className="monde-bag__list">
          {inventory.map(({ item, n }) => {
            const obj = items[item]
            if (!obj) return null
            return (
              <li key={item} className="monde-bag__item">
                <ObjectIcon item={obj} size={52} />
                <div className="monde-bag__name">
                  <MondeLine id={`bag-${item}`} line={{ who: '', seg: obj.seg, fr: obj.fr }} name="" showTr />
                </div>
                <span className="monde-bag__n" aria-label={t('monde.have', { n })}>
                  ×{n}
                </span>
                <ListenWord slug={obj.word} word={segText(obj.seg)} />
              </li>
            )
          })}
        </ul>
      )}
      {waiting.length > 0 && (
        <div className="monde-offer">
          <p className="monde-sheet__ask">{t('monde.offerTitle')}</p>
          {waiting.map((w) => (
            <p key={w.slug} className="monde-offer__word">
              <span lang="ja" className="monde-offer__jp">
                {w.jp}
              </span>
              {w.reading !== w.jp && (
                <span lang="ja" className="monde-offer__reading">
                  {w.reading}
                </span>
              )}
              <span className="monde-offer__meaning">{w.meaning_fr}</span>
            </p>
          ))}
          <Button variant="paper" onClick={() => onAddWords(waiting.map((w) => w.slug))} disabled={busy}>
            {t('monde.offerAdd', { n: waiting.length })}
          </Button>
        </div>
      )}
      {/* Mes découvertes (PR 5): the secrets found, each with its word and its fact; never a total nor a share. */}
      <section className="monde-discoveries" aria-labelledby="monde-discoveries-title">
        <h3 id="monde-discoveries-title" className="monde-sheet__ask">
          <span lang="ja">はっけん</span> · {t('monde.discoveries')}
        </h3>
        {(secrets ?? []).length === 0 ? (
          <p className="monde-sheet__note monde-sheet__note--soft">{t('monde.discoveriesNone')}</p>
        ) : (
          <>
            <ul className="monde-discoveries__list">
              {secrets.map((d) => (
                <li key={d.id} className="monde-discoveries__item">
                  <p className="monde-discoveries__title">
                    <span lang="ja">{d.title_jp}</span> <span>{d.title_fr}</span>
                  </p>
                  {d.word && (
                    <p className="monde-discoveries__word">
                      <span lang="ja" className="monde-offer__jp">
                        {d.word.jp}
                      </span>
                      {d.word.reading !== d.word.jp && (
                        <span lang="ja" className="monde-offer__reading">
                          {d.word.reading}
                        </span>
                      )}
                      <span className="monde-offer__meaning">{d.word.meaning_fr}</span>
                      <ListenWord slug={d.word.slug} word={d.word.jp} />
                    </p>
                  )}
                  <p className="monde-discoveries__fact">{d.fact}</p>
                </li>
              ))}
            </ul>
            <p className="monde-sheet__note monde-sheet__note--soft">{t('monde.discoveriesMore')}</p>
          </>
        )}
      </section>
    </div>
  )
}

export { lineText, segsWithName, withName }
