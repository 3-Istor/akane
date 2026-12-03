# Reconnaissance de l'écriture (hors ligne)

`vendor_kanjicanvas.py` écrit `frontend/src/vendor/kanjicanvas/patterns.json` (modèles de KanjiCanvas, licence MIT,
`docs/content-sources.md`) et copie sa licence :

    git clone --depth 1 https://github.com/asdfjkl/kanjicanvas /tmp/kanjicanvas
    python3 -I tools/writing/vendor_kanjicanvas.py --repo /tmp/kanjicanvas

Bibliothèque standard seulement. La reconnaissance est testée côté frontend (`frontend/src/lib/writing.test.js`).
