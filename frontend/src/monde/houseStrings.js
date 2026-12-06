// Le monde, ma maison: the editor's strings, loaded with it (components/monde/House.jsx, its own chunk). Same keys in
// both languages (houseStrings.test.js); the world's own strings (strings.js) and i18n/ are read for the others.
import { getLanguage } from '../i18n/index.js'
import { useMondeT } from './strings.js'

export const HOUSE_STRINGS = {
  fr: {
    'house.title': 'Ranger ma maison',
    'house.drawer': 'Dans mon sac',
    'house.drawerEmpty': 'Rien à poser pour l’instant : les habitants et tes sceaux t’offriront des objets.',
    'house.hint': 'Touche un objet du sac, puis une case. Glisse un objet posé pour le déplacer.',
    'house.picked': 'Où poser : {name} ?',
    'house.ok': 'Ça va ici.',
    'house.turn': 'Tourner',
    'house.put': 'Poser ici',
    'house.back': 'Remettre dans le sac',
    'house.cancel': 'Laisser',
    'house.undo': 'Annuler',
    'house.done': 'Fini',
    'house.saving': 'Je range…',
    'house.saved': 'Ta maison est rangée.',
    'house.left': 'Vers la gauche',
    'house.right': 'Vers la droite',
    'house.up': 'Vers le haut',
    'house.down': 'Vers le bas',
    'house.at': 'Colonne {x}, rangée {y}.',
    'house.why.out': 'Ça dépasse de la pièce.',
    'house.why.surface.floor': 'Ça se pose par terre.',
    'house.why.surface.wall': 'Ça s’accroche au mur.',
    'house.why.surface.table': 'Ça se pose sur une table.',
    'house.why.window': 'Pas devant la fenêtre.',
    'house.why.doorway': 'Laisse l’entrée et le passage libres.',
    'house.why.overlap': 'Il y a déjà quelque chose ici.',
    'house.why.support': 'Il faut une table ou un panier dessous.',
    'house.why.turn': 'Cet objet ne tourne pas.',
    'house.where.floor': 'par terre',
    'house.where.wall': 'au mur',
    'house.where.table': 'sur une table',
    'house.count': '×{n}',
    'house.show': 'Montrer à {name}',
    'house.needPiece': 'Pose d’abord ce qu’on te demande.',
    'house.error': 'Je n’ai pas pu ranger : réessaie.',
    'house.objectTitle': 'Un objet de ta maison',
    'house.say': 'Dire son nom',
    'house.move': 'Le déplacer',
  },
  en: {
    'house.title': 'Arrange my house',
    'house.drawer': 'In my bag',
    'house.drawerEmpty': 'Nothing to put yet: the inhabitants and your seals will give you things.',
    'house.hint': 'Tap a thing in the bag, then a tile. Drag a placed thing to move it.',
    'house.picked': 'Where to put: {name}?',
    'house.ok': 'It fits here.',
    'house.turn': 'Turn',
    'house.put': 'Put it here',
    'house.back': 'Back to the bag',
    'house.cancel': 'Leave it',
    'house.undo': 'Undo',
    'house.done': 'Done',
    'house.saving': 'Tidying up…',
    'house.saved': 'Your house is tidy.',
    'house.left': 'To the left',
    'house.right': 'To the right',
    'house.up': 'Up',
    'house.down': 'Down',
    'house.at': 'Column {x}, row {y}.',
    'house.why.out': 'It sticks out of the room.',
    'house.why.surface.floor': 'This goes on the floor.',
    'house.why.surface.wall': 'This hangs on the wall.',
    'house.why.surface.table': 'This goes on a table.',
    'house.why.window': 'Not in front of the window.',
    'house.why.doorway': 'Keep the doorway and the way in clear.',
    'house.why.overlap': 'Something is already here.',
    'house.why.support': 'It needs a table or a basket under it.',
    'house.why.turn': 'This one does not turn.',
    'house.where.floor': 'on the floor',
    'house.where.wall': 'on the wall',
    'house.where.table': 'on a table',
    'house.count': '×{n}',
    'house.show': 'Show {name}',
    'house.needPiece': 'First put what you were asked for.',
    'house.error': 'I could not tidy up: try again.',
    'house.objectTitle': 'A thing of your house',
    'house.say': 'Say its name',
    'house.move': 'Move it',
  },
}

const fill = (text, vars) => (vars ? text.replace(/\{(\w+)\}/g, (m, v) => (v in vars ? String(vars[v]) : m)) : text)

export function useHouseT() {
  const t = useMondeT()
  const lang = getLanguage()
  return (key, vars) => {
    const own = HOUSE_STRINGS[lang]?.[key] ?? HOUSE_STRINGS.fr[key]
    return own != null ? fill(own, vars) : t(key, vars)
  }
}
