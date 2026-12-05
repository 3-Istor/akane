# Générateurs des illustrations

Les personnages, réactions et scènes d'Akane sont dessinés en code (Python qui écrit du SVG), pour garder un trait, une lumière et une palette communs. Les fichiers produits vont dans `frontend/src/art/`.

- `kit.py` : formes de base, lumière (liseré), et les cinq personnages (`kon`, `ken`, `yuki`, `baachan`, `gen`).
- `glyph.py` : convertit les kanji en tracés, pour ne dépendre d'aucune police.
- `b1.py` à `b5.py` : les planches de la direction artistique v2 (variantes de Kon, distribution, sanctuaire, cuisine, réactions). Elles s'écrivent dans `$AKANE_BOARDS` (par défaut `/tmp/akane-boards`).
- `export.py` : écrit les fichiers de production (personnages, réactions, scène du matin), avec classes préfixées et animations CSS.
- `cast2.py` : les sept nouveaux personnages des avatars (`mike`, `shika`, `kero`, `tsuru`, `saru`, `rai`, `kuma`), au trait de `kit.py`, pattes avant levées et un foulard.
- `avatars.py` : écrit les 12 avatars (`avatar-<id>.svg`), les 12 accessoires (`acc-<id>.svg`) et `avatar-anchors.json`. Les cinq personnages existants y sont habillés pour l'avatar par des options de `kit.py` qui, laissées à leur valeur par défaut, ne changent rien aux autres fichiers. `python3 avatars.py --sheet` réécrit seulement la planche de contrôle `/tmp/akane-avatars-sheet.html` (chaque accessoire sur les 12 personnages, composé comme dans l'appli).
- `scenes.py` : écrit le sanctuaire pour chaque saison (érable, sol, neige) et chaque heure (matin, jour, soir, nuit, par étalonnage des couleurs), puis les décors des histoires (la cuisine, depuis `b4.py`).
- `stickers.py` : les 21 stickers maison de la place et du village (`sticker-<id>.svg`, `viewBox` `0 0 240 240`) : 14 personnages sur un disque de papier, avec un geste ou un objet, et 7 mots (がんばって, すごい, おつかれ, ありがとう, おはよう, おやすみ, ？) sur une plaque ema. Ses gestes en plus (`wave`, `clap-l`, `clap-r`, `bow`, `bob`, `wobble`, `note`) ne sont ajoutés à `export.KF` qu'ici. Les ids suivent `backend/app/services/stickers.py`. `python3 stickers.py --sheet` réécrit seulement la planche `/tmp/akane-stickers-sheet.html`.
- `village.py` : la place du village au crépuscule (`scene-village.svg`, `viewBox` `0 0 780 460`), fond de l'onglet Village ; le tiers du bas est un sol dégagé où l'appli pose les avatars.
- `monde/build.py` : le monde (`#/monde`) : le sol de chaque zone par saison, tiré de sa grille (`backend/content/monde/zones/`), les éléments du décor par saison (torii, sanctuaire et Suzu fendue, lanternes, renards de pierre, cèdres, érables, bambous…) et Kon en trois morceaux (corps, yeux fermés, queue qui remue), dans `frontend/public/monde/` ; leurs tailles, points d'ancrage, vent et lumières dans `backend/content/monde/art.json`. Dessinés au trait de `kit.py` (4 unités par pixel du monde) ; la lumière de l'heure est mise par le moteur, jamais dans les images.
- `quartiers.py` : la carte des quartiers du sanctuaire (`quartiers-bg.svg`, `viewBox` `0 0 390 800`, à plat et sans texte, montrée comme une image) et sa géographie `frontend/src/lib/quartiers-layout.json` (centre et cercles de chaque quartier, place de Kon, secrets).
- `render.py`, `render_anim.py` : captures PNG d'une planche (Playwright et Chrome).

Régénérer tout :

```sh
cd tools/art && python3 scenes.py && python3 avatars.py && python3 stickers.py && python3 village.py && python3 quartiers.py && python3 monde/build.py
```

`scenes.py` importe `export.py`, qui réécrit aussi les personnages et les réactions. Le résultat doit être identique octet pour octet tant que les dessins n'ont pas changé (`git status frontend/src/art`).
