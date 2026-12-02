// La boucle de nuit: the plan Kon prepared at night (GET /api/night-plan), as the Home card shows it,
// and the admin's token estimates. Pure, tested without a browser.

export const NIGHT_FEATURE = 'night_plan'
const KINDS = ['focus_reviews', 'kon_learns', 'dojo_contrast', 'jlpt_drill', 'story']

// Only blocks of a known kind with a local href ("#/..."): the server builds them, the app never follows
// anything else.
export function planBlocks(plan) {
  const blocks = Array.isArray(plan?.blocks) ? plan.blocks : []
  return blocks.filter(
    (b) => b && KINDS.includes(b.kind) && typeof b.href === 'string' && b.href.startsWith('#/') && typeof b.id === 'string',
  )
}

// The i18n key and variables of a block's label: dojo and JLPT blocks name their contrast or section.
export function blockLabel(block) {
  switch (block.kind) {
    case 'dojo_contrast':
      return { key: 'night.block.dojo_contrast', vars: { what: `dojo.contrast.${block.arg}` } }
    case 'jlpt_drill':
      return { key: 'night.block.jlpt_drill', vars: { what: `jlpt.section.${block.arg}` } }
    case 'story':
      return { key: 'night.block.story', vars: { title: block.title_jp ?? '' } }
    default:
      return { key: `night.block.${block.kind}`, vars: {} }
  }
}

// The plan to show on Home: there is one, and today's session is not done yet.
export const showPlan = (status, session) => Boolean(status?.plan) && !session?.completed_today

// 3456 -> "3 500" (fr) / "3,500" (en): an estimate, to the hundred.
export function tokens(n, lang = 'fr') {
  if (typeof n !== 'number' || !Number.isFinite(n)) return null
  const rounded = Math.round(n / 100) * 100
  return new Intl.NumberFormat(lang === 'fr' ? 'fr-FR' : 'en-GB').format(rounded).replace(/ /g, ' ')
}

// '2026-12-02' -> "mer. 2 déc." / "Wed 2 Dec": the day of a plan, read as a calendar day (no time zone shift).
export function shortDay(iso, lang = 'fr') {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso ?? '')
  if (!m) return null
  const date = new Date(Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3])))
  return new Intl.DateTimeFormat(lang === 'fr' ? 'fr-FR' : 'en-GB', {
    weekday: 'short',
    day: 'numeric',
    month: 'short',
    timeZone: 'UTC',
  }).format(date)
}
