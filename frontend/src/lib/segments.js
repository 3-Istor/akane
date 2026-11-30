// Plain text of a story: segments are {t, r?, g?}; only the surface text t is kept.
export function segmentsToText(segments) {
  return (segments ?? []).map((s) => s.t).join('')
}
