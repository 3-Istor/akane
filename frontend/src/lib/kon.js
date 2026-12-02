// Kon apprend aussi (Labo flag kon_learns): helpers of Kon's notebook in the session.

export function isKonMistake(m) {
  return Boolean(
    m && typeof m.answer_id === 'number' && m.word?.jp && typeof m.kon_reading === 'string' && Array.isArray(m.choices) && m.choices.length >= 2,
  )
}

const KINDS = ['golden', 'confusion', 'typo']

// What Kon says as he shows his notebook: sure of himself, mixed up with another word, or a slip.
export const konLineKey = (kind) => `kon.line.${KINDS.includes(kind) ? kind : 'typo'}`

// Kon's answer to the correction: thanks when right, warm in every case.
export const resultKey = (verdict) => ({ correct: 'kon.thanks', close: 'kon.almost' })[verdict] ?? 'kon.together'
