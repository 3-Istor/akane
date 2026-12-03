// Where to put the gloss popover, in the container's coordinates.
// word and container are DOMRect-like {left, top, right, bottom, width}; the popover sits just under the word,
// slid left or right so it never leaves the container. If the word is low on the screen (below `flipBelow`
// in viewport pixels), it opens above instead, provided there is room above.
//
// avoid: an optional {top, bottom} band (viewport pixels) that must stay readable, such as the sentence the
// word belongs to. The popover then goes right under that band when it fits on the screen, else right
// above it, and only when neither fits does it fall back to the word itself.
export function placePopover(word, container, popWidth, { gap = 6, flipBelow = Infinity, popHeight = 0, avoid = null } = {}) {
  const maxLeft = Math.max(0, container.width - popWidth)
  const wanted = word.left - container.left + (word.right - word.left) / 2 - popWidth / 2
  const left = Math.round(Math.min(maxLeft, Math.max(0, wanted)))
  if (avoid && Number.isFinite(avoid.top) && Number.isFinite(avoid.bottom)) {
    if (avoid.bottom + gap + popHeight <= flipBelow) {
      return { left, top: Math.round(avoid.bottom - container.top + gap), above: false }
    }
    if (avoid.top - gap - popHeight >= 0) {
      return { left, top: Math.round(avoid.top - container.top - gap - popHeight), above: true }
    }
  }
  // Only open above when it does not fit below and there is room above (in viewport pixels).
  const above = word.bottom + gap + popHeight > flipBelow && word.top - gap - popHeight >= 0
  const top = above ? word.top - container.top - gap - popHeight : word.bottom - container.top + gap
  return { left, top: Math.round(top), above }
}
