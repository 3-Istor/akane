// La veillée de Kon (Labo flag vigil): when to offer it on Home. The server decides whether there is one
// (after 18:00 in Paris, the day's session done, words to go over); "Pas ce soir" hides it until tomorrow,
// on this device. No notification, no reminder.

const KEY = 'akane.vigil.notTonight'

export function parisDay(date = new Date()) {
  return new Intl.DateTimeFormat('en-CA', { timeZone: 'Europe/Paris', year: 'numeric', month: '2-digit', day: '2-digit' }).format(date)
}

export function readNotTonight(day, storage = globalThis.localStorage) {
  try {
    return storage?.getItem(KEY) === day
  } catch {
    return false
  }
}

export function saveNotTonight(day, storage = globalThis.localStorage) {
  try {
    storage?.setItem(KEY, day)
  } catch {
    // Private mode: put off until the page is reloaded.
  }
}

export function offerVigil(vigil, notTonight) {
  return Boolean(vigil?.available && Array.isArray(vigil.words) && vigil.words.length > 0 && !notTonight)
}
