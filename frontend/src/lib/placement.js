// [{slug, answer}] -> the three lists of POST /api/placement.
export function placementLists(given) {
  const pick = (value) => given.filter((a) => a.answer === value).map((a) => a.slug)
  return { known: pick('known'), unknown: pick('unknown'), recognized: pick('recognized') }
}

// Débutants: "Je n'arrive pas à le lire" this many times and the word test stops kindly, offering le chemin des kana.
export const CANT_READ_STOP = 3
export const cantReadStop = (given) => given.filter((a) => a.answer === 'cantread').length >= CANT_READ_STOP

// Where the placement starts for this learner (GET /api/me): "Où en es-tu ?" first when it waits for an answer, else the
// words. The level chosen then says what comes next (nextStage).
export const firstStage = (me) => (me?.needs_onboarding ? 'level' : 'words')
export const nextStage = (level) => (level === 'zero' ? 'welcome' : level === 'hira' ? 'check' : 'words')
