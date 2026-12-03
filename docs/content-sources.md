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

## Mots-clés des composants

Les mots-clés français et anglais des 356 composants (`backend/content/kanji/meanings.json`) sont originaux, écrits
avec Claude.

## Polices

- Shippori Mincho (titres et caractères japonais) et Zen Kaku Gothic New (texte courant).
- Licence SIL Open Font License, servies par Google Fonts.

## Icône

Le glyphe 茜 de l'icône est tracé à partir de Noto Serif CJK JP (SIL Open Font License).
