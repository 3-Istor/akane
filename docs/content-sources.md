# Sources du contenu et licences

## Contenu de l'appli

Le vocabulaire (sens en français, phrases d'exemple) et les histoires sont originaux. Ils sont écrits et relus avec Claude, puis versionnés dans `backend/content/`. Aucune phrase n'est copiée d'un corpus externe.

## JMdict

- Dictionnaire de l'EDRDG, licence CC BY-SA 4.0 (https://www.edrdg.org/edrdg/licence.html).
- Usage : uniquement hors ligne, pour vérifier que chaque couple mot / lecture existe (`python3 scripts/check_readings.py`, avec `pip install jamdict jamdict-data`).
- Il n'est pas redistribué : ni dans le dépôt, ni dans l'appli.

## KanjiVG

- Tracés des kanji, licence CC BY-SA 3.0 (https://kanjivg.tagaini.net/).
- Prévu plus tard pour l'ordre des traits (voir `docs/roadmap.md`). Pas encore utilisé. L'attribution sera ajoutée ici et dans l'appli à ce moment.

## Polices

- Shippori Mincho (titres et caractères japonais) et Zen Kaku Gothic New (texte courant).
- Licence SIL Open Font License, servies par Google Fonts.

## Icône

Le glyphe 茜 de l'icône est tracé à partir de Noto Serif CJK JP (SIL Open Font License).
