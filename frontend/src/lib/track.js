// Home-made usage measure: track() queues an event, the queue is sent in batches of up to 20
// (every 10 s, and when the tab is hidden, with keepalive so the request outlives the page).
// The server keeps a fixed list of names (screen_view, lab_open, lab_try, lab_vote, lab_toggle,
// audio_play, hint_shown, golden_error, furigana_peek, pretest_done, quiz_done, mystery_seen, mystery_found).
// Sending never shows an error: a failed batch is dropped.
import { postEvents } from '../api.js'

export const BATCH = 20
export const INTERVAL_MS = 10_000
// Beyond this, the oldest events are dropped: the measure must never weigh on the app.
const MAX_QUEUE = 200
const FEATURE = /^[a-z0-9_]{1,40}$/

export const _queue = []
let started = false
let timer = null
let send = postEvents

function onVisibility() {
  if (document.visibilityState === 'hidden') flush()
}

function start() {
  if (started) return
  started = true
  timer = setInterval(flush, INTERVAL_MS)
  if (typeof document !== 'undefined') document.addEventListener('visibilitychange', onVisibility)
}

// track('lab_vote', {feature: 'golden', props: {vote: 'like'}})
export function track(name, { feature, props } = {}) {
  const event = { name }
  if (feature && FEATURE.test(feature)) event.feature = feature
  if (props && typeof props === 'object') event.props = props
  _queue.push(event)
  if (_queue.length > MAX_QUEUE) _queue.splice(0, _queue.length - MAX_QUEUE)
  start()
}

// Sends everything queued, in batches of up to 20. Resolves once the requests are done; never rejects.
export function flush() {
  const sends = []
  while (_queue.length > 0) {
    const batch = _queue.splice(0, BATCH)
    sends.push(Promise.resolve().then(() => send(batch, { keepalive: true })).catch(() => {}))
  }
  return Promise.all(sends).then(() => undefined)
}

// Tests: empties the queue, stops the timer and the listener, and can swap the sender.
export function _reset(sender = postEvents) {
  _queue.length = 0
  if (timer) clearInterval(timer)
  timer = null
  if (started && typeof document !== 'undefined') document.removeEventListener('visibilitychange', onVisibility)
  started = false
  send = sender
}
