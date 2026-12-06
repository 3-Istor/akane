// Le monde, ma maison (PR 3): the decoration editor and the card of an object one touches, loaded only in the
// house (their own chunk). The editor: a drawer of the bag's objects by their Japanese name (furigana, meaning),
// one touch to take one, then a touch or a drag in the room; a green ghost where it fits, a red one with the reason
// in words; turn, put, back to the bag, undo; the arrows move it from the keyboard or a screen reader. The server
// checks the layout again (PUT /api/monde/house) and judges a `place` step (Gen-san's 「つくえの まえに おいて」).
// Design: docs/superpowers/specs/2026-12-05-monde.md, section 6.
import { useCallback, useEffect, useImperativeHandle, useMemo, useRef, useState } from 'react'
import { hasWordAudio, playSpoken, wordUrl } from '../../lib/audio.js'
import { sfx } from '../../lib/sfx.js'
import { check, dragTo, freeSpot, loose, payload, placed, tilesOf, turned } from '../../monde/house.js'
import { useHouseT } from '../../monde/houseStrings.js'
import Button from '../Button.jsx'
import Icon from '../Icon.jsx'
import Kana from '../Kana.jsx'
import ListenWord from '../ListenWord.jsx'
import { Lines, ObjectIcon } from './Steps.jsx'

const ARROWS = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }

// Why a ghost is red, in words.
export function whyText(t, verdict, item) {
  if (!verdict || verdict.ok) return t('house.ok')
  if (verdict.code === 'surface') return t(`house.why.surface.${item?.place ?? 'floor'}`)
  return t(`house.why.${verdict.code}`)
}

// The bag's objects one can put, grouped by kind: [{item, ids: [world_items ids]}], in the bag's order.
export function drawerOf(pieces, items) {
  const groups = new Map()
  for (const p of loose(pieces)) {
    const item = items[p.item]
    if (!item || item.place === 'none') continue
    if (!groups.has(p.item)) groups.set(p.item, { item, ids: [] })
    groups.get(p.item).ids.push(p.id)
  }
  return [...groups.values()]
}

function ObjectName({ item, className = '' }) {
  return (
    <span className={`house-name ${className}`}>
      <Kana segments={item?.seg ?? []} className="house-name__jp" />
      <span className="house-name__fr">{item?.fr}</span>
    </span>
  )
}

export default function HouseEditor({ engineRef, editRef, zone, items, pieces, quest = null, name, showTr, audioIndex, onSave, onSubmit, onClose, onReady }) {
  const t = useHouseT()
  const [layout, setLayout] = useState(() => placed(pieces).map((p) => ({ ...p })))
  const [bag, setBag] = useState(() => loose(pieces).map((p) => ({ ...p })))
  const [history, setHistory] = useState([])
  const [sel, setSel] = useState(null) // {piece, grab: [gx, gy], from: 'bag' | 'room'}
  const [busy, setBusy] = useState(false)
  const [note, setNote] = useState('')
  const [reply, setReply] = useState(null)
  const [moved, setMoved] = useState(null) // the last piece put, for a `place` step
  const firstRef = useRef(null)
  const sheetRef = useRef(null)
  const putRef = useRef(null)

  const others = useMemo(() => (sel ? layout.filter((p) => p.id !== sel.piece.id) : layout), [layout, sel])
  const verdict = useMemo(() => (sel ? check(zone, items, [...others, sel.piece]) : null), [sel, others, zone, items])
  const selItem = sel ? items[sel.piece.item] : null
  const drawer = drawerOf([...bag, ...layout], items)

  // The canvas shows the layout, the lifted piece faded, its ghost and its footprint.
  useEffect(() => {
    const engine = engineRef.current
    if (!engine) return
    engine.setPieces(layout, items)
    engine.setEditing(true, sel?.from === 'room' ? sel.piece.id : null)
  }, [engineRef, layout, items, sel?.piece.id, sel?.from])
  useEffect(() => {
    engineRef.current?.ghost(sel ? { piece: sel.piece, ok: Boolean(verdict?.ok) } : null)
  }, [engineRef, sel, verdict])
  useEffect(() => {
    const engine = engineRef.current
    // The sheet opens at its top (Gen-san's line whole): focusing the drawer's first object must not scroll it.
    firstRef.current?.focus({ preventScroll: true })
    sheetRef.current?.scrollTo?.(0, 0)
    onReady?.()
    return () => {
      engine?.ghost(null)
      engine?.chalk(null)
      engine?.setEditing(false)
    }
  }, [engineRef])

  const take = (group) => {
    const id = group.ids[0]
    const piece = { id, item: group.item.id, x: 0, y: 0, rot: 0 }
    const spot = freeSpot(zone, items, layout, piece) ?? [Math.floor(zone.ground[0].length / 2), Math.floor(zone.ground.length / 2)]
    sfx('tap')
    setSel({ piece: { ...piece, x: spot[0], y: spot[1] }, grab: [0, 0], from: 'bag' })
    setNote(t('house.picked', { name: group.item.fr }))
  }

  const commit = useCallback(() => {
    if (!sel || !verdict?.ok) return
    sfx('flip')
    setHistory((h) => [...h, { layout, bag }])
    setLayout([...others, sel.piece])
    setBag((b) => b.filter((p) => p.id !== sel.piece.id))
    setMoved(sel.piece.id)
    setSel(null)
    setNote(t('house.ok'))
  }, [sel, verdict, layout, bag, others, t])

  const backToBag = () => {
    if (!sel) return
    sfx('tap')
    if (sel.from === 'room') {
      setHistory((h) => [...h, { layout, bag }])
      setLayout(others)
      setBag((b) => [...b, { ...sel.piece, x: null, y: null, rot: 0 }])
    }
    setSel(null)
  }

  const undo = () => {
    const last = history[history.length - 1]
    if (!last) return
    sfx('tap')
    setLayout(last.layout)
    setBag(last.bag)
    setHistory((h) => h.slice(0, -1))
    setSel(null)
  }

  const nudge = (dx, dy) => sel && setSel((s) => ({ ...s, piece: { ...s.piece, x: s.piece.x + dx, y: s.piece.y + dy } }))
  const turn = () => {
    if (!sel || !selItem?.rotates) return
    sfx('tap')
    setSel((s) => ({ ...s, piece: turned(s.piece, selItem) }))
  }

  // The canvas's touches (engine.js calls these through Monde.jsx while editing).
  useImperativeHandle(editRef, () => ({
    down({ tile, piece }) {
      if (piece && piece.id !== sel?.piece.id) {
        const p = layout.find((x) => x.id === piece.id)
        if (!p) return
        sfx('tap')
        setSel({ piece: { ...p }, grab: [tile[0] - p.x, tile[1] - p.y], from: 'room' })
        setNote(t('house.picked', { name: items[p.item]?.fr ?? '' }))
        return
      }
      if (!sel) return
      const inside = tilesOf(sel.piece, selItem).some(([x, y]) => x === tile[0] && y === tile[1])
      setSel((s) => (inside ? { ...s, grab: [tile[0] - s.piece.x, tile[1] - s.piece.y] } : { ...s, grab: [0, 0], piece: dragTo(s.piece, tile) }))
    },
    move({ tile }) {
      setSel((s) => (s ? { ...s, piece: dragTo(s.piece, tile, s.grab) } : s))
    },
    up({ dragged }) {
      // A drag that ends where the piece fits puts it there at once; a touch leaves the ghost for "Poser ici".
      if (dragged) setDropped((n) => n + 1)
    },
  }))
  const [dropped, setDropped] = useState(0)
  useEffect(() => {
    if (dropped && verdict?.ok) commit()
    // Only when a drag ends.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [dropped])

  // Keyboard: arrows move the ghost, R turns it, Enter on "Poser ici" puts it, Backspace or Delete sends it back,
  // Ctrl+Z undoes. The ghost's place is said with the verdict (column and row), for a screen reader.
  useEffect(() => {
    const onKey = (e) => {
      const el = document.activeElement
      if (el && (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA')) return
      if (sel && ARROWS[e.key]) {
        e.preventDefault()
        nudge(...ARROWS[e.key])
      } else if (sel && (e.key === 'r' || e.key === 'R')) turn()
      else if (sel && (e.key === 'Backspace' || e.key === 'Delete')) {
        e.preventDefault()
        backToBag()
      }
      else if ((e.ctrlKey || e.metaKey) && e.key === 'z') undo()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  })

  const finish = async () => {
    if (busy) return
    setBusy(true)
    setNote(t('house.saving'))
    try {
      if (quest) {
        const want = new Set(quest.step.objs)
        const piece = layout.find((p) => p.id === moved && want.has(p.item)) ?? layout.find((p) => want.has(p.item))
        if (!piece) {
          setNote(t('house.needPiece'))
          setBusy(false)
          return
        }
        const res = await onSubmit({ layout: payload(layout), piece: piece.id })
        engineRef.current?.chalk(res.ok ? null : res.answer ?? null)
        setReply(res.ok ? null : res.reply)
        setNote('')
        setBusy(false)
        return
      }
      await onSave(payload(layout))
      setNote(t('house.saved'))
      onClose()
    } catch {
      setNote(t('house.error'))
      setBusy(false)
    }
  }

  // A piece taken: "Poser ici" gets the focus without scrolling the line out of sight.
  const selected = Boolean(sel)
  useEffect(() => {
    if (selected) putRef.current?.focus?.({ preventScroll: true })
  }, [selected])

  const npcName = quest ? quest.npcName : ''
  return (
    <section ref={sheetRef} className="monde-sheet house" aria-labelledby="house-title">
      <div className="monde-sheet__head">
        <h2 id="house-title" className="monde-sheet__title">
          {quest ? <span lang="ja">{quest.npcJp}</span> : t('house.title')}
          {quest && <span className="monde-sheet__who">{npcName}</span>}
        </h2>
        <button type="button" className="monde-sheet__close" aria-label={t('monde.close')} onClick={onClose}>
          <Icon name="close" size={20} />
        </button>
      </div>
      {quest && <Lines lines={quest.step.prompt} name={name} showTr={showTr} prefix={`hp-${quest.step.id}`} audioIndex={audioIndex} />}
      {reply && (
        <div className="monde-reply">
          <Lines lines={reply} name={name} showTr={showTr} prefix="hr" audioIndex={audioIndex} />
        </div>
      )}

      {sel ? (
        <div className={`house-tool house-tool--${verdict?.ok ? 'ok' : 'ko'}`}>
          <div className="house-tool__row">
            <ObjectIcon item={selItem} size={44} />
            <ObjectName item={selItem} />
          </div>
          <p className="house-tool__why" role="status" aria-live="polite">
            <span aria-hidden="true" className="house-tool__dot" />
            {whyText(t, verdict, selItem)}{' '}
            <span className="house-tool__at">{t('house.at', { x: sel.piece.x + 1, y: sel.piece.y + 1 })}</span>
          </p>
          <div className="house-tool__pad" role="group" aria-label={t('house.picked', { name: selItem?.fr ?? '' })}>
            <button type="button" className="house-key" aria-label={t('house.left')} onClick={() => nudge(-1, 0)}>←</button>
            <button type="button" className="house-key" aria-label={t('house.up')} onClick={() => nudge(0, -1)}>↑</button>
            <button type="button" className="house-key" aria-label={t('house.down')} onClick={() => nudge(0, 1)}>↓</button>
            <button type="button" className="house-key" aria-label={t('house.right')} onClick={() => nudge(1, 0)}>→</button>
            {selItem?.rotates && (
              <button type="button" className="house-key house-key--wide" onClick={turn}>
                {t('house.turn')}
              </button>
            )}
          </div>
          <div className="house-tool__actions">
            <Button ref={putRef} variant="primary" onClick={commit} disabled={!verdict?.ok}>
              {t('house.put')}
            </Button>
            <Button variant="paper" onClick={backToBag}>
              {sel.from === 'room' ? t('house.back') : t('house.cancel')}
            </Button>
          </div>
        </div>
      ) : (
        <>
          <p className="house-hint">{note || t('house.hint')}</p>
          <h3 className="house-drawer__title">{t('house.drawer')}</h3>
          {drawer.length === 0 ? (
            <p className="monde-sheet__note monde-sheet__note--soft">{t('house.drawerEmpty')}</p>
          ) : (
            <ul className="house-drawer">
              {drawer.map((g, i) => (
                <li key={g.item.id}>
                  <button type="button" ref={i === 0 ? firstRef : undefined} className="house-drawer__item" onClick={() => take(g)}>
                    <ObjectIcon item={g.item} size={46} />
                    <ObjectName item={g.item} />
                    <span className="house-drawer__where">{t(`house.where.${g.item.place}`)}</span>
                    {g.ids.length > 1 && <span className="house-drawer__n">{t('house.count', { n: g.ids.length })}</span>}
                  </button>
                </li>
              ))}
            </ul>
          )}
        </>
      )}

      <div className="monde-sheet__actions house-actions">
        <Button variant="paper" onClick={undo} disabled={history.length === 0 || busy}>
          {t('house.undo')}
        </Button>
        <Button variant="primary" onClick={finish} disabled={busy || Boolean(sel)}>
          {quest ? t('house.show', { name: npcName }) : t('house.done')}
        </Button>
      </div>
    </section>
  )
}

// The card of an object of the house one touched: it says its name (the word's voice, if there is one), with
// furigana and its meaning, and the way to move it.
export function PieceSheet({ piece, items, onClose, onMove, onReady }) {
  const t = useHouseT()
  const item = items[piece.item]
  const spoken = useRef(false)
  // Once mounted (its chunk came): the screen measures the sheet.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => onReady?.(), [])
  useEffect(() => {
    if (!spoken.current && item?.word && hasWordAudio(item.word)) {
      spoken.current = true
      playSpoken(wordUrl(item.word))
    }
  }, [item])
  if (!item) return null
  return (
    <section className="monde-sheet house-piece" aria-labelledby="house-piece-title">
      <div className="monde-sheet__head">
        <h2 id="house-piece-title" className="monde-sheet__title">
          {t('house.objectTitle')}
        </h2>
        <button type="button" className="monde-sheet__close" aria-label={t('monde.close')} onClick={onClose}>
          <Icon name="close" size={20} />
        </button>
      </div>
      <div className="house-piece__body">
        <ObjectIcon item={item} size={72} className="house-piece__icon" />
        <div>
          <Kana segments={item.seg} className="house-piece__jp" />
          <p className="house-piece__fr">{item.fr}</p>
          <ListenWord slug={item.word} word={item.seg.map((s) => s.t).join('')} />
        </div>
      </div>
      <div className="monde-sheet__actions">
        {onMove && (
          <Button variant="paper" onClick={onMove}>
            {t('house.move')}
          </Button>
        )}
        <Button variant="primary" onClick={onClose} autoFocus>
          {t('monde.done')}
        </Button>
      </div>
    </section>
  )
}
