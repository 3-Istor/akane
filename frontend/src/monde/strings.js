// Le monde's own interface strings (PR 2), kept in the world's chunk so the main chunk does not grow: the keys
// here win over i18n/fr.js and en.js, the others are read there. Same keys in both languages (strings.test.js).
import { getLanguage, useT } from '../i18n/index.js'

export const MONDE_STRINGS = {
  fr: {
    "monde.again": "Pas tout à fait : essaie une autre réponse.",
    "monde.canvas": "Le monde vu d'en haut. « Aller à… » liste les habitants, les lieux et les chemins.",
    "monde.readAsk": "Touche la bonne flèche du panneau.",
    "monde.pickAsk": "Touche les objets à prendre (touche encore pour reposer).",
    "monde.basket": "Dans tes mains :",
    "monde.basketEmpty": "rien pour l'instant",
    "monde.pickGo": "Voilà",
    "monde.giveAsk": "Que donnes-tu ? Choisis dans ton sac.",
    "monde.bagEmpty": "Ton sac est vide : les habitants t'offriront des objets, chacun avec son mot.",
    "monde.have": "tu en as {n}",
    "monde.less": "Un de moins : {name}",
    "monde.more": "Un de plus : {name}",
    "monde.giveGo": "Donner",
    "monde.listenAgain": "Réécouter Suzu",
    "monde.suzuWhispers": "Suzu murmure :",
    "monde.listenAsk": "Touche l'objet que Suzu a nommé.",
    "monde.objectN": "Objet {n}",
    "monde.buildAsk": "Compose la phrase avec les étiquettes.",
    "monde.buildEmpty": "touche les étiquettes dans l'ordre",
    "monde.buildUndo": "Retirer la dernière",
    "monde.buildGo": "Le dire",
    "monde.gifts": "Tu as reçu :",
    "monde.offerTitle": "Les mots nouveaux de cette quête",
    "monde.offerAdd": "Ajouter à mes révisions ({n})",
    "monde.offerDone": "Ajouté : ils arrivent dans tes révisions dès demain, trois par jour au plus.",
    "monde.offerWhy": "Seulement si tu veux : jouer ne touche jamais tes révisions.",
    "monde.bag": "Mon sac",
    "monde.bagOpen": "Mon sac ({n} objets)",
    "monde.listenLine": "Écouter la réplique",
    "monde.waiting": "a quelque chose à te demander",
    "monde.toward": "Vers : {name}",
    "monde.goHere": "Va jusqu'à : {name}",
    "monde.goThere": "Prends le chemin vers : {name}",
    "monde.goButton": "Y aller",
    "monde.soon": "Kon : « Dans quelques jours, quand tu connaîtras {word}, on aura quelque chose à faire ici. »",
    "monde.credits": "Voix : VOICEVOX:{voices}",
    "monde.arrange": "Ranger",
    "monde.sealGift": "Ton sceau {kanji} t'offre : {name}. Il t'attend dans ton sac, pour ta maison.",
  },
  en: {
    "monde.again": "Not quite: try another answer.",
    "monde.canvas": "The world seen from above. \"Go to…\" lists the inhabitants, the places and the ways.",
    "monde.readAsk": "Tap the right arrow of the sign.",
    "monde.pickAsk": "Tap the things to take (tap again to put one back).",
    "monde.basket": "In your hands:",
    "monde.basketEmpty": "nothing yet",
    "monde.pickGo": "Here you go",
    "monde.giveAsk": "What do you give? Choose from your bag.",
    "monde.bagEmpty": "Your bag is empty: the inhabitants will give you things, each with its word.",
    "monde.have": "you have {n}",
    "monde.less": "One less: {name}",
    "monde.more": "One more: {name}",
    "monde.giveGo": "Give",
    "monde.listenAgain": "Hear Suzu again",
    "monde.suzuWhispers": "Suzu whispers:",
    "monde.listenAsk": "Tap the thing Suzu named.",
    "monde.objectN": "Thing {n}",
    "monde.buildAsk": "Put the sentence together with the tiles.",
    "monde.buildEmpty": "tap the tiles in order",
    "monde.buildUndo": "Take the last one back",
    "monde.buildGo": "Say it",
    "monde.gifts": "You received:",
    "monde.offerTitle": "This quest's new words",
    "monde.offerAdd": "Add to my reviews ({n})",
    "monde.offerDone": "Added: they come to your reviews from tomorrow, three a day at most.",
    "monde.offerWhy": "Only if you want: playing never touches your reviews.",
    "monde.bag": "My bag",
    "monde.bagOpen": "My bag ({n} things)",
    "monde.listenLine": "Hear the line",
    "monde.waiting": "has something to ask you",
    "monde.toward": "Toward: {name}",
    "monde.goHere": "Walk to: {name}",
    "monde.goThere": "Take the way to: {name}",
    "monde.goButton": "Go",
    "monde.soon": "Kon: \"In a few days, when you know {word}, there'll be something to do here.\"",
    "monde.credits": "Voices: VOICEVOX:{voices}",
    "monde.arrange": "Arrange",
    "monde.sealGift": "Your seal {kanji} gives you: {name}. It waits in your bag, for your house.",
  },
}

const fill = (text, vars) => (vars ? text.replace(/\{(\w+)\}/g, (m, v) => (v in vars ? String(vars[v]) : m)) : text)

// t() with the world's strings first.
export function mondeT(t, lang = getLanguage()) {
  return (key, vars) => {
    const own = MONDE_STRINGS[lang]?.[key] ?? MONDE_STRINGS.fr[key]
    return own != null ? fill(own, vars) : t(key, vars)
  }
}

// In a component: useT() with the world's strings first (re-renders when the language changes, as useT does).
export function useMondeT() {
  return mondeT(useT())
}
