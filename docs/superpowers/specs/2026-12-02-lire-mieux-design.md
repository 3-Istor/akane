# Lire mieux : furigana qui s'effacent, pré-test et quiz, mystère du jour

2 décembre 2026. Trois fonctionnalités « En test » du Labo, chacune derrière un interrupteur par apprenant
(`users.flags`, activé par défaut) : `furigana_fade`, `story_quiz`, `mystery`. Interrupteur coupé, l'histoire se
comporte exactement comme avant. Recherche : `docs/research/2026-12-02-idees-hors-norme.md` (idées 5 et 9) et,
pour le pré-test et le quiz, `docs/research/idees-recherche.md` (idées 2 et 3), que la première complète.

## 1. Les furigana qui s'effacent (`furigana_fade`)

**Règle.** Elle ne regarde que la carte de **lecture** du mot (`cards.kind = 'reading'`), jamais la carte de sens :
Brian reconnaît le sens de la plupart des kanji mais a oublié leur lecture (spec v0.1.2), et la recherche signale
ce risque (« un mot solide à l'oral mais pas en kanji »). Pour un segment de l'histoire relié à un mot (`s`) et
qui porte une lecture (`r`) :

- **effacé** (`gone`) : la carte de lecture est solide, c'est-à-dire vérifiée et de stabilité 21 jours ou plus
  (`srs.is_solid`, la même règle que les « mots retenus ») ;
- **pâli** (`pale`) : la carte de lecture est en révision (état FSRS 2) avec une stabilité de 7 jours ou plus ;
- sinon, rien ne change.

Un mot sans carte de lecture (mot en kana, ou carte pas encore introduite) garde ses furigana. Le calcul se fait au
moment de servir l'histoire (`GET /api/stories/{slug}` renvoie `fade: {slug: "pale" | "gone"}`, vide quand
l'interrupteur est coupé).

**Typographie.** Les questions, choix et réponses passent par `nbsp()` (`lib/lire.js`) : espace insécable avant
`? ! : ; »` et après `«`, pour qu'un point d'interrogation ne commence jamais une ligne.

**Affichage.** Le bouton « Furigana » garde son sens et sa valeur par défaut (coupé, choix de la v0.1.2). Allumé, il
montre les furigana des mots pas encore connus, pâlit ceux des mots en bonne voie, et cache ceux des mots retenus.
Un toucher (ou le survol, ou le focus clavier) sur un mot effacé montre sa lecture, puis un second toucher son sens,
comme pour un mot sans furigana aujourd'hui. Ce coup d'œil est consigné comme les autres (`lookup_logs`) et compté
(`furigana_peek`). Sous le texte, une ligne discrète avec le sceau 消 : « Tu lis 3 mots de cette histoire sans
furigana : ils s'effacent à mesure que tu retiens les lectures. Un toucher les fait revenir. » Bouton coupé (le défaut),
rien ne s'efface : la ligne explique que l'effacement marche avec les furigana allumés et offre un lien
« Allumer les furigana » qui les allume d'un toucher (le focus passe au bouton Furigana).

## 2. Le pré-test et le quiz (`story_quiz`)

**Pré-test, avant l'histoire.** Deux questions « Devine ! » sur des mots de l'histoire que l'apprenant n'a pas
encore rencontrés (aucune carte, ni sens ni lecture). Les mots viennent de `word_slugs`, dans l'ordre du texte ;
les choix (le bon sens et deux autres) sont tirés sans IA : deux mots de la même nature (`pos`) hors de l'histoire,
choisis par un hachage stable de l'histoire et du mot, et la place de la bonne réponse vient du même hachage. Le
même mot donne donc toujours les mêmes choix, ce qui permet au serveur de juger la réponse. Le pré-test n'est posé
qu'une fois par histoire : répondu (même en partie) ou passé (`phase: "skip"`, une ligne `ref "-"`,
`choice -1`), il ne revient plus (`pretest` vide) et un second envoi reçoit 409. Pas de pénalité : la
réponse s'affiche, juste ou non, avec « Tu le croiseras dans l'histoire. » ; les mots devinés sont marqués d'un petit
point dans le texte. Moins de deux mots inconnus : une seule question, ou pas de pré-test. « Passer » est toujours là.

**Quiz, après l'histoire.** Trois questions à choix multiple (trois choix), écrites hors ligne dans le JSON de
l'histoire, en français et en anglais : deux sur ce qui se passe, une sur un mot (`kind: "word"`). Chaque question
indique le segment où se trouve la réponse (`seg`). Le résultat est une phrase chaleureuse, jamais des points :
« 3 sur 3, rien ne t'a échappé. », ou « 2 sur 3. Une réponse t'a échappé : » suivi, pour chaque question manquée,
de la bonne réponse et d'un lien « Relire la phrase » qui fait défiler jusqu'à la phrase et l'allume un instant.

**Format du contenu** (validé par `app/content/schema.py`) :

```json
"quiz": [
  {"kind": "story", "q_fr": "...", "q_en": "...", "choices_fr": ["a", "b", "c"], "choices_en": ["a", "b", "c"],
   "answer": 1, "seg": 42}
]
```

Exactement trois questions dont une seule `word`, trois choix distincts par langue, `answer` entre 0 et 2, `seg`
dans le texte.

**Réponses.** Nouvelle table `story_answers` (`user_id`, `story_id`, `phase` `pre`|`post`, `ref` : slug du mot ou
numéro de question, `choice`, `correct`, `created_at`), remplie par `POST /api/stories/{slug}/answers`
`{phase: "pre" | "post" | "skip", answers: [{ref, choice}]}`, qui juge côté serveur et renvoie `{results: [bool], right, total}`. Une table
plutôt que des événements : les réponses sont des données d'apprentissage gardées comme `answer_logs`, sans la purge
de 180 jours. Le serveur ajoute aussi un événement `pretest_done` ou `quiz_done` (`props: {right, total}`) pour le
tableau de bord du Labo. Migration additive (une table, deux colonnes JSON nullables sur `stories`) : la version
précédente ne les lit pas.

## 3. Le mystère du jour (`mystery`)

Une question de curiosité par histoire, écrite hors ligne (`mystery: {q_fr, q_en, a_fr, a_en, seg}`), dont la réponse
est dans une phrase qui n'est pas la première du texte (vérifié par le schéma).

- **Pré-test** : la bande n'apparaît qu'avec la lecture, jamais pendant « Devine ! », car la question peut donner le
  sens d'un mot à deviner (« Ken n'a pas de parapluie » et 傘).
- **Accueil** : tant que la séance du jour n'est pas faite, une carte « 謎 Le mystère du jour » montre la question
  de l'histoire du jour (`session.story.mystery`) : « La réponse se cache dans l'histoire du jour. »
- **Histoire** : la question reste en haut du texte, sur une bande de papier. Quand la phrase-réponse est restée
  deux secondes et demie dans le haut de l'écran (ou quand la lecture audio y arrive), elle s'allume en or et une
  petite note s'ouvre juste après : « 謎 Trouvé ! » et la réponse. Annoncée aux lecteurs d'écran (`aria-live`).
- **Fin** : la carte de fin rappelle la question et la réponse.

Événements : `mystery_seen` (accueil), `mystery_found` (dans l'histoire).

## Preuves (pour les fiches du Labo)

- Furigana : Satori Reader n'en met que sur les kanji inconnus ; pas d'étude contrôlée sur les furigana.
- Pré-test et quiz : `idees-recherche.md` cite une revue de 2023 sur le pré-questionnement (Educational
  Psychology Review, https://link.springer.com/10.1007/s10648-023-09814-5), que la fiche du Labo cite, et Hulme et
  Rodd (2021) pour le test juste après la lecture.
- Mystère : Gruber, Gelman et Ranganath (2014), la curiosité éveillée par une question aide à retenir la réponse.

## Hors de cette tranche

Le coup d'œil sur un mot effacé n'est pas encore envoyé à FSRS comme signal d'oubli (la recherche le propose) : on
le compte d'abord, on décidera avec les données.
