import { useEffect, useMemo, useState } from 'react'
import { getDojo } from '../../api.js'
import { useT } from '../../i18n/index.js'
import { buildRound, demoCatalogue, loadIndex, readyPairs } from '../../lib/dojo.js'
import DojoTrial from '../dojo/DojoTrial.jsx'

// The ear dojo's format in one trial. Before the voices exist, it plays Akane's single voice
// (the word audio of the pairs that have it), and says honestly that the voices are coming.
// Never recorded: demo answers stay on the page.
export default function DojoDemo({ onTry }) {
  const t = useT()
  const [catalogue, setCatalogue] = useState(null)
  const [index, setIndex] = useState(undefined)
  const [failed, setFailed] = useState(false)
  const [trial, setTrial] = useState(null)
  const [choice, setChoice] = useState(null)
  const [token, setToken] = useState(0)

  useEffect(() => {
    let ignore = false
    getDojo()
      .then((data) => !ignore && setCatalogue(data))
      .catch(() => !ignore && setFailed(true))
    loadIndex().then((data) => !ignore && setIndex(data))
    return () => {
      ignore = true
    }
  }, [])

  const words = useMemo(() => new Map((catalogue?.words ?? []).map((w) => [w.slug, w])), [catalogue])
  const ready = useMemo(() => (catalogue && index ? readyPairs(catalogue.pairs, index) : []), [catalogue, index])
  const source = useMemo(() => {
    if (!catalogue || index === undefined) return null
    return ready.length ? { pairs: ready, index } : demoCatalogue(catalogue)
  }, [catalogue, index, ready])

  // A pick trial (the simplest format), drawn again by "Une autre paire".
  const draw = (play) => {
    if (!source?.pairs.length) return
    const [next] = buildRound({ pairs: source.pairs, index: source.index, size: 1 })
    setTrial(next)
    setChoice(null)
    if (play) setToken((n) => n + 1)
  }

  useEffect(() => {
    if (source && !trial) draw(false)
  }, [source]) // eslint-disable-line react-hooks/exhaustive-deps

  if (failed) return <p className="demo__tip">{t('demo.dojo.none')}</p>
  if (!catalogue || !source) return null
  return (
    <div className="demo demo--dojo" onClickCapture={() => onTry?.()}>
      <p className="demo__tip">
        {ready.length
          ? t('demo.dojo.ready', { n: ready.length, voices: index.voices.length })
          : t('demo.dojo.coming', { n: catalogue.pairs.length })}
      </p>
      {trial && (
        <DojoTrial
          key={`${trial.pair.id}-${trial.target}-${token}`}
          trial={trial}
          words={words}
          index={source.index}
          choice={choice}
          onAnswer={setChoice}
          onNext={() => draw(true)}
          nextLabel={t('demo.dojo.another')}
          startToken={token}
        />
      )}
      {/* Required by the voices' terms (VOICEVOX) */}
      <p className="demo__credit">
        {t('common.voice')}{' '}
        {source.index.voices.map((v, i) => (
          <span key={v.id}>
            {i > 0 && ', '}
            <span lang="ja">{v.credit}</span>
          </span>
        ))}
      </p>
    </div>
  )
}
