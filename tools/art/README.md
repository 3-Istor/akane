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
- `flatten.py` : « décor plat, calques vivants » (`mouvement.md`, 7.2) : pour chacune des 16 scènes du sanctuaire, Chrome découpe le dessin comme `frontend/src/lib/artLayers.js` le fait dans la page (le même code), en faisant descendre chaque élément fixe sous toutes les parties mobiles qui ne le recouvrent jamais : un fond plat, quelques pièces au-dessus des parties qui passent dessous, et les parties mobiles. Chaque pièce est rendue par Chrome à deux densités (0,72 et 1 pixel par unité) et rangée dans un atlas WebP par densité : `frontend/src/art/flat/<scène>.json` (calques, images clés, place de chaque pièce, sha256 du SVG source) et `<scène>@2x.webp`, `<scène>@3x.webp`. Depuis la troisième passe de fluidité, aussi la place du village (`scene-village`, découpée de même, à 0,9 et 1,3 pixel par unité) et le fond de la carte des quartiers (`quartiers-bg`, immobile : une seule image par densité, 1,85 et 2,75 pixels par unité, qualité 80, montrée en `<img srcset>` par `FlatImage`) ; leurs réglages sont dans `OTHERS` et dans `FLAT_FRAMES` de `FlatScene.jsx` (le test vérifie qu'ils s'accordent). À relancer après `scenes.py`, `village.py` et `quartiers.py` (`FlatScene.test.js` échoue sinon). Déterministe pour un même Chrome et un même Pillow.
- `render.py`, `render_anim.py` : captures PNG d'une planche (Playwright et Chrome).

Régénérer tout :

```sh
cd tools/art && python3 scenes.py && python3 avatars.py && python3 stickers.py && python3 village.py && python3 quartiers.py && python3 flatten.py && python3 monde/build.py
```

`scenes.py` importe `export.py`, qui réécrit aussi les personnages et les réactions. Le résultat doit être identique octet pour octet tant que les dessins n'ont pas changé (`git status frontend/src/art`).
