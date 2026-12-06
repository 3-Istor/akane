// The texts of the way from one kanji of a word to the next (components/kanji/KanjiNav.jsx, its own chunk), kept out of
// the main chunk. Same keys in both languages (i18n.test.js).
export default {
  fr: {
    'kanjiNav.aria': 'Les kanji du mot {word}',
    'kanjiNav.position': '{n} / {total}',
    'kanjiNav.prev': 'Kanji précédent : {char}',
    'kanjiNav.next': 'Kanji suivant : {char}',
    'kanjiNav.first': 'Premier kanji du mot',
    'kanjiNav.last': 'Dernier kanji du mot',
    'kanjiNav.now': '{char}, kanji {n} sur {total} de {word}',
  },
  en: {
    'kanjiNav.aria': 'The kanji of the word {word}',
    'kanjiNav.position': '{n} / {total}',
    'kanjiNav.prev': 'Previous kanji: {char}',
    'kanjiNav.next': 'Next kanji: {char}',
    'kanjiNav.first': 'First kanji of the word',
    'kanjiNav.last': 'Last kanji of the word',
    'kanjiNav.now': '{char}, kanji {n} of {total} in {word}',
  },
}
