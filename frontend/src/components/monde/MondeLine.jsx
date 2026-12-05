import { useState } from 'react'
import { useMondeT as useT } from '../../monde/strings.js'
import { lineAudio } from '../../monde/quest.js'
import Kana from '../Kana.jsx'
import ListenWord from '../ListenWord.jsx'
import SpeakerButton from '../SpeakerButton.jsx'

// `{name}` in a line is the player's public name (the content never holds a learner's name).
export const withName = (text, name) => String(text ?? '').replaceAll('{name}', name || '…')
export const segsWithName = (seg, name) => (seg ?? []).map((s) => (s.t.includes('{name}') ? { ...s, t: withName(s.t, name) } : s))

// Punctuation never starts a line (kinsoku): a bare 、。！？… is written with the word before it, when that word
// has no furigana to sit over.
const PUNCT = /^[、。！？!?…」』]+$/
export function keepPunctuation(segs) {
  const out = []
  for (const s of segs) {
    const prev = out[out.length - 1]
    if (prev && PUNCT.test(s.t) && !s.g && !s.r && !prev.r) out[out.length - 1] = { ...prev, t: prev.t + s.t }
    else out.push(s)
  }
  return out
}
export const lineText = (line, name) => segsWithName(line?.seg, name).map((s) => s.t).join('')

// One line of the world: the Japanese with furigana, each glossed word a button that opens its gloss under the
// line (reading, meaning, and its 🔊 when the word's audio exists: never a broken button), and the translation
// only when asked for (the same toggle for the whole sheet, `showTr`). The line's own voice (▶) only when
// tools/voice/monde_voices.py made it (`audioIndex`, audio/monde/index.json): never a broken button.
export default function MondeLine({ line, name, showTr, id, audioIndex = null }) {
  const t = useT()
  const [open, setOpen] = useState(-1)
  const segs = keepPunctuation(segsWithName(line.seg, name))
  const gloss = open >= 0 ? segs[open] : null
  const popupId = `${id}-gloss`
  const audio = lineAudio(line, audioIndex)
  return (
    <div className={`monde-line${audio ? ' monde-line--voiced' : ''}`}>
      {audio && <SpeakerButton url={audio} size="sm" label={t('monde.listenLine')} className="monde-line__voice" />}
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
