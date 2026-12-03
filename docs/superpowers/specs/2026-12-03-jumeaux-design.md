# Les jumeaux : distinguer les mots qui se ressemblent

Lot du 3 décembre 2026, en test au Labo (interrupteur `twins`, allumé par défaut). Reprend l'entrée de la feuille de
route « v0.2.1 : exercices de choix entre deux mots confondus ».

## Le problème

Brian mélange les mots qui partagent un kanji : 先生 / 学生 / 学校, 朝ご飯 / 昼ご飯 / 晩ご飯, 今日 / 今年 / 今月. Les
cartes FSRS les montrent un par un, jamais côte à côte : rien n'oblige à chercher ce qui les sépare.

## Ce que dit la recherche

- Entrelacer aide surtout quand il faut trouver les différences entre des catégories très proches, faciles à
  confondre (hypothèse du contraste discriminant ; méta-analyse de Brunmair et Richter, 2019). L'article de Memory &
  Cognition de 2016 sur l'entrelacement et le bloc (https://doi.org/10.3758/s13421-016-0615-x) conclut que
  l'exposition entrelacée profite le plus aux catégories très semblables.
- Mais apprendre ensemble, en bloc, des mots nouveaux qui se ressemblent nuit à leur apprentissage (Waller et al.,
  CogSci, « Effect of similarity and training experiences on new vocabulary learning »,
  https://escholarship.org/uc/item/85r106kk).

D'où la règle : jamais deux jumeaux introduits le même jour comme mots nouveaux (interrupteur allumé, un mot dont un
jumeau est arrivé aujourd'hui attend le lendemain, `spread_new_words` ; les mots de la boucle de nuit restent tels quels) ; on les met en contraste seulement quand chacun est connu seul, c'est-à-dire quand sa carte de sens est en
révision (état FSRS Review), et en questions entrelacées.

## Les groupes (2 à 4 mots)

Calculés à la demande à partir des mots d'Akane en base (706 mots, quelques millisecondes), jamais stockés :

1. Écrits à la main, `backend/content/twins.json` : les pièges classiques (今日 / 今年 / 今月, 朝 / 昼 / 晩ご飯,
   先生 / 先週 / 先月, 上手 / 下手, 入る / 出る, 切る / 着る, 貸す / 借りる...), chacun avec une phrase-clé en
   français et en anglais. Validés par la synchronisation du contenu (mots existants, 2 à 4, pas de tiret cadratin).
2. Par kanji : des mots de même longueur, pareils sauf un caractère, ce caractère étant un kanji des deux côtés et la
   partie commune contenant au moins un kanji (今_ : 今日, 今朝, 今晩... ; _ご飯). Une famille de plus de quatre mots est
   coupée en paquets équilibrés de 2 à 4 par fréquence. 甘い / 赤い ne partagent qu'un い : pas des jumeaux.
3. Par kana, seulement quand un apprenant peut vraiment les confondre, à l'oreille ou en tapant une lecture : des mots
   de même nature, écrits avec des kanji, et soit homophones (箸 / 橋, 回 / 階), soit de même nombre de mores (au moins
   cinq) et pareils sauf une more (難しい / 恥ずかしい). Deux mots de quatre mores ou moins qui diffèrent d'une more
   partagent trop peu pour être confondus : 弁当 / 伝統 / 神道, 新聞 / 半分, 人形 / 残業 ne sont plus des jumeaux
   (règle du 3 décembre, revue). Un petit ゃ, ゅ, ょ compte avec le kana qui le précède ; っ, ん et ー comptent seuls.
   Sur le contenu actuel, ces trois paires sont aussi écrites à la main, avec leur phrase-clé.
4. Les confusions de l'apprenant, et de lui seul : une confusion enregistrée (`answer_logs.confused_with_item_id`) ou
   une même lecture fausse tapée deux fois qui est la lecture d'un autre mot. Si un groupe existant contient déjà les
   deux mots, il est marqué « le tien » ; sinon une paire personnelle est créée. Personne d'autre ne la voit.

Un groupe s'identifie par ses slugs triés joints par `+` (le même groupe trouvé par deux règles n'en fait qu'un ; la
version écrite à la main garde sa phrase-clé).

La clé qui les sépare : les caractères communs à tous les mots sont pâlis, les autres mis en valeur ; sous chaque kanji
qui diffère, son mot-clé court (`kanji.json` avec `keywords.json`), et la phrase-clé pour un groupe écrit à la main.

## La carte des jumeaux

Les mots côte à côte (partie commune pâlie, kanji qui diffère en vermillon avec son sens, lecture, sens, bouton
d'écoute), puis 3 à 6 questions entrelacées : 4 pour deux mots, 5 pour trois, 6 pour quatre, chaque mot visé au moins
une fois, jamais le même mot deux fois de suite. Quatre sortes : sens → quel mot ; mot → quel sens ; lecture (et
écoute) → quel mot ; compléter la phrase d'exemple (traduction donnée en indice, pour qu'une seule réponse convienne).
Une sorte qui rendrait la réponse ambiguë est sautée (切る / 着る ont la même lecture). Retour vert ou rouge, avec la
bonne réponse nommée. Questions tirées de façon déterministe (apprenant, groupe, jour).

## Calendrier, à part de FSRS

Une manche ne touche aucune carte FSRS (ni note, ni échéance) : les jumeaux mesurent la discrimination, pas le rappel
de chaque mot, et FSRS reste le seul juge du rappel. Chaque groupe a son petit calendrier croissant (table
`twin_groups`) : 1, 3, 7, 14, 30 jours. Une manche sans faute fait monter d'un cran (la première : 3 jours) ; une seule
erreur ramène à 1 jour. Chaque manche est gardée (`twin_rounds` : groupe, questions, bonnes réponses, séance ou
entraînement) et ajoute l'événement `twins_round`.

Dans la séance du jour : au plus une manche par jour, après les cartes (et après le carnet de Kon), avant l'histoire,
pour un groupe dont tous les mots sont connus et qui est dû, d'abord les groupes nés des confusions de l'apprenant,
puis les groupes écrits à la main, puis par kanji, puis par kana. « Plus tard » la saute sans rien enregistrer.

## Écrans et API

- `GET /api/twins/today` : la manche du jour ou `null` (interrupteur éteint, déjà faite, rien de prêt).
- `GET /api/twins` : les groupes prêts de l'apprenant (clé, mots, le sien ou non, prochaine date) et le nombre de
  groupes qui attendent qu'un mot soit connu. 403 interrupteur éteint.
- `GET /api/twins/{key}` : une manche d'entraînement sur un groupe prêt (404 inconnu, 409 pas encore prêt).
- `POST /api/twins/rounds` : `{key, source: session|practice, answers: [{kind, target, chosen}]}`, jugé par le
  serveur (cibles et choix dans le groupe), renvoie bonnes réponses, cran et prochaine date.
- Progrès : une section « Les jumeaux » liste quelques groupes et mène à `#/jumeaux` (tous les groupes, entraînement
  à la demande sur `#/jumeaux/<clé>`). Fiche Labo « en test » avec une démo (朝 / 昼 / 晩ご飯, jugée sur place) et les
  deux sources.

Migration `0018` (tables `twin_groups` et `twin_rounds`, additive), chaînée sur `0017` (les petits sons).

## Hors de ce lot

- Dessin de deux renards ou de deux masques de kitsune : la carte reste typographique (sceau 双) ; à faire avec
  `tools/art/` plus tard.
- Mesure : comparer le taux de confusions avant et après les manches, par groupe.
