# Mon bilan

3 décembre 2026, chantier G. Brian veut une vraie analyse de son apprentissage, suivie dans le temps, utile à lui
(il aime les chiffres, il veut voir les problèmes nommés, en grand et en petit) et à une IA qui la lit (la boucle de
nuit, `get_learner_digest`, et Claude dans son navigateur). Jusqu'ici l'API ne donnait que des totaux
(`GET /api/stats`, `/api/pitfalls`, `/api/admin/usage`).

Ni série, ni points, ni classement, aucun chiffre comparé à d'autres apprenants, aucune IA à l'exécution. Le bilan
ne montre que les données de l'apprenant lui-même. **Pas de migration** : tout ce qu'il faut est déjà enregistré
(voir « Les signaux »).

## Ce que Brian a dit (prod, après 3 jours)

43 révisions, 84 cartes en route, 0 mot retenu ; 102 recherches dans les histoires (女の人 10 fois, 日曜日 5, お茶 5,
入れる 4, 急須 4) ; aucun piège ; l'écriture faite 3 fois sans aucun raté. Ses mots :

- les jours de la semaine : il voit la forme mais confond quel jour c'est ; appris une fois, vite oubliés ;
- les compteurs : on compte autrement selon l'objet, il confond 二 (に) et 二つ (ふたつ) et bien d'autres ;
- des mots dont il connaît le son et les furigana (おんなのひと) mais pas encore le kanji.

## Ce que dit la recherche (vérifié le 3 décembre 2026)

Seules les affirmations lues dans la source sont gardées ici.

1. **FSRS : stabilité, difficulté, récupérabilité.** La récupérabilité R est la probabilité de rappel ; la stabilité
   S est l'intervalle pour lequel R = 90 % ; la difficulté D est entre 1 et 10. Courbe de FSRS-6 :
   `R(t,S) = (1 + factor·t/S)^(-w20)` avec `factor = 0.9^(-1/w20) - 1`, `w20` la décroissance apprise
   (0.1542 par défaut dans `fsrs==6.3.4`, la version d'Akane).
   Source : *The Algorithm*, wiki open-spaced-repetition, https://github.com/open-spaced-repetition/awesome-fsrs/wiki/The-Algorithm
2. **Rétention voulue, rétention réelle, récupérabilité moyenne.** La rétention voulue est ce qu'on vise au moment où
   la carte est due ; la rétention réelle est ce que l'historique montre ; « plus elles sont proches, mieux c'est ».
   La récupérabilité moyenne (toutes les cartes, aujourd'hui) est plus haute et ne se compare pas à la rétention
   voulue (environ 94,7 % pour 90 % voulus). Source : Expertium, *Retention*, https://expertium.github.io/Retention.html
3. **Charge de travail.** « Une rétention plus haute donne des intervalles plus courts et plus de révisions par
   jour » ; au-dessus de 90 % la charge monte très vite. Avec peu de révisions (« moins de quelques centaines »),
   FSRS ne peut pas ajuster ses paramètres ; des matières très différentes gagnent à avoir leurs propres réglages.
   Source : manuel d'Anki, *Deck Options*, https://docs.ankiweb.net/deck-options.html ; la courbe charge/rétention
   a un minimum (wiki *The optimal retention*, https://github.com/open-spaced-repetition/fsrs4anki/wiki/The-optimal-retention).
4. **Sangsues (leeches) et oublis (lapses).** Anki appelle sangsues « les cartes qu'on oublie sans cesse », marquées
   à 8 oublis par défaut, et conseille de les reformuler (scinder, moyen mnémotechnique, cartes liées), de les
   supprimer, ou, pour des éléments qu'on confond, d'en apprendre un d'abord. Source : https://docs.ankiweb.net/leeches.html
5. **Le temps de réponse.** « Le temps de réponse est un indicateur utile de la difficulté de rappel », donc de la
   force d'apprentissage du moment, avec la réserve qu'il reflète aussi l'attention ; un espacement adaptatif fondé
   sur temps et justesse a fait mieux que des calendriers fixes. Source : Mettler, Massey et Kellman (2016),
   *A comparison of adaptive and fixed schedules of practice*, JEP: General 145(7), https://kellmanlab.psych.ucla.edu/wp-content/uploads/sites/357/2025/09/mettler_massey_kellman_2016.pdf
6. **Confiance et erreurs « sûres ».** Les erreurs commises avec une grande confiance sont plus facilement corrigées
   après le bon retour (effet d'hypercorrection), parce que la surprise attire l'attention. Source : Butterfield et
   Metcalfe (2006), *Metacognition and Learning* 1, 69-84, https://link.springer.com/article/10.1007/s11409-006-6894-z
7. **Mots apparentés appris ensemble.** Tinkham (1993) et Waring (1997) : apprendre des ensembles de mots liés par le
   sens est plus difficile que des mots sans lien (cité par Webb, *Reading in a Foreign Language* 19(2), 2007,
   https://www2.hawaii.edu/~readfl/rfl/October2007/webb/webb.pdf). Tinkham (thèse de 1994, https://ideals.illinois.edu/items/19069) :
   les grappes sémantiques sont plus dures, les grappes thématiques (autour d'un même sujet) plus faciles.
   Nakata et Suzuki (2019, en ligne en 2018), 133 étudiants japonais : **pas de différence significative au post-test**
   entre mots liés et non liés, mais **plus d'erreurs d'interférence** pour les mots liés, surtout appris en bloc ;
   dans le corps de l'article, l'espacement réduit ces erreurs entre mots d'un même ensemble. Nuance du résumé :
   contrairement à l'hypothèse des auteurs, l'espacement a plus profité aux scores des mots non liés qu'à ceux des
   mots liés. Source (*Studies in Second Language Acquisition*, DOI 10.1017/S0272263118000219) :
   https://www.cambridge.org/core/product/F58BA8D70385603B9C42E408BFCB8A10 . Donc : les jours de la semaine
   (sept mots du même ensemble, tous en 〜曜日) sont un cas d'école d'interférence, et le remède mesuré est
   l'espacement, pas le bloc.
8. **Reconnaître et produire.** Laufer et Goldstein (2004) trouvent une hiérarchie : le rappel actif est le plus
   difficile, la reconnaissance passive la plus facile (rapporté par Mochizuki, *Receptive and productive knowledge
   of frequent and infrequent vocabulary*, https://reitaku.repo.nii.ac.jp/record/346/files/%E3%83%AC%E3%83%B4%E3%83%A5%E3%83%BC%E2%84%961%EF%BC%98%20%20MOCHIZUKI%2C%20Masamichi.pdf).
   Pour Akane : connaître le son et le sens d'un mot n'est pas savoir lire son kanji ; c'est un écart attendu, pas
   un échec.

Non retenu, faute de source lue : une courbe d'oubli « par catégorie » fiable avec si peu de données. Avec quelques
dizaines de révisions, on montre la courbe observée par tranche d'intervalle à côté de la prédiction de FSRS, avec
les effectifs, et le bilan dit « pas encore assez de révisions » sous 5 révisions par tranche.

## Les signaux (tout existe déjà)

| Signal | Où |
|---|---|
| Note, état avant, stabilité et échéance après, **durée en ms** | `review_logs` (`duration_ms` est envoyé par `Session.jsx` depuis la v0.2 : du moment où la carte est montrée à la première note) |
| Stabilité, difficulté, état, dernière révision, vérifiée | `cards` |
| Lecture tapée, verdict, confusion, **sûr·e ou je tente**, premier essai avant indice | `answer_logs` (même `card_id`, même instant que la révision) |
| Recherches de lecture ou de sens, dans une histoire ou en coup d'œil pendant la séance | `lookup_logs` (`story_id` vide pour le coup d'œil) |
| Devinettes avant histoire | `story_answers` (`phase = pre`, `ref` = slug) |
| Dojo par contraste, JLPT par section, kanji ratés à l'écrit, jumeaux, scènes | `ear_trials`, `jlpt_responses`, `writing_chars`, `twin_rounds`, `scene_practice` |
| Thème d'un mot | `items.tags` (le premier tag qui n'est pas `jlpt-*`, un par fichier `backend/content/words/*.json`) |

Réserve sur la latence : `duration_ms` va de l'affichage à la note, donc il compte aussi le temps de lire le dos (et
de taper, pour une carte de lecture). On ne le compare donc qu'à lui-même (même genre de carte, même apprenant), en
médiane, sur les réponses justes, plafonné à 60 s. Un temps « jusqu'au retournement » serait plus propre ; il
demanderait une colonne et une migration, laissées pour plus tard tant que la médiane suffit.

## Les mesures et leur grain

Fenêtres : 30 jours pour les taux, 14 jours pour les recherches, 12 semaines pour les tendances, journées de Paris.
« Juste » = note 2 à 4 (comme Anki et la rétention de `GET /api/stats`).

### Macro (vue d'ensemble)

- **Mots retenus par semaine** (12 semaines) : retenu au soir de la semaine si la dernière révision avant ce moment
  laisse une stabilité ≥ 21 j et qu'une note ≥ 3 a déjà été donnée (même règle que `srs.is_solid`).
- **Rétention réelle par semaine** (révisions en état Review) contre la cible de 90 %, sens et lecture à part.
- **Révisions et oublis par jour** (30 jours) et **minutes par jour** (somme des durées plafonnées).
- **Charge à venir** : cartes dues par jour sur 14 jours (les cartes en retard comptent pour aujourd'hui).
- **Où en sont les cartes** : nouvelles, < 1 j, 1 à 7 j, 7 à 21 j, retenues (stabilité).
- **Mémoire estimée aujourd'hui** (récupérabilité moyenne, FSRS), avec la mise en garde de la source 2.
- **Courbe de l'oubli** : justesse observée par tranche de jours depuis la révision précédente (0-1, 2-3, 4-7, 8-14,
  15-30, 31+) à côté de la récupérabilité que FSRS prévoyait (stabilité de la révision précédente).

### Méso (par famille, par genre de carte, par exercice)

- **Familles** : les 12 thèmes du contenu, plus quatre familles fines qui recoupent ce que Brian décrit : les jours de
  la semaine (`*youbi`), les compteurs (`pos = compteur`), les nombres (`pos = nombre`), le temps relatif
  (hier, demain, la semaine prochaine…, liste fixe). Par famille : mots rencontrés, retenus, révisions sur 30 j
  (sans la toute première de chaque carte, qui est une présentation), taux d'« À revoir », oublis, sangsues,
  recherches sur 14 j, lectures fausses. **Fragile** si au moins 6 révisions, au moins 3 « À revoir » et un taux
  ≥ max(25 %, 1,5 × le taux de l'apprenant), ou au moins 5 recherches sur 14 j. « Peu de données » sous 6 révisions.
- **Sens et lecture** (reconnaissance et production de la lecture) : rétention réelle, taux d'« À revoir »,
  stabilité médiane, temps médian des réponses justes, retenues et en route.
- **Sûr·e ou je tente** (erreur dorée) : justesse quand sûr·e, justesse quand on tente, erreurs dorées ; **indice** :
  essais rattrapés après l'indice.
- **Autres exercices** : dojo par contraste, JLPT par section (exercices), kanji ratés à l'écrit, jumeaux, scènes.

### Micro (par mot)

Une ligne par mot rencontré (une carte, une recherche ou une erreur) : pour chaque carte (sens, lecture) l'état, S,
D, R aujourd'hui, échéance, révisions, « À revoir », oublis (note 1 depuis l'état Review, comme Anki), dernière
note, temps médian ; recherches (14 j et total, lecture ou sens, histoire ou coup d'œil) ; lectures fausses, erreurs
dorées, confondu avec ; ratés à l'écrit de ses kanji. Étiquettes, chacune avec sa raison :

- `leech` (sangsue) : ≥ 3 oublis, ou ≥ 4 « À revoir » hors première présentation. Plus tôt qu'Anki (8), parce qu'ici
  on aide, on ne suspend rien.
- `confused` : une lecture tapée qui est celle d'un autre mot (`confused_with`), ou une erreur dans une manche de
  jumeaux.
- `looked_up` : cherché 3 fois ou plus dans les histoires en 14 jours et pas encore retenu (la règle de la séance).
- `sound_not_kanji` (le son est là, pas encore le kanji) : un mot écrit en kanji dont le sens va bien (carte de sens
  sans oubli, dernière note ≥ 3) mais qui montre l'une de ces traces : lecture regardée 2 fois ou plus (coup d'œil ou
  histoire), carte de lecture en peine (oubli ou ≥ 2 « À revoir »), lecture tapée fausse 2 fois, kanji raté 2 fois à
  l'écrit ; ou un mot cherché 3 fois dans les histoires alors que sa carte de sens va bien.
- `slow` (hésitant) : au moins 3 réponses justes et un temps médian ≥ 2 × la médiane de l'apprenant pour ce genre
  de carte.
- `golden` : au moins une erreur dorée.

**Fiche d'un mot** : la ligne, son historique complet (journal filtré), ses recherches datées (histoire), ses
confusions.

### Une phrase pour agir

Chaque vue donne, quand quelque chose est faible, une phrase simple (codes calculés par le serveur, textes dans
`i18n`, jamais de honte, jamais de comparaison) :

- jours de la semaine fragiles : chaque jour vient d'un élément (月 lune, 火 feu, 水 eau, 木 arbre, 金 or, 土 terre,
  日 soleil) ; les réviser espacés, pas tous d'un coup, et dire le jour d'aujourd'hui chaque matin ;
- compteurs fragiles : apprendre la paire « nombre + compteur » d'un bloc (ふたつ, ふたり, にほん) plutôt que le
  chiffre seul ; les jumeaux et les histoires les remettent en contexte ;
- nombres, temps relatif, autre famille : ces mots se ressemblent, Akane les espace déjà, la liste montre lesquels ;
- sangsues : les reprendre une à une (fiche du mot, kanji, phrase d'exemple), sans en ajouter de nouveaux ce jour-là ;
- cherchés sans être retenus : ils passent maintenant en premier dans la séance ;
- le son sans le kanji : regarder le kanji (page kanji, écrire), c'est l'écart normal entre reconnaître et lire ;
- erreurs dorées : ce sont celles qui se corrigent le mieux, les revoir dans le carnet de Kon ;
- rétention sous 85 % sur au moins 20 révisions : baisser les mots nouveaux par jour quelques jours ;
- charge : un pic à venir est annoncé avec son jour.

## API (données de l'apprenant seulement)

- `GET /api/bilan` : la vue d'ensemble, les familles, sens et lecture, sûr·e/je tente, la courbe, les autres
  exercices, les conseils (`advice`: `[{code, …}]`), et les compteurs d'étiquettes.
- `GET /api/bilan/words` : toutes les lignes de mots (le filtre se fait dans l'appli).
- `GET /api/bilan/words/{slug}` : la fiche d'un mot avec son historique ; 404 pour un mot inconnu.
- `GET /api/bilan/journal?before=&limit=&item=` : le journal des révisions, du plus récent au plus ancien, par pages
  (`limit` 50 par défaut, 200 au plus ; `next_before` pour la page suivante) : carte, genre, note, état avant,
  stabilité après, intervalle donné, jours écoulés, durée, lecture tapée et verdict, sûr·e ou je tente, premier essai
  avant l'indice, confusion.
- `GET /api/bilan/export` (`?download=1` pour un fichier) : un JSON compact pour une IA : réglages, tout ce qui
  précède, les mots en lignes courtes, les 300 dernières révisions, une légende des clés. Jamais de texte écrit à
  d'autres (place, idées, journal d'expédition) ni de nom ; les lectures tapées n'y sont que si elles sont en kana.

Toutes les requêtes filtrent sur l'utilisateur de la requête : il n'existe aucun paramètre d'utilisateur.

### La boucle de nuit

`get_learner_digest` gagne une clé `bilan`, courte (chiffres et ids seulement) : familles fragiles
(`f`, `n`, `again`), sangsues (ids), cherchés sans être retenus (`[id, n]`), sûr·e/je tente (`[n, ok]`), temps
médian par genre. Le digest reste sous 1 500 jetons (test existant).

### Recherches → séance

Un mot cherché 3 fois ou plus dans les histoires en 14 jours et pas encore retenu (sa carte de sens n'est pas
retenue) passe en premier : parmi les cartes dues (jamais une carte qui n'est pas due), après le plan de la nuit et
la veillée, qui gardent la priorité ; parmi les mots nouveaux, après ceux du plan, dans le même quota
(`app/services/lookups.py`, `pressing_item_ids`).

### Admin

`DELETE /api/admin/users/{id}` (seuls `ADMIN_USER_IDS`, 403 sinon ; 409 pour soi-même ; 404 inconnu ; 204) supprime
l'utilisateur et toutes les lignes qui lui appartiennent, dans toutes les tables : chaque colonne qui pointe vers
`users.id` (lu dans les métadonnées SQLAlchemy, donc une table future est prise en compte), les votes et réactions
des autres sur ses idées et ses activités, et `messages.deleted_by` remis à vide. Pour retirer un compte en double.

## Écran (`#/bilan`, depuis Progrès et le Labo)

L'entrée est la première carte de Progrès, juste sous le titre (retouche du 05/12/2026 : en bas des cartes, Brian ne
la trouvait pas et croyait l'écran jamais fait).

`frontend/src/screens/Bilan.jsx`, logique pure dans `frontend/src/lib/bilan.js`, graphiques en SVG simple
(`components/bilan/Charts.jsx`) aux couleurs de l'appli (papier, indigo, vermillon). Quatre onglets :

1. **Vue d'ensemble** : chiffres clés, mots retenus par semaine, rétention réelle par semaine avec la cible,
   révisions par jour (les « À revoir » en vermillon), charge à venir, où en sont les cartes, courbe de l'oubli,
   sens et lecture, sûr·e/je tente, autres exercices, conseils.
2. **Par famille** : une ligne par famille (fragile en premier) avec sa barre de justesse et sa phrase.
3. **Mots** : filtres (tous, sangsues, confondus, souvent cherchés, le son sans le kanji, hésitants, dorés), tri par
   difficulté, chaque ligne ouvre la fiche.
4. **Fiche du mot** (`#/bilan/mot/<slug>`) : cartes, étiquettes et raisons, historique, recherches.

Plus « Copier pour une IA » et « Télécharger » (l'export) et le lien vers le journal complet (`#/bilan/journal`).
