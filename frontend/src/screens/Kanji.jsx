import { useEffect, useState } from 'react'
import { getKanjiList } from '../api.js'
import Banner from '../components/Banner.jsx'
import Icon from '../components/Icon.jsx'
import { useKanjiFlag } from '../components/kanji/KanjiSheet.jsx'
import Credits from '../components/kanji/Credits.jsx'
import KanjiNav from '../components/kanji/LazyKanjiNav.jsx'
import KanjiView from '../components/kanji/LazyKanjiView.jsx'
import MissedKanji, { useWritingFlag, useWritingMisses } from '../components/writing/MissedKanji.jsx'
import '../components/writing/Writing.css'
import '../components/kanji/Kanji.css'
import { addTexts, useT } from '../i18n/index.js'
import ecrire from '../i18n/ecrire.js'
import { errorMessage } from '../lib/errors.js'
import { kanjiHref, useKanjiSteps, wordFromHash, wordKanji } from '../lib/kanjiNav.js'
import { track } from '../lib/track.js'
import { go } from '../router.js'

// "Écrire ce kanji seul" (Écrire, le parcours).
addTexts(ecrire)

function Header({ back, label }) {
  const t = useT()
  return (
    <header className="kanji-screen__head">
      <a href={back} className="kanji-screen__back" aria-label={label}>
        <Icon name="chevron-left" size={24} />
      </a>
      <div className="kanji-screen__title">
        <span lang="ja" className="kanji-screen__title-jp" aria-hidden="true">
          漢字
        </span>
        <h1 className="kanji-screen__title-fr">{t('kanji.title')}</h1>
      </div>
    </header>
  )
}

function Tile({ k }) {
  const t = useT()
  return (
    <li>
      <a
        href={`#/kanji/${encodeURIComponent(k.char)}`}
        className={`kanji-tile${k.met ? ' kanji-tile--met' : ''}${k.solid ? ' kanji-tile--solid' : ''}`}
        aria-label={`${k.char}, ${k.meaning}${k.solid ? `, ${t('kanji.status.solid')}` : k.met ? `, ${t('kanji.status.learning')}` : ''}`}
      >
        <span lang="ja" className="kanji-tile__char">
          {k.char}
        </span>
        <span className="kanji-tile__meaning">{k.meaning}</span>
      </a>
    </li>
  )
}

function List() {
  const t = useT()
  const on = useKanjiFlag()
  const writing = useWritingFlag()
  const misses = useWritingMisses(writing)
  const [list, setList] = useState(null)
  const [banner, setBanner] = useState('')
  useEffect(() => {
    let ignore = false
    getKanjiList()
      .then((body) => !ignore && setList(body.kanji))
      .catch((e) => !ignore && setBanner(errorMessage(e)))
    return () => {
      ignore = true
    }
  }, [])
  const met = list?.filter((k) => k.met) ?? []
  const rest = list?.filter((k) => !k.met) ?? []
  return (
    <main className="kanji-screen">
      <Header back="#/pratiquer" label={t('kanji.backProgress')} />
      <Banner>{banner}</Banner>
      <p className="kanji-screen__intro">{t('kanji.intro')}</p>
      {!on && (
        <section className="card kanji-off">
          <p>{t('kanji.off')}</p>
          <a className="link-action" href="#/moi/experiences">
            {t('kanji.offLink')}
          </a>
        </section>
      )}
      {writing && (
        <>
          <MissedKanji misses={misses} empty={false} />
          <a href="#/ecrire" className="btn btn--paper btn--md btn--block">
            <span>{t('writing.kanjiListLink')}</span>
          </a>
        </>
      )}
      {list && (
        <>
          <section aria-labelledby="kanji-met">
            <h2 id="kanji-met" className="kanji-screen__group">
              {t('kanji.met', { n: met.length })}
            </h2>
            {met.some((k) => k.solid) && <p className="kanji-screen__empty">{t('kanji.legend')}</p>}
            {met.length ? (
              <ul className="kanji-grid-list">
                {met.map((k) => (
                  <Tile key={k.char} k={k} />
                ))}
              </ul>
            ) : (
              <p className="kanji-screen__empty">{t('kanji.metEmpty')}</p>
            )}
          </section>
          <section aria-labelledby="kanji-rest">
            <h2 id="kanji-rest" className="kanji-screen__group">
              {t('kanji.rest', { n: rest.length })}
            </h2>
            <ul className="kanji-grid-list">
              {rest.map((k) => (
                <Tile key={k.char} k={k} />
              ))}
            </ul>
          </section>
          <Credits />
        </>
      )}
    </main>
  )
}

// Reached from a word (#/kanji/生?mot=先生), the page goes from one of its kanji to the next in place: the address is
// replaced (the browser's back still leaves the word's kanji at once), and the arrow used keeps the focus.
let stepped = null // 'prev' | 'next': the arrow that drew this page, for its focus and the live region

function Detail({ char }) {
  const t = useT()
  const writing = useWritingFlag()
  const [word] = useState(() => wordFromHash(window.location.hash))
  const chars = wordKanji(word, char)
  const [arrived] = useState(() => {
    const dir = stepped
    stepped = null
    return dir
  })
  const step = (c, dir) => {
    stepped = dir < 0 ? 'prev' : 'next'
    window.location.replace(kanjiHref(c, word))
  }
  const steps = useKanjiSteps(chars, char, step)
  useEffect(() => {
    const from = new URLSearchParams(window.location.hash.split('?')[1] ?? '').get('from') ?? 'list'
    track('kanji_open', { feature: 'kanji', props: { from } })
  }, [char])
  return (
    <main className="kanji-screen kanji-screen--detail" onKeyDown={steps.onKeyDown}>
      <Header back="#/kanji" label={t('kanji.backList')} />
      <div className="kanji-screen__paper" onTouchStart={steps.onTouchStart} onTouchEnd={steps.onTouchEnd}>
        {chars && <KanjiNav word={word} chars={chars} current={char} onStep={step} focus={arrived} announce={Boolean(arrived)} />}
        <KanjiView char={char} onOpen={(c) => go(`/kanji/${encodeURIComponent(c)}`)} />
      </div>
      {writing && (
        <>
          <a href={`#/ecrire/kanji?char=${encodeURIComponent(char)}`} className="btn btn--paper btn--md btn--block">
            <span>{t('ecrire.kanji.link')}</span>
          </a>
          <a href={`#/ecrire/dictee?kanji=${encodeURIComponent(char)}`} className="btn btn--paper btn--md btn--block">
            <span>{t('writing.kanjiLink')}</span>
          </a>
        </>
      )}
    </main>
  )
}

export default function Kanji({ char }) {
  return char ? <Detail key={char} char={char} /> : <List />
}
