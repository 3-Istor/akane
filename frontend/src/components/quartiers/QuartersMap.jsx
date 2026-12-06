import { memo, useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { deleteMapFocus, getKept, peekKept, putMapFocus } from '../../api.js'
import quartiersTexts from '../../i18n/quartiers.js'
import { addTexts, useT } from '../../i18n/index.js'
import { errorMessage } from '../../lib/errors.js'
import { liftLoops, pauseOffscreen, reducedMotion } from '../../lib/motion.js'
import {
  addFound,
  BOX,
  breathSeconds,
  changes,
  districtLabel,
  isFaded,
  isFragile,
  konSpot,
  LAYOUT,
  lightingDelays,
  mistLifted,
  misty,
  particlesFor,
  placeLanterns,
  readSeen,
  sortDistricts,
  tanukiAwake,
  writeSeen,
} from '../../lib/quartiers.js'
import { sfx } from '../../lib/sfx.js'
import { formatDay } from '../../lib/stats.js'
import { daypart, season } from '../../lib/universe.js'
import { afterNavigation, go, isNavigating } from '../../router.js'
import { ArtImg } from '../Art.jsx'
import { FlatImage } from '../FlatScene.jsx'
import Banner from '../Banner.jsx'
import Button from '../Button.jsx'
import DistrictSheet from './DistrictSheet.jsx'
import './Quarters.css'

// This screen's texts, out of the main chunk (i18n/quartiers.js).
addTexts(quartiersTexts)

// Les quartiers du sanctuaire (docs/superpowers/specs/2026-12-05-quartiers.md): the village seen from above, the
// shrine at the top, twelve districts around the square, one lantern per word lit by its meaning card. The backdrop
// is a flat image (tools/art/quartiers.py); what lives sits over it in small layers: each district's lanterns, the
// breathing of its retained ones and the flicker of its fragile ones (opacity only, one loop each), the mist over a
// district never visited, a few particles of the season, Kon. Everything pauses out of sight, and under reduced
// motion nothing moves.

const W = LAYOUT.width
const H = LAYOUT.height
const pct = (v, total) => `${(v / total) * 100}%`

function Lantern({ l }) {
  const faded = isFaded(l)
  const body = { U: 'q-l q-l--u', L: 'q-l q-l--l', A: 'q-l q-l--a', R: 'q-l q-l--r' }[l.state]
  return (
    <g className={faded ? 'q-faded' : undefined}>
      {l.state === 'A' && <circle cx={l.x} cy={l.y} r="3.6" className="q-halo q-halo--a" />}
      <ellipse cx={l.x} cy={l.y} rx="1.9" ry="2.35" className={body} />
      {l.state === 'R' && <path d={`M${l.x - 1.2} ${l.y - 2.4}h2.4`} className="q-cap" />}
      {l.state === 'L' && <circle cx={l.x} cy={l.y + 0.3} r="0.8" className="q-ember" />}
      {faded && <circle cx={l.x} cy={l.y} r="3.7" className="q-dots" />}
      {isFragile(l) && <path d={`M${l.x - 0.9} ${l.y - 1.6}l1 1.1l-0.8 0.9l0.9 1.2`} className="q-crack" />}
    </g>
  )
}

// Memoised: tapping a district, Kon or a secret redraws the map's state, not its hundreds of lanterns.
const District = memo(function District({ d, index, seen, delays, onOpen, t }) {
  const lanterns = useMemo(() => placeLanterns(d.lanterns), [d.lanterns])
  const pale = new Set(d.tiers.filter((r) => r.pale).map((r) => r.tier))
  const lit = lanterns.filter((l) => l.state === 'R' && !isFaded(l))
  const fragile = lanterns.filter(isFragile)
  const lighting = lanterns.filter((l) => delays[l.slug] !== undefined)
  const pos = LAYOUT.districts[d.id]
  const mist = misty(d)
  const lifting = !mist && mistLifted(seen, d)
  const style = {
    left: pct(pos.x - BOX.w, W),
    top: pct(pos.y - BOX.h, H),
    width: pct(BOX.w * 2, W),
    height: pct(BOX.h * 2, H),
  }
  const vb = `0 0 ${BOX.w * 2} ${BOX.h * 2}`
  return (
    <>
      <div className="qmap__district" style={style}>
        <svg className="qmap__lanterns" viewBox={vb} aria-hidden="true">
          {[1, 2, 3].map((tier) => (
            <g key={tier} className={pale.has(tier) ? 'q-ring q-ring--pale' : 'q-ring'}>
              {lanterns.filter((l) => l.tier === tier).map((l) => (
                <Lantern key={l.slug} l={l} />
              ))}
            </g>
          ))}
        </svg>
        {lit.length > 0 && (
          <svg className="qmap__glow" viewBox={vb} aria-hidden="true" style={{ animationDuration: `${breathSeconds(index)}s` }}>
            {lit.map((l) => (
              <g key={l.slug}>
                <circle cx={l.x} cy={l.y} r="4.8" className="q-glow-out" />
                <circle cx={l.x} cy={l.y} r="3" className="q-glow-in" />
              </g>
            ))}
          </svg>
        )}
        {fragile.length > 0 && (
          <svg className="qmap__flicker" viewBox={vb} aria-hidden="true">
            {fragile.map((l) => (
              <circle key={l.slug} cx={l.x} cy={l.y} r="3.4" className="q-amber" />
            ))}
          </svg>
        )}
        {lighting.map((l) => (
          <span
            key={l.slug}
            className="qmap__spark"
            aria-hidden="true"
            style={{ left: pct(l.x, BOX.w * 2), top: pct(l.y, BOX.h * 2), animationDelay: `${delays[l.slug]}ms` }}
          />
        ))}
        {(mist || lifting) && <span className={`qmap__mist${lifting ? ' is-lifting' : ''}`} aria-hidden="true" />}
        <button type="button" className="qmap__hit" aria-label={districtLabel(t, d)} onClick={() => onOpen(d.id)} />
      </div>
      <span className="qmap__name" style={{ left: pct(pos.label[0], W), top: pct(pos.label[1], H) }} aria-hidden="true">
        <span lang="ja" className="qmap__name-jp">
          {d.name_jp}
        </span>
        <span className="qmap__name-fr">{d.name_fr}</span>
      </span>
    </>
  )
})

function Particles({ kind, count }) {
  if (!count) return null
  return (
    <div className={`qmap__particles qmap__particles--${kind}`} aria-hidden="true">
      {Array.from({ length: count }, (_, i) => (
        <span
          key={i}
          style={{
            left: `${(i * 37 + 11) % 97}%`,
            animationDuration: `${9 + ((i * 5) % 7) * 1.3}s`,
            animationDelay: `${-((i * 3.7) % 11)}s`,
          }}
        />
      ))}
    </div>
  )
}

function List({ districts, onOpen, t }) {
  const [sort, setSort] = useState('map')
  return (
    <section className="qlist" aria-labelledby="qlist-title">
      <div className="qlist__head">
        <h2 id="qlist-title" className="qlist__title">
          {t('map.listTitle')}
        </h2>
        <label className="qlist__sort">
          {t('map.sortBy')}{' '}
          <select value={sort} onChange={(e) => setSort(e.target.value)}>
            {['map', 'revive', 'retained'].map((s) => (
              <option key={s} value={s}>
                {t(`map.sort.${s}`)}
              </option>
            ))}
          </select>
        </label>
      </div>
      <table className="qlist__table">
        <thead>
          <tr>
            <th scope="col">{t('map.col.district')}</th>
            {['R', 'A', 'L', 'f', 'E'].map((k) => (
              <th key={k} scope="col">
                {t(`map.tab.${k}`)}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {sortDistricts(districts, sort).map((d) => (
            <tr key={d.id}>
              <th scope="row">
                <button type="button" className="link-action qlist__open" onClick={() => onOpen(d.id)}>
                  <span lang="ja">{d.name_jp}</span> {d.name_fr}
                </button>
              </th>
              <td>
                {d.counts.R} / {d.counts.total}
              </td>
              <td>{d.counts.A}</td>
              <td>{d.counts.L}</td>
              <td>{d.counts.f}</td>
              <td>{d.counts.E}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  )
}

function Legend({ t }) {
  const items = [
    ['U', 'q-l q-l--u'],
    ['L', 'q-l q-l--l'],
    ['A', 'q-l q-l--a'],
    ['R', 'q-l q-l--r'],
  ]
  return (
    <ul className="qlegend" aria-label={t('map.legendTitle')}>
      {items.map(([k, cls]) => (
        <li key={k}>
          <svg viewBox="-6 -6 12 12" aria-hidden="true">
            {k === 'R' && <circle r="5.4" className="q-glow-out" />}
            {k === 'A' && <circle r="3.6" className="q-halo q-halo--a" />}
            <ellipse rx="1.9" ry="2.35" className={cls} transform="scale(1.6)" />
          </svg>
          {t(`map.legend.${k}`)}
        </li>
      ))}
      <li>
        <svg viewBox="-6 -6 12 12" aria-hidden="true">
          <g className="q-faded">
            <ellipse rx="1.9" ry="2.35" className="q-l q-l--r" transform="scale(1.6)" />
          </g>
          <circle r="5.2" className="q-dots" />
        </svg>
        {t('map.legend.E')}
      </li>
      <li>
        <svg viewBox="-6 -6 12 12" aria-hidden="true">
          <circle r="5" className="q-amber" />
          <ellipse rx="1.9" ry="2.35" className="q-l q-l--a" transform="scale(1.6)" />
          <path d="M-1.4 -2.6l1.6 1.8l-1.3 1.4l1.4 1.9" className="q-crack" />
        </svg>
        {t('map.legend.f')}
      </li>
    </ul>
  )
}

// `full`: the screen of its own (#/quartiers) rather than the slot at the top of Moi.
export default function QuartersMap({ full = false }) {
  const t = useT()
  // Drawn at once when Home fetched the map a moment ago (lib/kept.js); refreshed after the move if it changed.
  const [first] = useState(() => peekKept('/map'))
  const [map, setMap] = useState(() => first?.data ?? null)
  const shownV = useRef(first?.v ?? 0)
  // Its hundreds of lanterns are drawn once the move into Moi has ended, never inside it (the slide would wait for them).
  const [hold, setHold] = useState(isNavigating)
  useEffect(() => {
    if (hold) afterNavigation(() => setHold(false))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])
  const [error, setError] = useState('')
  const [attempt, setAttempt] = useState(0)
  const [seen] = useState(() => readSeen())
  const [delta, setDelta] = useState(() => (first ? changes(seen, first.data) : null))
  const [open, setOpen] = useState(null)
  const [kon, setKon] = useState(() => first?.data.kon_district ?? null)
  const [konCall, setKonCall] = useState(0)
  const [walking, setWalking] = useState(false)
  const [secret, setSecret] = useState(null)
  const [view, setView] = useState('map')
  const [note, setNote] = useState('')
  const [part] = useState(daypart)
  const [time] = useState(season)
  const camphor = useRef(0)
  const frame = useRef(null)
  const stage = useRef(null)
  const reduced = reducedMotion()

  useEffect(() => {
    let ignore = false
    // The kept map on screen: its refresh is asked once the move has ended (as useKept does).
    const ask = (fn) => (shownV.current ? afterNavigation(() => !ignore && fn()) : fn())
    ask(() => getKept('/map')
      .then(({ data, v }) =>
        afterNavigation(() => {
          if (ignore) return
          setError('')
          if (v === shownV.current) return // the map drawn is the fresh one
          shownV.current = v
          setMap(data)
          setKon((k) => k ?? data.kon_district)
          setDelta((d) => d ?? changes(seen, data))
        }),
      )
      .catch((e) => !ignore && setError(errorMessage(e))))
    return () => {
      ignore = true
    }
  }, [attempt, seen])

  // What is lit now becomes "seen" for the next visit; the lighting plays once per change, with one soft glow.
  useEffect(() => {
    if (!map) return
    writeSeen(map, map.day)
    if (delta?.lit.length) sfx('lantern', { gesture: false })
  }, [map, delta])

  // The districts' lanterns drawn one district per task once the map may be drawn (Fluidité, troisième passe): twelve
  // short frames instead of one of 150 to 200 ms at CPU x4 right after the move. Only the first drawing; a refresh
  // redraws them all at once.
  const total = map?.districts.length ?? 0
  const [drawn, setDrawn] = useState(0)
  useEffect(() => {
    if (!map || hold || drawn >= total) return undefined
    const id = setTimeout(() => setDrawn((n) => Math.min(total, n + 1)), 0)
    return () => clearTimeout(id)
  }, [map, hold, drawn, total])

  useEffect(() => pauseOffscreen(frame.current), [map, hold])
  // The loops (breath, flicker, mist, particles) as Web Animations: no main-thread frame at each loop (motion.js).
  useEffect(() => liftLoops(frame.current), [map, hold])

  const delays = useMemo(() => (reduced || !delta ? {} : lightingDelays(delta.lit)), [delta, reduced])
  const byId = useMemo(() => Object.fromEntries((map?.districts ?? []).map((d) => [d.id, d])), [map])

  const openDistrict = (id) => {
    if (kon !== id) {
      setWalking(true)
      window.setTimeout(() => setWalking(false), reduced ? 0 : 900)
    }
    setKon(id)
    setOpen(id)
  }

  const openRef = useRef(openDistrict)
  openRef.current = openDistrict
  const onOpen = useCallback((id) => openRef.current(id), [])

  const act = async (d, action) => {
    try {
      if (action.kind === 'revive') {
        await putMapFocus(d.id, 'revive')
        go('/session')
      } else if (action.kind === 'discover' && action.active) {
        await deleteMapFocus('discover')
        setAttempt((n) => n + 1)
      } else if (action.kind === 'discover') {
        await putMapFocus(d.id, 'discover', action.tier)
        setNote(t('map.action.discoverDone'))
        setAttempt((n) => n + 1)
      } else if (action.kind === 'memory') {
        go(`/story/${encodeURIComponent(action.story)}`)
      }
    } catch (e) {
      setError(errorMessage(e))
    }
  }

  const tapCamphor = () => {
    camphor.current += 1
    if (camphor.current % 3 === 0) {
      addFound('camphor')
      setSecret({ id: 'camphor', text: t('map.secret.leaf'), jp: 'き', word: { slug: 'ki', jp: '木', reading: 'き' } })
    } else {
      setSecret({ id: 'rustle' })
    }
  }

  const tapSuzu = () => {
    sfx('tap')
    if (part === 'nuit' && map?.last_retained) {
      addFound('suzu')
      setSecret({ id: 'suzu', text: t('map.secret.suzu'), word: map.last_retained })
    } else {
      setSecret({ id: 'suzu-day', text: t('map.secret.suzuDay') })
    }
  }

  const tapTanuki = () => {
    addFound('tanuki')
    setSecret({ id: 'tanuki', text: t('map.secret.tanuki') })
  }

  if (!map || hold) {
    return (
      <section className={`qmap-wrap${full ? ' qmap-wrap--full' : ''}`} aria-busy={error && !hold ? undefined : 'true'} aria-label={t('map.title')}>
        <Banner
          action={
            <Button variant="paper" size="sm" onClick={() => setAttempt((n) => n + 1)}>
              {t('common.retry')}
            </Button>
          }
        >
          {hold ? '' : error}
        </Banner>
        {(!error || hold) && (
          <div className="qmap qmap--loading">
            <p className="muted qmap__loading">{t('map.loading')}</p>
          </div>
        )}
      </section>
    )
  }

  const spot = konSpot(kon)
  const brk = map.after_break
  const selected = open ? byId[open] : null
  const litCount = delta?.lit.length ?? 0
  const warmCount = delta?.warmed.length ?? 0
  const sinceLabel = delta?.since && delta.since !== map.day ? formatDay(delta.since) : null
  const particles = particlesFor(time, part)
  const zoom = selected && !reduced ? LAYOUT.districts[selected.id] : null
  const secrets = LAYOUT.secrets

  return (
    <section className={`qmap-wrap${full ? ' qmap-wrap--full' : ''}`} aria-labelledby="qmap-title">
      <div className="qmap-wrap__head">
        <h2 id="qmap-title" className="qmap-wrap__title">
          <span lang="ja" className="qmap-wrap__jp" aria-hidden="true">
            町
          </span>
          {t('map.title')}
        </h2>
        <div className="qmap-wrap__links">
          <button type="button" className="link-action" onClick={() => setView((v) => (v === 'map' ? 'list' : 'map'))}>
            {view === 'map' ? t('map.showList') : t('map.showMap')}
          </button>
          {!full && (
            <a href="#/quartiers" className="link-action" data-vt="quartiers">
              {t('map.fullscreen')}
            </a>
          )}
        </div>
      </div>
      <p className="qmap-wrap__intro">{t('map.intro')}</p>

      <Banner>{error}</Banner>

      {brk && (
        <div className="card qmap-break" role="status">
          <p lang="ja" className="qmap-break__jp">
            おかえり！
          </p>
          {brk.faded.length ? (
            <>
              <p>
                {t('map.break.text', {
                  n: brk.faded.length,
                  names: brk.faded
                    .slice(0, 3)
                    .map((id) => byId[id]?.name_fr)
                    .join(', '),
                })}{' '}
                {brk.minutes > 0 && t('map.break.minutes', { n: brk.minutes })}
              </p>
              {brk.action && (
                <Button size="sm" onClick={() => act(byId[brk.action], { kind: 'revive' })}>
                  {t('map.break.action', { name: byId[brk.action]?.name_fr ?? '' })}
                </Button>
              )}
            </>
          ) : (
            <p>{t('map.break.calm')}</p>
          )}
        </div>
      )}

      {(litCount > 0 || warmCount > 0) && (
        <p className="qmap-lights" role="status">
          <span lang="ja" className="qmap-lights__jp">
            {t('map.newLightsJp')}
          </span>{' '}
          {litCount > 0 &&
            (sinceLabel ? t('map.newLights', { n: litCount, since: sinceLabel }) : t('map.newLightsToday', { n: litCount }))}
          {litCount > 0 && warmCount > 0 && ' '}
          {warmCount > 0 && t('map.warmed', { n: warmCount })}
        </p>
      )}
      {note && (
        <p className="qmap-note" role="status">
          {note}
        </p>
      )}

      {view === 'list' ? (
        <List districts={map.districts} onOpen={openDistrict} t={t} />
      ) : (
        <div className={`qmap${open ? ' is-covered' : ''}`} ref={frame}>
          <div
            ref={stage}
            className={`qmap__stage qmap--${part} qmap--${time}${zoom ? ' is-zoomed' : ''}`}
            style={zoom ? { transformOrigin: `${pct(zoom.x, W)} ${pct(zoom.y, H)}` } : undefined}
          >
            <FlatImage name="quartiers-bg" className="qmap__bg" />
            <div className="qmap__tint" aria-hidden="true" />
            <Particles kind={particles.kind} count={reduced ? 0 : particles.count} />
            {map.districts.slice(0, drawn).map((d, i) => (
              <District key={d.id} d={d} index={i} seen={seen} delays={delays} onOpen={onOpen} t={t} />
            ))}
            <button
              type="button"
              className="qmap__secret"
              style={{ left: pct(secrets.camphor[0], W), top: pct(secrets.camphor[1], H), width: pct(secrets.camphor[2] * 2, W) }}
              aria-label={t('map.secret.found')}
              onClick={tapCamphor}
            >
              {secret?.id === 'rustle' && <span key={camphor.current} className="qmap__leaf" aria-hidden="true" />}
            </button>
            <button
              type="button"
              className="qmap__secret qmap__secret--suzu"
              style={{ left: pct(secrets.suzu[0], W), top: pct(secrets.suzu[1], H), width: pct(secrets.suzu[2] * 2, W) }}
              aria-label="Suzu"
              onClick={tapSuzu}
            />
            {tanukiAwake(map) && (
              <button
                type="button"
                className="qmap__secret qmap__secret--tanuki"
                style={{ left: pct(secrets.tanuki[0], W), top: pct(secrets.tanuki[1], H), width: pct(secrets.tanuki[2] * 2, W) }}
                aria-label={t('map.secret.found')}
                onClick={tapTanuki}
              />
            )}
            <button
              type="button"
              className={`qmap__kon${walking ? ' is-walking' : ''}`}
              style={{ '--kx': spot.x, '--ky': spot.y }}
              aria-label={t('map.konHere', { name: byId[kon]?.name_fr ?? '' })}
              onClick={() => {
                setKonCall((n) => n + 1)
                sfx('tap')
              }}
            >
              <span className="qmap__kon-body">
                <ArtImg name="kon-a" className="qmap__kon-art" />
              </span>
              {konCall > 0 && (
                <span key={konCall} lang="ja" className="qmap__kon-call" aria-hidden="true">
                  コン！
                </span>
              )}
            </button>
          </div>
        </div>
      )}

      {secret && secret.id !== 'rustle' && (
        <div className="card qmap-secret" role="status">
          <span className="qmap-secret__kicker">{t('map.secret.found')}</span>
          <p>{secret.text}</p>
          {secret.word && (
            <p lang="ja" className="qmap-secret__word">
              <ruby>
                {secret.word.jp}
                <rt>{secret.word.reading}</rt>
              </ruby>
              {secret.word.meaning_fr && <span className="qmap-secret__meaning">{secret.word.meaning_fr}</span>}
            </p>
          )}
          <button type="button" className="link-action" onClick={() => setSecret(null)}>
            {t('map.close')}
          </button>
        </div>
      )}

      <Legend t={t} />
      <p className="qmap-total">{t('map.retainedTotal', { n: map.retained_total })}</p>

      {selected && (
        <DistrictSheet
          summary={selected}
          onClose={() => setOpen(null)}
          onAction={(action) => act(selected, action)}
        />
      )}
    </section>
  )
}
