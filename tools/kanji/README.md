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
