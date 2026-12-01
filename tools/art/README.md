# Générateurs des illustrations

Les personnages, réactions et scènes d'Akane sont dessinés en code (Python qui écrit du SVG), pour garder un trait, une lumière et une palette communs. Les fichiers produits vont dans `frontend/src/art/`.

- `kit.py` : formes de base, lumière (liseré), et les cinq personnages (`kon`, `ken`, `yuki`, `baachan`, `gen`).
- `glyph.py` : convertit les kanji en tracés, pour ne dépendre d'aucune police.
- `b1.py` à `b5.py` : les planches de la direction artistique v2 (variantes de Kon, distribution, sanctuaire, cuisine, réactions). Elles s'écrivent dans `$AKANE_BOARDS` (par défaut `/tmp/akane-boards`).
- `export.py` : écrit les fichiers de production (personnages, réactions, scène du matin), avec classes préfixées et animations CSS.
- `scenes.py` : écrit le sanctuaire pour chaque saison (érable, sol, neige) et chaque heure (matin, jour, soir, nuit, par étalonnage des couleurs), puis les décors des histoires (la cuisine, depuis `b4.py`).
- `render.py`, `render_anim.py` : captures PNG d'une planche (Playwright et Chrome).

Régénérer tout :

```sh
cd tools/art && python3 scenes.py
```

`scenes.py` importe `export.py`, qui réécrit aussi les personnages et les réactions. Le résultat doit être identique octet pour octet tant que les dessins n'ont pas changé (`git status frontend/src/art`).
