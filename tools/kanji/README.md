# Données des kanji (hors ligne)

`build_kanji.py` écrit `backend/content/kanji/kanji.json` : les 546 kanji des mots d'Akane, leurs tracés (KanjiVG,
CC BY-SA 3.0), leurs composants, leur élément phonétique et les familles qui chantent pareil, avec lectures et sens
de KANJIDIC2 (EDRDG, CC BY-SA 4.0). Les mots-clés des composants sont écrits à la main dans
`backend/content/kanji/meanings.json`. Licences : `docs/content-sources.md`.

    git clone --depth 1 https://github.com/KanjiVG/kanjivg.git /tmp/kanjivg
    python3 -m venv /tmp/kanji-venv && /tmp/kanji-venv/bin/pip install jamdict jamdict-data
    /tmp/kanji-venv/bin/python -I tools/kanji/build_kanji.py --kanjivg /tmp/kanjivg/kanji --missing   # composants sans mot-clé
    /tmp/kanji-venv/bin/python -I tools/kanji/build_kanji.py --kanjivg /tmp/kanjivg/kanji

Les familles se recomptent sans KanjiVG ni KANJIDIC2 (quand la règle de lecture change) :

    python3 tools/kanji/build_kanji.py --refamily

Les sens retouchés à la main (`backend/content/kanji/keywords.json`) ne passent pas par cet outil : le backend les
applique au chargement.

Tests : `backend/.venv/bin/python -m pytest tools/kanji -q` (lancés aussi par `make check`). À relancer quand des mots arrivent dans `backend/content/words/`
(`test_every_kanji_of_akane_has_strokes_and_every_component_a_keyword` le rappelle).

## L'atelier des composants

`build_atelier.py` écrit `backend/content/kanji/atelier.json`, le chemin de l'atelier (les composants de premier niveau
présents dans 3 kanji ou plus, les plus fréquents d'abord, par paliers de 10), à partir de `kanji.json` et de la liste
`aside` de `atelier-notes.json`. À relancer après `build_kanji.py` ; `--check` échoue quand le fichier est périmé.

    python3 tools/kanji/build_atelier.py

Les tracés de chaque composant (`s`) et les éléments imbriqués de chaque kanji (`inner`) s'ajoutent à `kanji.json`
depuis KanjiVG seul :

    python3 tools/kanji/build_kanji.py --groups --kanjivg /tmp/kanjivg/kanji

Les origines, astuces, pièges (`atelier-notes.json`) et histoires (`atelier-stories.json`) sont écrits à la main.

## Pourquoi ce kanji, pourquoi ce mot (étymologies)

`origins.py` lit, pour les 546 kanji et les mots d'Akane, les étymologies du Wiktionnaire anglais (CC BY-SA 4.0) dans
l'extraction Wiktextract de kaikki.org. Bibliothèque standard seulement ; une requête à la fois avec une pause
(`--delay`, 0,4 s par défaut), cache dans `tools/kanji/.origins-cache/` (ignoré par git) : relancé, il ne télécharge
que ce qui manque. Il écrit les extraits bruts et leur page dans `tools/kanji/origins-raw.json` (chaque texte coupé à
900 caractères ; le cache garde le texte entier).

Licence de `origins-raw.json` : ce sont des extraits du Wiktionnaire anglais (https://en.wiktionary.org), sous
CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/), par les contributeurs du Wiktionnaire, via
l'extraction Wiktextract de kaikki.org ; chaque extrait garde sa page (`src`). Le fichier reste sous cette licence
dans le dépôt, et `backend/content/kanji/origins.json`, qui en est adapté, aussi (`docs/content-sources.md`).

    python3 -I tools/kanji/origins.py              # télécharge ce qui manque, écrit origins-raw.json
    python3 -I tools/kanji/origins.py --offline    # réécrit origins-raw.json depuis le cache seul
    python3 -I tools/kanji/origins.py --show 先     # ce que le cache dit d'un kanji ou d'un mot

`backend/content/kanji/origins.json` s'écrit ensuite à la main à partir de ces extraits, court, en français et en
anglais, fidèle à la source (le type de formation, les morceaux et leur rôle, une ou deux phrases d'histoire ; pour un
mot, sa composition littérale quand elle l'explique), avec la page source en `src`. Jamais une astuce de mémoire : quand
la source dit l'explication traditionnelle discutée ou fausse, le texte le dit ; sans rien de sûr, pas d'entrée. Le
contrôle du contenu (`app/content/origins.py`) vérifie le schéma et que chaque kanji et chaque mot existe ;
`tools/fonts/test_fonts.py` refuse un caractère absent des polices.
