# Sources du contenu et licences

## Contenu de l'appli

Le vocabulaire (sens en français, phrases d'exemple), les histoires et les scènes de « Parler pour de vrai » sont originaux. Ils sont écrits et relus avec Claude, puis versionnés dans `backend/content/`. Aucune phrase n'est copiée d'un corpus externe.

## Banque JLPT

Les 157 items du cap JLPT (`backend/content/jlpt/`) et les 12 scripts d'écoute sont originaux, écrits avec Claude.
Aucune question officielle (jlpt.jp, recueils de la Fondation du Japon) ni de test blanc commercial n'est copiée ou
paraphrasée de près : ces exemples sont traités comme tous droits réservés (`docs/research/2026-12-02-jlpt.md`, 1.5).
Aucune liste tierce (Tanos, Tagaini, JMdict) n'est importée : le niveau de chaque item est une estimation, comme le
dit l'appli. Les formats de question (types de mondai) servent seulement de gabarit.

## JMdict

- Dictionnaire de l'EDRDG, licence CC BY-SA 4.0 (https://www.edrdg.org/edrdg/licence.html).
- Usage : uniquement hors ligne, pour vérifier que chaque couple mot / lecture existe (`python3 scripts/check_readings.py`, avec `pip install jamdict jamdict-data`).
- Il n'est pas redistribué : ni dans le dépôt, ni dans l'appli.

## KanjiVG

- Tracés des kanji, licence CC BY-SA 3.0, Ulrich Apel et contributeurs (https://kanjivg.tagaini.net/, dépôt
  https://github.com/KanjiVG/kanjivg).
- Usage : `tools/kanji/build_kanji.py` en extrait, pour les 546 kanji des mots d'Akane, les tracés dans l'ordre (chemins
  SVG inchangés), la structure (composants de premier niveau) et l'élément phonétique (`kvg:phon`), dans
  `backend/content/kanji/kanji.json`. Ce fichier est une adaptation : il reste sous CC BY-SA 3.0.
- Attribution visible dans l'appli : sous chaque page de kanji, dans la liste `#/kanji` et dans la démo du Labo.
- Tests seulement : `frontend/src/lib/writing.samples.json` garde les tracés KanjiVG de 21 caractères (kanji et kana)
  pour simuler une écriture à la main dans les tests de la reconnaissance ; il n'est pas servi à l'appli.

## KanjiCanvas

- Reconnaissance de l'écriture manuscrite pour Écrire pour de vrai, Dominik Klein et Seth Clydesdale, licence MIT
  avec une clause : la notice de copyright doit inclure un lien vers http://github.com/asdfjkl/kanjicanvas
  (`frontend/src/vendor/kanjicanvas/LICENSE.TXT`, copie exacte, commit `a9214105`).
- Usage : `recognize.js` porte en module ES les fonctions de reconnaissance de `kanji-canvas.js` (même algorithme) ;
  `patterns.json` est construit par `tools/writing/vendor_kanjicanvas.py` à partir des 2 213 modèles de kanji du dépôt
  (arrondis au dixième) et des 144 kana dessinés dans jTegaki (`hiragana/`, `katakana/`), convertis avec la
  normalisation de la reconnaissance. Les modèles ont été dessinés par l'auteur ; ils ne viennent pas de KanjiVG.
- Les kana ne sont pas un travail à nous : les tracés jTegaki sont ceux de l'auteur, dans le même dépôt MIT ; Akane
  n'a écrit que la conversion (`tools/writing/vendor_kanjicanvas.py`). Relancé sur le commit `a9214105`, l'outil
  redonne `patterns.json` à l'octet près. Aucun modèle de petit kana ni de ー n'a été ajouté : ils sont jugés comme
  leur grand kana et comme 一 (`fold` dans `frontend/src/lib/writing.js`).
- Notice dans le code servi : le minifieur retire les commentaires, alors `frontend/vite.notices.js` remet la licence
  complète (avec le lien) en tête des chunks `recognize-*.js` et `patterns-*.js`.
- Attribution visible dans l'appli : sur chaque écran d'écriture (`#/ecrire`) et dans la démo du Labo.

## KANJIDIC2

- Dictionnaire de kanji de l'EDRDG, licence CC BY-SA 4.0 (https://www.edrdg.org/edrdg/licence.html).
- Usage : lectures on et kun, sens anglais et français de chaque kanji, et niveau scolaire (pour ne garder que les
  kanji jōyō dans les familles), lus hors ligne avec `jamdict` et copiés dans `backend/content/kanji/kanji.json`
  pour les seuls kanji utiles (546 kanji d'Akane et les membres jōyō de leurs familles).
- Attribution visible au même endroit que KanjiVG.
- Sens retouchés : là où le sens de KANJIDIC2 se lit mal comme mot-clé (晴 « éclaircir », 話 « tale », 侍 « waiter »,
  sens restés en anglais dans la colonne française), un mot-clé court, en français et en anglais, le remplace :
  `backend/content/kanji/keywords.json` (351 kanji, écrits à la main avec Claude, appliqués au chargement ;
  `kanji.json` garde les sens de KANJIDIC2 tels que construits). Ces sens modifiés sont une œuvre dérivée de
  KANJIDIC2 et restent sous CC BY-SA 4.0 ; l'appli le dit dans son crédit (« certains sens reformulés pour Akane »).
- Familles : chaque kanji y compte par sa lecture on principale (la première que donne KANJIDIC2), pas par une
  lecture rare ; voir la note de conception des kanji.
- KRADFILE et RADKFILE (EDRDG) ne sont pas utilisés : leur liste plate de radicaux se lit moins bien que la
  décomposition structurée de KanjiVG.

## Wiktionary (étymologies)

- Wiktionnaire anglais (https://en.wiktionary.org), licence CC BY-SA 4.0, lu hors ligne à travers l'extraction
  Wiktextract publiée par kaikki.org (https://kaikki.org) : `tools/kanji/origins.py` télécharge (une requête à la
  fois, en cache dans `tools/kanji/.origins-cache/`, ignoré par git) la section « Glyph origin » des entrées chinoises
  de chaque kanji (et de sa forme ancienne pour un shinjitai), l'entrée japonaise du caractère (kokuji, kyūjitai) et
  l'étymologie japonaise de chaque mot ; les extraits bruts, avec leur page, vont dans `tools/kanji/origins-raw.json`.
- Usage : `backend/content/kanji/origins.json`, des explications courtes en français et en anglais (« Pourquoi ce
  kanji ? », « Pourquoi ce mot ? ») écrites à la main avec Claude à partir de ces extraits : une œuvre dérivée, sous
  CC BY-SA 4.0. Chaque entrée garde sa page source (`src`) ; quand la source dit que l'explication traditionnelle (le
  Shuowen, une étymologie populaire) est discutée ou fausse, le texte le dit ; sans source sûre, pas d'entrée.
- Attribution visible sous chaque explication, partout où elle s'affiche (page et fiche d'un kanji, dos d'une carte,
  glose d'une histoire, Mon bilan) : « Adapté du Wiktionnaire anglais (CC BY-SA 4.0), via kaikki.org · Voir la
  source », avec un lien vers la licence et un lien vers la page d'où vient le texte (pour un shinjitai expliqué par
  sa forme ancienne, la page de cette forme : 氣 pour 気). « Adapté » dit que le texte a été modifié.
- Les extraits bruts `tools/kanji/origins-raw.json` (environ 500 Ko, coupés à 900 caractères par texte) sont dans le
  dépôt sous la même licence CC BY-SA 4.0, chacun avec sa page source : ce sont les pièces de travail qui permettent
  de relire chaque explication contre sa source (`tools/kanji/README.md`).
- Les caractères des explications restent dans les polices servies (`tools/fonts/test_fonts.py`) : une forme ancienne
  rare (學, 驛) est décrite en mots plutôt que dessinée.

## Mots-clés des composants

Les mots-clés français et anglais des 356 composants (`backend/content/kanji/meanings.json`) sont originaux, écrits
avec Claude.

## Le calendrier d'Akane

- `backend/content/calendrier.json` : les 24 sekki, les 72 kō et 14 fêtes, avec leurs dates de 2026 et 2027.
- Dates des sekki : le 暦要項 de l'Observatoire national du Japon (国立天文台), recopiées dans le fichier (`naoj`) et
  vérifiées par la synchro du contenu. Dates des kō : proposées hors ligne par `tools/calendar/propose_dates.py`
  (PyEphem, le Soleil tous les 5 degrés, heure du Japon), comparées au 暦要項 et à un almanach publié.
- Noms et lectures des kō : la liste moderne du 暦Wiki de l'Observatoire ; leurs sens anglais d'après « Japan's 72
  Microseasons » de nippon.com, les sens français écrits pour Akane.
- Fêtes : des textes courts écrits pour Akane d'après les sources nommées dans chaque fiche (nippon.com, site officiel
  du tourisme de Kyoto, JNTO, Agence météorologique du Japon, Bibliothèque nationale de la Diète). Aucun texte n'est
  copié ; chaque fiche garde ses URL (`sources`), montrées sous la fiche « ? ».
- Dessins (fonds, accessoires de Kon, bouton de séance) : originaux, générés par `tools/art/calendrier.py`.

## Polices

- Shippori Mincho (titres et caractères japonais, © 2021 The Shippori Mincho Project Authors) et Zen Kaku Gothic
  New (texte courant, © 2022 The Zen Kaku Gothic Project Authors), licence SIL Open Font License 1.1, sans nom
  réservé.
- Servies avec l'appli, plus par Google Fonts : `tools/fonts/subset_fonts.py` prend les fichiers de
  `google/fonts` à un commit fixé (sha256 vérifiés), les réduit aux caractères qu'Akane affiche (contenu, interface,
  libellés du serveur : environ 1 370 kanji, les kana, le latin) et écrit des woff2 par tranches
  (`frontend/src/fonts/`, `frontend/src/theme/fonts.css`). La licence est jointe (`frontend/src/fonts/OFL-*.txt`,
  servie aussi en `/fonts/OFL-*.txt`). `tools/fonts/test_fonts.py` échoue quand le contenu apporte un caractère
  absent : relancer l'outil.

## Icône

Le glyphe 茜 de l'icône est tracé à partir de Noto Serif CJK JP (SIL Open Font License).
