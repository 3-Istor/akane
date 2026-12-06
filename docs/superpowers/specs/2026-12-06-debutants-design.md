# Débutants : écran d'arrivée, test des kana et chemin des kana

Date : 2026-12-06. Branche `debutants`. Statut : livré dans la PR « Débutants : écran d'arrivée, test des kana et
chemin des kana ».

## Le problème

Akane a été conçue pour Brian, qui lit les kana. Un ami qui a tout oublié, même les hiragana, l'a essayée : pas de
chemin pour lui, et le test de positionnement (« Connais-tu ce mot ? », 50 mots par fréquence, auto-évalués) l'a mis
en échec : « Non, je n'arrive même pas à le lire ». Il faut un chemin pour les débutants **sans rien changer pour un
apprenant qui lit les kana** : son accueil, sa séance et son test de positionnement restent ceux d'avant.

## Ce qui ne change jamais pour un apprenant qui lit les kana

- La migration `0037` met `users.kana_level = 'kana'` sur chaque compte existant qui a fini le positionnement, et
  `users.level_offer = 'past'` sur ceux qui ont 100 révisions ou plus (Brian) : leur `GET /api/me` ne compte jamais
  leurs révisions. `kana_path.on_path(user)` est faux
  pour eux : la séance (`POST /api/session/start`), l'accueil (`home.kana` est `null`), le test de positionnement, Mon
  bilan, le digest de nuit (`kana` est `null`) et les écrans avancés sont exactement ceux d'avant.
- L'aide en rōmaji et la ligne « S'ouvre quand tu lis les hiragana » ne se dessinent que pour un apprenant du chemin ;
  pour les autres, le petit morceau `components/debut/Lazy.jsx` ne charge rien de plus.
- Le tableau des kana (`#/kana/tableau`, dernier de l'onglet Pratiquer) est ouvert à tous, en lecture seule, et ne crée
  aucune carte. `GET /api/kana` (le chemin lui-même) répond 409 hors du chemin.

## L'écran d'arrivée : « Où en es-tu ? »

Montré automatiquement à un compte qui n'a **pas fini le positionnement** et n'a jamais choisi son niveau : un nouveau
compte, ou un compte existant laissé au début du test (le cas de l'ami de Brian, qui n'avait pas pu le finir ; la
migration ne lui donne aucun niveau) (`needs_onboarding` de `GET /api/me`), en tête de `#/placement` (`components/debut/Onboarding.jsx`) :

| Réponse | Valeur | Suite |
|---|---|---|
| Je pars de zéro | `zero` | pas de test : `placement_done` passe à vrai, « Bienvenue ! » puis le chemin des kana |
| Je lis un peu les hiragana | `hira` | le test des kana de deux minutes, puis les mots qu'il sait lire |
| Je lis bien les kana | `kana` | le test de mots, comme avant |
| Je connais quelques kanji | `kanji` | le test de mots, comme avant |
| J'ai un niveau JLPT (N5 à N1) | `n5`..`n1` | le test de mots, comme avant (le niveau est gardé, rien d'autre ne le lit encore) |

`PUT /api/me/level {level}` l'enregistre une fois (`users.kana_level`, `users.level_set_at`) ; 409 ensuite.
Interprétation retenue : le test des kana est pour « Je lis un peu les hiragana » ; celui qui dit connaître des kanji ou
un niveau JLPT lit les kana (sinon il dirait « un peu »).

### L'offre aux comptes existants qui débutent

L'ami de Brian avait déjà un compte. Règle choisie : un compte existant reçoit une offre discrète, qu'il peut refuser,
quand **il a fait le positionnement, n'a jamais choisi son niveau lui-même, n'a pas encore répondu à l'offre, et a
moins de 100 révisions enregistrées** (`review_logs`, compté avec un `LIMIT 100`, seulement quand les autres
conditions tiennent : `kana_path.offer_eligible`). Le nombre de révisions dit mieux qu'une date de création si
quelqu'un a vraiment pratiqué ; Brian, avec des milliers de révisions, ne la voit jamais.

- `GET /api/me` (et le `me` de `GET /api/home`) donne `level_offer: true` ; la carte de l'accueil
  (`components/debut/LevelOffer.jsx`, son propre morceau) dit « Tu veux indiquer ton vrai niveau ? On peut refaire le
  test de positionnement. » avec « Indiquer mon niveau » et « Non merci ».
- `POST /api/me/level-offer {action: accept | dismiss}` (la même réponse une deuxième fois ne change rien ; 409 pour
  l'autre ou quand l'offre n'est pas faite ; un compte qui atteint 100 révisions passe à `past` une fois pour toutes) : `users.level_offer`
  devient `accepted` ou `dismissed`. Accepter ouvre l'écran d'arrivée puis un nouveau positionnement ; il **garde
  toutes les cartes et toutes les révisions** (`submit_placement` n'ajoute que les cartes manquantes, jamais ne
  supprime) ; « Je pars de zéro » ou « Je lis un peu les hiragana » ouvrent le chemin des kana.
- Le drapeau et les deux routes sont côté serveur : une autre branche (`nouveautes`, l'écran des nouveautés) peut
  montrer la même offre.

## Le test de positionnement, plus fidèle

1. **Le test des kana** (`components/debut/KanaCheck.jsx`, logique pure `lib/kanaCheck.js`) : un kana, quatre sons en
   rōmaji et « Je ne sais pas ». Par lignes (hiragana de base, puis dakuten et handakuten : 13 lignes) : deux kana
   d'une ligne ; deux justes, un troisième ; trois justes, toute la ligne est lue. Un raté parmi eux : chaque autre
   kana de la ligne est demandé et compte pour lui-même. Les deux premiers ratés : la ligne n'est pas lue. Deux
   lignes ratées de suite, ou 40 questions, et le test s'arrête (deux minutes au plus). Jugé sur l'appareil comme le
   test de mots (c'est une auto-évaluation) ; `POST /api/kana/check {read}` donne à chaque kana lu une carte de son
   déjà en révision (notée Easy sans journal, comme les mots connus du positionnement) : il n'est jamais réenseigné.
2. **Le test de mots** : pour un apprenant du chemin, `GET /api/placement` ne propose que des mots dont la lecture est
   faite de kana qu'il lit (`kana_path.placement_pool`), et une quatrième réponse, « Je n'arrive pas à le lire ».
   Trois de ces réponses arrêtent le test gentiment (`CANT_READ_STOP`) : les réponses déjà données sont envoyées, puis
   « On commence par les kana » et le chemin des kana.

## Le chemin des kana

### Le contenu

`backend/content/kana/kana.json`, écrit pour Akane, lu à l'exécution et vérifié par `app/content/kana.py` dans la
synchronisation (ordre hiragana puis katakana, clés uniques, une astuce pour chaque hiragana de base et seulement eux,
le hiragana de chaque katakana, les sosies enseignés, deux mots d'exemple au moins par règle, aucun tiret long).
35 leçons, 211 clés :

- **Hiragana** : les lignes あ か さ た な は ま や ら わ (avec を et ん) ; puis が ざ, だ ば (dakuten), ぱ
  (handakuten) ; puis les yōon (きゃ しゃ ちゃ ; にゃ ひゃ みゃ りゃ ; ぎゃ じゃ びゃ ぴゃ) ; puis deux règles : le petit
  っ et les voyelles longues, chacune vérifiée sur des mots d'exemple (きって, がっこう, おかあさん...).
- **Katakana**, après tous les hiragana : les mêmes lignes, chacune enseignée **par contraste** avec son hiragana
  (affiché à côté) et une note qui dit ce qui les distingue (シ et ツ, ソ et ン ont leur propre note), et des **mots
  d'emprunt** (コーヒー, テレビ, ケーキ, ラーメン, ホテル, パン...). Pas d'astuce : des astuces
  classiques de katakana n'ont montré aucun bénéfice (Matsunaga 2009, J. NCOLCTL 6). Puis la règle du trait ー.
- **Les astuces des hiragana** : une phrase courte par kana, toujours étiquetée « Astuce », qui relie un mot-clé
  français au son (« **ca**nif » pour か, « **chi**gnon » pour し, « **cou**de » pour く) et une image à la forme.
  Image et son aident les apprenants de langue à écriture latine, surtout au rappel différé (Quackenbush et Ohso 1983,
  « Hiragana in 48 minutes » ; Matsunaga 2003, 世界の日本語教育 13). Elles sont **originales**, jamais copiées de
  Tofugu, de « Hiragana in 48 Minutes » ni d'une autre série publiée ; là où une image courante existait (le « yak »
  de や, le « tsunami » de つ, le « non » de の), on en a pris une autre. La liste complète est dans la PR pour la
  relecture de Brian. Une version anglaise suit pour l'interface en anglais.
- **Le dessin** : pas d'illustration générée. Une astuce est une fiche typographique en papier découpé
  (`KanaCard` de `components/kana/KanaLesson.jsx`) : le kana très grand à l'encre vermillon, ombré, sur un disque de
  papier ; son son ; l'astuce avec son mot-clé en gras vermillon. Dessiner 46 images reconnaissables par script n'était
  pas faisable proprement dans `tools/art/` ; la fiche reste lisible sans image et pourra en recevoir une plus tard.

### Les cartes

Table `kana_cards` (migration `0037`, chaînée sur `0036`) : une carte FSRS par apprenant, kana et mode, **à part des
cartes de mots** (jamais dans les mots retenus, Mon bilan, `review_logs` ni le plafond de la séance) :

- `sound` (reconnaissance) : le kana montré, son son choisi parmi quatre rōmaji (les sosies d'abord comme
  distracteurs), jugé par le serveur (`POST /api/kana/answers`) ; juste : Good, faux : Again. Une règle est
  demandée sur un de ses mots d'exemple (`q`). Un kana est **lu** quand sa carte de son est en révision (deux
  réponses justes : la leçon puis le tour mélangé de la même séance, ou le test des kana).
- `write` (production) : le son donné (rōmaji, et le son quand il existe), le kana écrit à la main dans le carré
  d'Écrire (KanjiCanvas sur l'appareil, crédit affiché) ; « Me montrer » dessine son ombre et plafonne la note à Hard
  (sur le serveur). Une carte d'écriture naît le lendemain du jour où un kana de base est lu, 5 par jour au plus.
  Pas d'écriture pour les yōon ni les règles.

### La journée

`GET /api/kana` (`kana_path.today`, idempotent pour le jour de Paris comme la séance) : les cartes dues (son puis
écriture, les plus en retard d'abord), puis les leçons nouvelles du jour, créées une fois :

- **15 nouveaux kana par jour** au plus tant que les hiragana s'apprennent (choix de Brian), par lignes entières ;
  une leçon d'un jour précédent jamais commencée revient d'abord, seule ; rien de nouveau quand 40 révisions attendent.
- Les katakana commencent quand **tous** les hiragana sont lus, 5 par jour (une ligne), à côté des mots.
- L'écran (`#/kana`, `screens/KanaPath.jsx`, une activité ; ordre dans `lib/kanaPath.js`) : les révisions, puis chaque
  ligne nouvelle enseignée kana par kana (`KanaLesson`) puis demandée, puis tous les nouveaux kana redemandés mélangés,
  puis les premières écritures ; un raté revient en fin de file, deux fois au plus. À la fin : les lignes lues, et
  « Découvrir mes premiers mots » quand des mots s'écrivent déjà avec ses kana ; sinon « Terminer pour aujourd'hui »
  enregistre le jour (`POST /api/session/complete`, la lanterne s'allume : le chemin est la séance d'un débutant).

### Les premiers mots, tôt

Dès qu'une ligne est lue, la séance propose des mots écrits seulement avec des kana lus
(`kana_path.readable_word`) : tant que les hiragana ne sont pas tous lus, seulement des mots sans kanji (117 des
706 mots d'Akane ; ありがとう, いい, ここ...) ; ensuite, aussi les mots à kanji dont la lecture est faite de kana lus
(leur carte montre la lecture). Le filtre s'applique au quota de nouveaux mots de `POST /api/session/start`, au plan
de nuit, aux mots cherchés et au quartier à découvrir ; les cartes dues ne changent pas.

### Les sons

Un fichier par son, dit depuis son hiragana par 四国めたん : `akane_voice.py build --only kana` écrit
`audio/kana/<nom>.m4a`, `make_index.py` écrit `audio/kana/index.json`. Un katakana partage le fichier de son
hiragana. Tant que l'index n'existe pas, les écrans des kana marchent sans son et n'affichent **aucun** bouton
(`useKanaSounds`). Le mode d'emploi pour la workstation : `tools/voice/prompt-kana.md` (branche `audio-kana`).

## L'aide en rōmaji qui s'efface

Choix de Brian : « oui, qui s'efface ». Pour un apprenant du chemin seulement, un petit bouton « Rōmaji » sous un mot
japonais (le recto et le verso des cartes de la séance, la glose d'un mot d'une histoire, la glose d'un épisode)
montre le mot avec **en rōmaji seulement les kana qu'il ne lit pas encore** ; les kana lus restent en kana. Il
s'efface donc kana par kana, et disparaît quand tout le mot est lu. Jamais pour un apprenant qui lit les kana.

Convertisseur Hepburn modifié, testé (`lib/romaji.js`) : yōon (きょう kyō, しゃ sha, ちゃ cha, じゅ ju), petit っ
(きって kitte, まっちゃ matcha), ん (n, n' devant une voyelle ou y : きんえん kin'en), voyelles longues (おう, おお ō,
うう ū, ああ ā, ー : コーヒー kōhī ; えい reste ei ; limite assumée : le う final d'un verbe en -ou devient ō), katakana
étendus (ティ ti, ファ fa...), particules は wa, へ e, を o quand le jeton est une particule (dans une histoire : un
segment sans glose). Les kana sont découpés comme le serveur (`units` des deux côtés).

## Le reste de l'appli pour un débutant

Pas de refonte. L'atelier des composants, les jumeaux, le cap JLPT, les scènes, Écrire et les épisodes affichent en
haut une ligne douce « S'ouvre quand tu lis les hiragana. Tu peux déjà jeter un œil. » avec le lien vers le chemin ;
l'écran reste entier et utilisable, jamais un mur. Le monde reste ouvert après la séance (Kon salue un débutant comme
les autres). L'accueil d'un débutant : le bouton de la séance devient « Le chemin des kana » (« 15 nouveaux kana ·
3 révisions ») et mène à `#/kana` ; une ligne discrète dessous, « Hiragana : 3 lignes sur 18 », jamais un score.
Une fois les hiragana lus, la séance redevient celle des mots et un lien « Katakana du jour » apparaît quand il y en a.

Le digest de nuit gagne `kana` (`null` hors du chemin) : niveau, kana lus, lignes et kana lus par écriture,
`hiragana_done`, cartes dues, oublis sur 14 jours. La fiche du Labo « Le chemin des kana » (en place) donne les deux
sources.

## API

| Route | Rôle |
|---|---|
| `GET /api/me` | gagne `kana_level`, `kana_path`, `needs_onboarding`, `level_offer`, `hiragana_done` |
| `PUT /api/me/level` | « Où en es-tu ? », une fois (409 ensuite) |
| `POST /api/me/level-offer` | accepter ou refuser l'offre (409 hors offre) |
| `GET /api/kana` | la journée de kana (409 hors du chemin) |
| `POST /api/kana/answers` | `{char, mode, choice?, q?, ok?, shadow?}` -> `{ok, answer, known, due}` (404 carte inconnue, 422 réponse incomplète, 409 hors du chemin) |
| `GET /api/kana/known` | les kana lus, pour l'aide en rōmaji |
| `GET /api/kana/table` | toutes les leçons et les kana lus (pour tous) |
| `GET /api/kana/check`, `POST /api/kana/check` | le test des kana (409 hors du chemin) |
| `GET /api/home` | gagne `kana` (`null` hors du chemin) |

Événement `kana_open`. Aucun point, aucune série.

## Migration

`0037` (chaînée sur `0036`) : `users.kana_level`, `users.level_set_at`, `users.level_offer` (nullables), le
remplissage `kana_level = 'kana'` de chaque compte existant, et la table `kana_cards`. Rien que la version
précédente lise ; un compte créé par l'ancien code pendant la mise en production n'a pas de niveau, donc reçoit
l'écran d'arrivée (ou l'offre s'il a déjà fait le positionnement). Si la branche `calendrier` pose une `0037` avant,
renuméroter et rechaîner celle-ci.
