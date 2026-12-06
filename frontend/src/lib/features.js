// The Labo's catalogue: every feature of Akane, in place, being tested, or coming.
// Texts live in i18n under lab.<id>.name | what | why | where. `icon` is the kanji of the
// feature's hanko seal. `source` backs the "why" sentence and comes only from
// docs/research/2026-12-02-idees-hors-norme.md or docs/research/idees-recherche.md, with the reference
// given there (the JLPT path: docs/research/2026-12-02-jlpt.md); null when that research holds none for it.
// `demo`: the try-it-here panel (components/labo), none touches the real reviews.
// `source` is one source or a list of them (les jumeaux has two).
// `flag`: the feature has its per-learner switch even before it is tested (the ear dojo, whose
// status depends on its audio: 'test' once /audio/dojo/index.json exists, 'soon' until then).

export const STATUSES = ['live', 'test', 'soon']

const S = {
  kormos: { label: 'Kormos & Indrarathne, 2025', url: 'https://www.cambridge.org/core/product/0C9E668335349E90C19D16F6B0F27D69' },
  lee: {
    label: 'Lee, 2023',
    url: 'https://www.cambridge.org/core/journals/recall/article/factors-affecting-incidental-l2-vocabulary-acquisition-and-retention-in-a-gameenhanced-learning-environment/429D5D5AF1E567164C49C70CE3DB05DC',
  },
  vowels: { label: 'JSLHR, 2014', url: 'https://pubs.asha.org/doi/10.1044/2014_JSLHR-S-12-0416' },
  nakata: { label: 'Nakata & Suzuki, 2018', url: 'https://www.cambridge.org/core/product/F58BA8D70385603B9C42E408BFCB8A10' },
  butterfield: { label: 'Butterfield & Metcalfe, 2006', url: 'https://link.springer.com/content/pdf/10.1007/s11409-006-6894-z.pdf' },
  lyster: { label: 'Lyster & Saito, 2010', url: 'https://www.cambridge.org/core/product/4999EE1C8379B2BF026B148EAF373CA1' },
  satori: { label: 'Satori Reader', url: 'https://www.satorireader.com/how-it-works' },
  gruber: { label: 'Gruber, Gelman & Ranganath, 2014', url: 'https://orca.cardiff.ac.uk/96033' },
  uchihara: { label: 'Uchihara, Karas & Thomson, 2025', url: 'https://www.cambridge.org/core/product/6ABB8C1F32D88D53EA8D05A4565E76F6/core-reader' },
  chase: { label: 'Chase et al., 2009', url: 'https://link.springer.com/doi/10.1007/s10956-009-9180-4' },
  mazza: { label: 'Mazza et al., 2016', url: 'https://www.psychologicalscience.org/news/releases/sleep-makes-relearning-faster-and-longer-lasting.html' },
  dehaan: { label: 'deHaan, Reed & Kuwada, 2010', url: 'https://www.lltjournal.org/item-detail/543/' },
  cat: { label: 'Cambridge Psychometrics Centre', url: 'https://www.psychometrics.cam.ac.uk/system/files/documents/catr-workshop-session-1.pdf' },
  prequestion: {
    label: 'Educational Psychology Review, 2023',
    url: 'https://link.springer.com/10.1007/s10648-023-09814-5',
  },
  phonetic: {
    label: 'Cambridge Core',
    url: 'https://www.cambridge.org/core/product/3D8611EC3445D7034F54C77A2392AECE/core-reader',
  },
  guan: {
    label: 'Guan et al., 2011',
    url: 'https://www.lrdc.pitt.edu/perfettilab/pubpdfs/Writing%20strengthens%20Guan%20JEP.pdf',
  },
  // Écrire, pas à pas: copy a model then write it covered (cover, copy, compare), and recall rather than reread.
  skinner: {
    label: 'Skinner, McLaughlin & Logan, 1997',
    url: 'https://cehhs.utk.edu/tpte/wp-content/uploads/sites/23/2024/07/cskinner-vita.pdf',
  },
  roediger: { label: 'Roediger & Karpicke, 2006', url: 'https://pubmed.ncbi.nlm.nih.gov/16507066/' },
  // Écrire, le parcours: handwriting helps recall the form of kanji, typing their reading (a pilot): kept short, dosed.
  sugaya: { label: 'Sugaya, 2025', url: 'https://doi.org/10.19022/jlem.32.1_84' },
  // Les jumeaux: interleaving helps most on highly similar categories; similar new words learned in blocks hurt.
  interleaving: { label: 'Memory & Cognition, 2016', url: 'https://doi.org/10.3758/s13421-016-0615-x' },
  waller: { label: 'Waller et al., CogSci', url: 'https://escholarship.org/uc/item/85r106kk' },
  // L'atelier des composants: radical-based grouping for beginners, radical knowledge, semantic over phonetic cues
  // (docs/research/idees-recherche.md, ajout du 06/12/2026).
  xu: { label: 'Xu, Chang & Perfetti, 2014', url: 'https://www.lrdc.pitt.edu/perfettilab/pubpdfs/ChineseRadicalBasedGrouping.pdf' },
  tamaoka: { label: 'Tamaoka & Yamada, 2000', url: 'https://hiroshima.repo.nii.ac.jp/records/2008715' },
  toyoda: { label: 'Toyoda, 2000', url: 'https://benjamins.com/catalog/aral.23.1.01toy' },
  // Le chemin des kana (débutants): picture-and-sound mnemonics for hiragana, none for katakana
  // (docs/research/idees-recherche.md, ajout du 06/12/2026).
  matsunaga03: { label: 'Matsunaga, 2003 (Quackenbush & Ohso, 1983)', url: 'https://jpf.repo.nii.ac.jp/record/337/files/Sekai13_matsunaga.pdf' },
  matsunaga09: { label: 'Matsunaga, 2009', url: 'https://doaj.org/article/af5ca5db2c014ed2aa0b0dbf67be6406' },
  flaherty: {
    label: 'Flaherty & Noguchi, 1998',
    url: 'https://jalt-publications.org/jj/articles/2769-effectiveness-different-approaches-kanji-education-second-language-learners',
  },
  swain: { label: 'Swain & Lapkin, 1995', url: 'https://en.wikipedia.org/wiki/Comprehensible_output' },
  bastani: { label: 'Bastani et al., 2025', url: 'https://knowledge.wharton.upenn.edu/article/without-guardrails-generative-ai-can-harm-education' },
  // Mon bilan: true retention against desired retention (docs/research/idees-recherche.md, ajout du 03/12/2026).
  retention: { label: 'Expertium, Retention', url: 'https://expertium.github.io/Retention.html' },
  // Le monde: intrinsic integration, the language as the game's mechanic (idees-recherche.md, ajout du 05/12/2026).
  habgood: { label: 'Habgood, 2007', url: 'https://eprints.nottingham.ac.uk/10385' },
  // Le carnet de Kon: open learner models; the petit plus: Anki's preview mode (sources of
  // docs/superpowers/specs/2026-12-05-carnet-de-kon-design.md, from the research note R2 of 05/12/2026).
  olm: { label: 'Bull & Kay, 2013', url: 'https://research.birmingham.ac.uk/en/publications/open-learner-models-as-drivers-for-metacognitive-processes/' },
  preview: { label: 'Anki, filtered decks', url: 'https://docs.ankiweb.net/filtered-decks.html' },
}

const f = (id, status, icon, { href = null, demo = null, source = null, flag = false } = {}) => ({
  id,
  status,
  icon,
  href,
  demo,
  source,
  flag,
})

export const FEATURES = [
  // In place
  f('typed_reading', 'live', '読', { demo: 'kana', source: S.kormos }),
  f('stories', 'live', '話', { href: '#/stories', source: S.lee }),
  f('audio', 'live', '声', { demo: 'audio', source: S.vowels }),
  f('pitfalls', 'live', '罠', { href: '#/pieges', source: S.nakata }),
  f('omikuji', 'live', '吉', { href: '#/' }),
  f('shrine', 'live', '社', { href: '#/' }),
  f('profile', 'live', '印', { href: '#/profil' }),
  f('week', 'live', '灯', { href: '#/' }),
  f('placement', 'live', '始', { href: '#/placement' }),
  // Débutants: in place for the learners who start with the kana (their level), no switch.
  f('kana_path', 'live', 'か', { href: '#/kana/tableau', source: [S.matsunaga03, S.matsunaga09] }),
  // Mon bilan: two sources, true vs desired retention and the interference of related words that spacing reduces.
  f('bilan', 'live', '振', { href: '#/bilan', source: [S.retention, S.nakata] }),
  // Les quartiers du sanctuaire: in place, no switch (as Mon bilan); no study behind the map itself.
  f('quartiers', 'live', '町', { href: '#/quartiers' }),
  // Le calendrier d'Akane: on Home, no switch but Réglages' "Décor des fêtes"; no study behind it.
  f('calendrier', 'live', '暦', { href: '#/' }),
  // Being tested
  f('golden', 'test', '金', { demo: 'golden', source: S.butterfield }),
  f('hint', 'test', '導', { demo: 'hint', source: S.lyster }),
  f('jlpt', 'test', '試', { href: '#/jlpt', source: S.cat }),
  f('furigana_fade', 'test', '消', { href: '#/stories', demo: 'fade', source: S.satori }),
  f('story_quiz', 'test', '問', { href: '#/stories', demo: 'quiz', source: S.prequestion }),
  f('mystery', 'test', '謎', { href: '#/', demo: 'mystery', source: S.gruber }),
  f('kon_learns', 'test', '教', { href: '#/session', demo: 'kon', source: S.chase }),
  f('vigil', 'test', '夜', { href: '#/veillee', demo: 'vigil', source: S.mazza }),
  f('survival', 'test', '旅', { href: '#/survie', demo: 'survival', source: S.dehaan }),
  // La boucle de nuit: its fiche also says what is sent to the AI and what it costs (lab.night_plan.sent, .cost).
  f('night_plan', 'test', '備', { href: '#/', source: S.bastani }),
  f('kanji', 'test', '漢', { href: '#/kanji', demo: 'kanji', source: S.phonetic }),
  // Écrire pour de vrai: its source is listed in docs/research/idees-recherche.md (ajout du 03/12/2026).
  f('writing', 'test', '書', { href: '#/ecrire', demo: 'writing', source: [S.skinner, S.roediger, S.sugaya] }),
  f('twins', 'test', '双', { href: '#/jumeaux', demo: 'twins', source: [S.interleaving, S.waller] }),
  f('atelier', 'test', '部', { href: '#/atelier', source: [S.xu, S.tamaoka, S.toyoda, S.flaherty] }),
  // Parler pour de vrai: the Claude button only opens a link in the learner's own account (no AI call by the app).
  f('speaking', 'test', '言', { href: '#/scenes', demo: 'speaking', source: S.swain }),
  // Le monde: open once the day's session is done (the fiche's link then leads there; before, its lock screen).
  f('monde', 'test', '里', { href: '#/monde', source: S.habgood }),
  // Le carnet de Kon and its petit plus: both need la boucle de nuit (an admin's choice, the night_plan switch on).
  f('kon_notebook', 'test', '帳', { href: '#/carnet', source: S.olm }),
  f('kon_extra', 'test', '足', { href: '#/carnet/plus', source: S.preview }),
  // Les épisodes: a series with recurring characters recycles its words from one episode to the next.
  f('episodes', 'test', '幕', { href: '#/episodes', source: S.lee }),
  // Coming
  f('ear_dojo', 'soon', '耳', { href: '#/dojo', demo: 'dojo', source: S.uchihara, flag: true }),
  f('village', 'live', '村', { href: '#/village' }),
  f('night_ai', 'soon', '夢', { source: S.bastani }),
  // La musique de fond: 'soon' until /music/index.json lists a track, then in place (withMusic). No study behind it.
  f('music', 'soon', '楽', { demo: 'music' }),
]

// Features being tested carry a per-learner switch (users.flags), on by default.
export const FLAG_FEATURES = FEATURES.filter((x) => x.status === 'test' || x.flag).map((x) => x.id)

// The catalogue as the Labo shows it: the ear dojo moves to 'test' once its voices are there.
export function withDojoAudio(list = FEATURES, ready = false) {
  return list.map((x) => (x.id === 'ear_dojo' ? { ...x, status: ready ? 'test' : 'soon' } : x))
}

// The background music is in place once /music/index.json lists a track (lib/music.js); until then it is coming.
export function withMusic(list = FEATURES, ready = false) {
  return list.map((x) => (x.id === 'music' ? { ...x, status: ready ? 'live' : 'soon' } : x))
}

export const TEXT_FIELDS = ['name', 'what', 'why', 'where']
// Extra blocks some fiches have: what is sent to an AI, and its cost (the night loop).
export const EXTRA_FIELDS = ['sent', 'cost']
export const textKey = (id, field) => `lab.${id}.${field}`

export function featuresByStatus(list = FEATURES) {
  return STATUSES.map((status) => ({ status, items: list.filter((x) => x.status === status) }))
}

// A fiche's sources as a list (none, one or several).
export const sourcesOf = (feature) => (feature?.source ? [].concat(feature.source) : [])

export const featureById = (id) => FEATURES.find((x) => x.id === id) ?? null
