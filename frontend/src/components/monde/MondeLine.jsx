import { useState } from 'react'
import { useT } from '../../i18n/index.js'
import Kana from '../Kana.jsx'
import ListenWord from '../ListenWord.jsx'

// `{name}` in a line is the player's public name (the content never holds a learner's name).
export const withName = (text, name) => String(text ?? '').replaceAll('{name}', name || '…')
export const segsWithName = (seg, name) => (seg ?? []).map((s) => (s.t.includes('{name}') ? { ...s, t: withName(s.t, name) } : s))
export const lineText = (line, name) => segsWithName(line?.seg, name).map((s) => s.t).join('')

// One line of the world: the Japanese with furigana, each glossed word a button that opens its gloss under the
// line (reading, meaning, and its 🔊 when the word's audio exists: never a broken button), and the translation
// only when asked for (the same toggle for the whole sheet, `showTr`).
export default function MondeLine({ line, name, showTr, id }) {
  const t = useT()
  const [open, setOpen] = useState(-1)
  const segs = segsWithName(line.seg, name)
  const gloss = open >= 0 ? segs[open] : null
  const popupId = `${id}-gloss`
  return (
    <div className="monde-line">
      <Kana
        segments={segs}
        className="monde-line__jp"
        on={{ onClick: (segment, event, i) => {
          event?.stopPropagation?.()
          setOpen((cur) => (cur === i ? -1 : i))
        } }}
        activeIndex={open}
        popupId={popupId}
      />
      {gloss && (
        <div className="monde-gloss" id={popupId} role="note">
          <p className="monde-gloss__head">
            <span lang="ja" className="monde-gloss__word">
              {gloss.t}
            </span>
            {gloss.r && (
              <span lang="ja" className="monde-gloss__reading">
                {gloss.r}
              </span>
            )}
            {gloss.s && <ListenWord slug={gloss.s} word={gloss.t} />}
          </p>
          <p className="monde-gloss__meaning">{gloss.g}</p>
          <button type="button" className="monde-gloss__close" aria-label={t('monde.glossClose')} onClick={() => setOpen(-1)}>
            ×
          </button>
        </div>
      )}
      {showTr && <p className="monde-line__tr">{withName(line.fr, name)}</p>}
    </div>
  )
}
