// The shared look of a multiple-choice answer, the same in every exercise (story guesses and quiz,
// Kon's notebook, JLPT drills, the kanji guess, the ear dojo, the Labo demos): once answered,
// the chosen option turns green with a check when right ('ok') or red with a cross when wrong ('ko'),
// and then the right option turns green too ('answer'); the others are quieted ('rest').
// Colours come from the theme (--ok, --ko in theme/tokens.css), drawn by theme/choice.css.

// One option's state: null before an answer, then 'ok' | 'ko' | 'answer' | 'rest'.
export function choiceState({ answered, chosen, right }) {
  if (!answered) return null
  if (chosen) return right ? 'ok' : 'ko'
  return right ? 'answer' : 'rest'
}

// The classes for an option: `choice` always, `choice--<state>` once answered.
export const choiceClass = (state) => (state ? `choice choice--${state}` : 'choice')
