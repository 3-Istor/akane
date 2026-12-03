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

// ---- Traces de la boucle de nuit: the evaluation table (GET /api/admin/night/eval) ----

// Under this many cards (or plans), a rate says little: the table says so next to it.
export const SMALL_SAMPLE = 20

export const isSmall = (n) => typeof n === 'number' && n < SMALL_SAMPLE

// (1, 2) -> "50 % (1/2)" (fr) / "50% (1/2)" (en); null when there is nothing to count.
export function share(ok, n, lang = 'fr') {
  if (typeof ok !== 'number' || typeof n !== 'number' || n <= 0) return null
  const pct = Math.round((100 * ok) / n)
  return `${pct}${lang === 'fr' ? ' %' : '%'} (${ok}/${n})`
}

// Wrong readings of the focus words before the plan's day and from it: "2 → 1".
export const trend = (before, after) => `${before ?? 0} → ${after ?? 0}`

// The i18n key of a plan's "followed" cell: yes, no, or not known yet.
export function followedKey(row) {
  if (row?.followed === true) return 'admin.eval.yes'
  if (row?.followed === false) return 'admin.eval.no'
  return 'admin.eval.pending'
}

// The first day of the traces export, `days` before `now`, as the API reads it (YYYY-MM-DD, local calendar day).
export function daysAgo(days, now = new Date()) {
  const d = new Date(now.getFullYear(), now.getMonth(), now.getDate() - days)
  const pad = (x) => String(x).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}
