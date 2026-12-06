# Akane : illustrations de production

SVG autonomes, prêts à intégrer en ligne (`<svg>` inline) ou en `<img>`. Ils sont générés par les scripts de `tools/art/` (voir son README) : ne pas les éditer à la main.

- `viewBox` défini, sans `width` ni `height` : la taille vient du CSS du conteneur.
- Aucune police externe : les textes japonais (必勝, 源, 覚, 稲荷) sont convertis en tracés.
- Les animations sont des `@keyframes` CSS dans un `<style>` interne. Classes et identifiants sont préfixés par fichier (`akane-<fichier>-…`), sans collision possible si plusieurs SVG sont sur la même page.
- Sous `prefers-reduced-motion: reduce`, toutes les animations sont coupées et l'image reste sur sa pose de repos.
- Lumière : personnages et réactions éclairés d'en haut à gauche (liseré clair), la scène par le soleil bas à droite.

## Fichiers

| Fichier | Contenu | Taille | viewBox | Classes d'animation |
|---|---|---|---|---|
| `kon-a.svg` | Kon (variante A), la mascotte, assis | 11.1 Ko | `-4 -2 208 246` | `akane-kon-blink`, `akane-kon-breathe`, `akane-kon-ear`, `akane-kon-tail` |
| `ken.svg` | ケン, shiba inu étudiant | 12.7 Ko | `-4 -2 208 246` | `akane-ken-blink`, `akane-ken-breathe`, `akane-ken-ear`, `akane-ken-tail` |
| `yuki.svg` | ユキ, lapine blanche au bol de matcha | 9.7 Ko | `-4 -2 208 246` | `akane-yuki-blink`, `akane-yuki-breathe`, `akane-yuki-ear-twitch`, `akane-yuki-steam` |
| `obaachan.svg` | おばあちゃん, grand-mère tanuki | 9.7 Ko | `-4 -2 208 246` | `akane-obaachan-blink`, `akane-obaachan-breathe`, `akane-obaachan-tail` |
| `gensan.svg` | 源さん, hibou lanternier | 13.9 Ko | `-4 -2 208 246` | `akane-gensan-blink`, `akane-gensan-breathe`, `akane-gensan-glow`, `akane-gensan-sway` |
| `kon-correct.svg` | Réaction bonne réponse (saut, étincelles) | 12.2 Ko | `10 16 232 266` | `akane-kon-correct-breathe`, `akane-kon-correct-ear`, `akane-kon-correct-hop`, `akane-kon-correct-sparkle`, `akane-kon-correct-tail-fast` |
| `kon-again.svg` | Réaction à revoir (tête penchée, bulle) | 11.9 Ko | `10 16 232 266` | `akane-kon-again-blink`, `akane-kon-again-breathe`, `akane-kon-again-ear`, `akane-kon-again-tail`, `akane-kon-again-tilt` |
| `kon-stamp.svg` | Réaction mot solide (tampon 覚) | 12.4 Ko | `10 16 232 266` | `akane-kon-stamp-breathe`, `akane-kon-stamp-ear`, `akane-kon-stamp-ink`, `akane-kon-stamp-stamp`, `akane-kon-stamp-tail` |
| `kon-done.svg` | Réaction session finie (thé fumant) | 10.6 Ko | `10 16 232 266` | `akane-kon-done-breathe`, `akane-kon-done-ear`, `akane-kon-done-steam`, `akane-kon-done-tail` |
| `scene-<heure>.svg` (automne) et `scene-<saison>-<heure>.svg` (`printemps`, `ete`, `hiver`) | Le sanctuaire selon la saison et l'heure (`matin`, `jour`, `soir`, `nuit`) : même dessin, ciel, lumière, érable et neige changés | 60 à 65 Ko chacune | `0 0 1180 820` |
| `scene-cuisine.svg` | La cuisine de la grand-mère, décor des histoires de cuisine | 100 Ko | `0 0 1180 820` | `akane-matin-blink`, `akane-matin-breathe`, `akane-matin-ear`, `akane-matin-glow`, `akane-matin-leaf`, `akane-matin-mist`, `akane-matin-sway`, `akane-matin-tail` |

## Avatars

- `avatar-<id>.svg` pour `kon ken yuki obaachan gensan mike shika kero tsuru saru rai kuma` : `viewBox` `0 0 200 240`, personnage assis, pattes avant levées devant la poitrine. Seules la respiration (`-breathe`) et le clignement (`-blink`) sont animés, coupés sous `prefers-reduced-motion`. 9 à 15 Ko.
- Chaque avatar porte un seul foulard (foulard, écharpe ou bavoir) dont les surfaces ont les classes non préfixées `bandana` et `bandana-shade`, colorées par la variable CSS `--bandana` (défaut vermillon `#c63a22`, le pli en `color-mix` à 70 % avec `#0f1830`). Le SVG doit être inséré en ligne pour que la variable du parent l'atteigne ; en `<img>`, le foulard reste vermillon.
- `acc-<id>.svg` : `hachimaki mugiwara bonnet sakura momiji` (emplacement `top`, `viewBox` `0 0 100 100`), `megane` (`eyes`, `0 0 100 40`), `kitsune` (`eyes`, `0 0 100 100`), `sensu chochin chawan ramen` (`hand`, `0 0 200 120`), `higasa` (`hand`, `0 0 200 320`). Le point d'accroche de chaque accessoire est le centre de son `viewBox`.
- `avatar-anchors.json` : `{ "<id>": { "top": [x, y, largeur], "eyes": [...], "hand": [...] } }` dans l'espace 200x240. `top` : centre du sommet de la tête, largeur de la tête. `eyes` : milieu des yeux, deux fois l'écart entre eux (les verres tombent au quart et aux trois quarts). `hand` : entre les deux pattes levées, largeur 200 pour tous (un objet tenu garde la même taille).
- Composition : l'accessoire a la largeur de l'emplacement (en % de 200), son centre sur le point (`left: x/200`, `top: y/240`, `transform: translate(-50%, -50%)`), au-dessus du personnage.

## Stickers et village

- `sticker-<id>.svg` (21, `viewBox` `0 0 240 240`) : les stickers maison de la place et des réactions, écrits par `tools/art/stickers.py`. Animés en boucle (salut, applaudissements, révérence, notes, vapeur, plaque qui se balance), coupés sous `prefers-reduced-motion`.
- `scene-village.svg` (`viewBox` `0 0 780 460`) : la place du village au crépuscule, écrite par `tools/art/village.py`. Les avatars se posent sur le sol, dans le tiers du bas.

## Animations

| Suffixe de classe | Effet | Durée |
|---|---|---|
| `-breathe` | respiration, légère mise à l'échelle depuis le bas | 3,8 s, en boucle |
| `-blink` | clignement des yeux | 5,2 s, en boucle |
| `-tail` | balancement de la queue | 3,4 s, en boucle |
| `-tail-fast` | queue qui s'emballe (bonne réponse) | 0,55 s, en boucle |
| `-ear`, `-ear-twitch` | petit frémissement d'oreille | 7 s et 5,5 s |
| `-steam` | vapeur qui monte et s'efface | 2,8 s, en boucle |
| `-sway` | balancement (lanterne, papiers shide) | 3,6 s, en boucle |
| `-glow` | lueur de lanterne | 3 s, en boucle |
| `-hop` | petit saut | 1,6 s |
| `-sparkle` | étincelles | 1,6 s |
| `-tilt` | tête qui penche | 3 s, en boucle |
| `-stamp`, `-ink` | tampon qui frappe, empreinte qui apparaît | 2,4 s |
| `-mist`, `-leaf` | brume qui dérive, feuilles d'érable qui tombent | 14 s et 11 s |

Les réactions tournent en boucle dans ces fichiers. Pour les jouer une seule fois dans l'app, surcharger `animation-iteration-count: 1` sur les classes `-hop`, `-sparkle`, `-stamp` et `-ink`.

## Dans l'appli

`src/components/Art.jsx` charge chaque fichier à la demande et l'insère en ligne, immobile (ses animations coupées). Un dessin vivant est découpé une fois par `src/lib/artLayers.js` en images fixes et en petites images des parties qui bougent ; chaque partie rejoue les `@keyframes` de ce fichier avec `element.animate()`, sur le compositeur, en pause hors de l'écran (voir `docs/qualite-de-service.md`, « Dessins vivants »). Les règles d'animation doivent donc rester simples : une classe `.akane-<fichier>-<geste>` avec `animation`, `transform-box` et `transform-origin`, des `@keyframes` en `transform` et `opacity`, des retouches en ligne par `style` (`transform-origin`, `animation-delay`, `animation-duration`, `animation-direction`) ; `src/lib/artLayers.test.js` vérifie que chaque fichier se rejoue. `<Art still />` le dessine immobile (listes, dessins répétés) ; `<Art name="kon-correct" once />` joue une seule fois les gestes d'une réaction.
