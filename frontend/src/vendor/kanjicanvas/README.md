# KanjiCanvas (vendored)

Handwriting recognition for "Écrire pour de vrai" (`docs/superpowers/specs/2026-12-03-ecrire-design.md`).

- Source: https://github.com/asdfjkl/kanjicanvas (Dominik Klein, Seth Clydesdale), commit
  `a9214105f156def3b96930e5fcf10b7652b7a1f7` (2024-07-21).
- Licence: MIT with a backlink clause, `LICENSE.TXT` (exact copy). The app shows the copyright notice with a
  link to http://github.com/asdfjkl/kanjicanvas on every writing screen and on the Labo fiche.
- `recognize.js`: the recognition functions of `docs/resources/javascript/kanji-canvas.js` ported to an ES
  module (no DOM, no global state, same algorithm and constants; the bounding box starts at +-Infinity
  instead of the 256 canvas). Changes are listed in its header.
- `patterns.json`: built by `tools/writing/vendor_kanjicanvas.py` from the same repository: the 2 213 kanji
  patterns of `ref-patterns.js` (coordinates rounded to one decimal) and the 144 kana drawn in jTegaki in
  `hiragana/` and `katakana/` (converted with the recogniser's own normalisation). The patterns were drawn by
  the author (paper: "The Stroke Correspondence Problem, Revisited", in the repository); they do not come
  from KanjiVG.

- The kana drawings are the author's (jTegaki files of the same MIT repository), not Akane's: only the conversion
  is ours. Rerun on commit `a9214105`, the tool gives `patterns.json` byte for byte. No small kana or ー pattern
  was added (they are folded, `frontend/src/lib/writing.js`).
- The minifier drops comments: `frontend/vite.notices.js` puts `LICENSE.TXT` back at the top of the built chunks
  that hold these files.

Never edit these files by hand: rerun the tool.
