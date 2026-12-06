// Débutants (docs/superpowers/specs/2026-12-06-debutants-design.md): the calls of le chemin des kana, the kana the
// learner reads (for the rōmaji crutch) and the kana's sounds. Out of api.js so the main chunk does not carry them.
import { useEffect, useState } from 'react'
import { getMe, peekKept, request } from '../api.js'
import { play } from './audio.js'
import { go } from '../router.js'

export const getKanaToday = () => request('GET', '/kana')
export const getKanaTable = () => request('GET', '/kana/table')
export const getKanaCheck = () => request('GET', '/kana/check')
export const postKanaCheck = (read) => request('POST', '/kana/check', { read })
export const putLevel = (level) => request('PUT', '/me/level', { level })
export const answerLevelOffer = (action) => request('POST', '/me/level-offer', { action })

// The gentle offer's answer, the same from Home's card (components/debut/LevelOffer.jsx) and from Les nouveautés: the
// server keeps it (a failed call at worst brings the offer back on the next visit), `onAnswered` drops it from the
// screen, and accepting goes on to "Où en es-tu ?" at the top of #/placement.
export async function settleLevelOffer(action, onAnswered) {
  try {
    await answerLevelOffer(action)
  } catch {
    // at worst it comes back on the next visit
  }
  onAnswered?.()
  if (action === 'accept') go('/placement')
}

export function answerKana(answer) {
  const out = request('POST', '/kana/answers', answer)
  out.then((res) => res?.known && dropKnown(), () => {})
  return out
}

// ---------------------------------------------------------------- the kana the learner reads
// {path, read: Set, hiragana_done}, asked once a visit (and again once a kana is newly read). A learner who reads kana
// is known from /me (kept by api.js) without asking: never a request for Brian.
let known = null
let knownPromise = null
const listeners = new Set()

function dropKnown() {
  knownPromise = null
  if (known?.path) loadKnown(true)
}

export function loadKnown(force = false) {
  if (known && !force) return Promise.resolve(known)
  if (!knownPromise) {
    const kept = peekKept('/me')?.data
    const me = kept ? Promise.resolve(kept) : getMe()
    knownPromise = me
      .then((m) => (m?.kana_path ? request('GET', '/kana/known') : { path: false, read: [], hiragana_done: true }))
      .then((k) => {
        known = { path: Boolean(k?.path), read: new Set(k?.read ?? []), hiragana_done: k?.hiragana_done !== false }
        for (const fn of listeners) fn(known)
        return known
      })
      .catch(() => {
        knownPromise = null
        return null
      })
  }
  return knownPromise
}

export function useKanaKnown() {
  const [state, setState] = useState(known)
  useEffect(() => {
    let alive = true
    listeners.add(setState)
    loadKnown().then((k) => alive && k && setState(k))
    return () => {
      alive = false
      listeners.delete(setState)
    }
  }, [])
  return state
}

export function resetKnown() {
  known = null
  knownPromise = null
}

// ---------------------------------------------------------------- the kana's sounds
// /audio/kana/index.json (tools/voice/make_index.py): the names of the sound files there. Until it exists, the kana
// screens show no sound button at all: never a broken one.
let soundIndex = null
let soundPromise = null

export function loadKanaSounds(fetcher = globalThis.fetch) {
  if (soundIndex) return Promise.resolve(soundIndex)
  if (!soundPromise) {
    soundPromise = Promise.resolve()
      .then(() => fetcher('/audio/kana/index.json'))
      .then((r) => {
        const type = r?.headers?.get?.('content-type') ?? ''
        if (!r?.ok || type.includes('text/html')) return []
        return r.json()
      })
      .then((list) => {
        soundIndex = new Set(Array.isArray(list) ? list.filter((x) => typeof x === 'string') : [])
        return soundIndex
      })
      .catch(() => {
        soundIndex = new Set()
        return soundIndex
      })
  }
  return soundPromise
}

export const kanaSoundUrl = (id) => `/audio/kana/${encodeURIComponent(id)}.m4a`
export const hasKanaSound = (index, id) => Boolean(id && index?.has(id))
export const playKana = (id) => play(kanaSoundUrl(id))

export function useKanaSounds() {
  const [index, setIndex] = useState(soundIndex)
  useEffect(() => {
    let alive = true
    loadKanaSounds().then((i) => alive && setIndex(i))
    return () => {
      alive = false
    }
  }, [])
  return index
}
