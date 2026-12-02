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
